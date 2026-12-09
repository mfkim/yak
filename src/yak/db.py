from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from sqlalchemy import Connection, Engine, MetaData, Table, create_engine, text
from sqlalchemy.dialects.postgresql import insert

from yak.config import get_settings
from yak.utils import compute_row_hash

_META_COLUMNS = frozenset(
    {"row_hash", "first_seen_at", "loaded_at", "updated_at", "is_deleted", "deleted_at"}
)


@dataclass
class UpsertStats:
    fetched: int = 0
    inserted: int = 0
    updated: int = 0
    unchanged: int = 0
    deleted: int = 0

    def add(self, other: UpsertStats) -> None:
        self.fetched += other.fetched
        self.inserted += other.inserted
        self.updated += other.updated
        self.unchanged += other.unchanged
        self.deleted += other.deleted


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    return create_engine(
        get_settings().database_url,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
    )


def _reflect_table(engine: Engine, schema: str, table_name: str) -> Table:
    table = Table(table_name, MetaData(), schema=schema, autoload_with=engine)
    for col in table.columns:
        if hasattr(col.type, "none_as_null"):
            col.type.none_as_null = True
    return table


def _deduplicate_by_pk(
    records: Sequence[dict[str, Any]],
    pk_columns: Sequence[str],
) -> list[dict[str, Any]]:
    """배치 내 동일 PK 중복 시 마지막 행만 유지 (ON CONFLICT 중복 충돌 방지)."""
    seen: dict[tuple[Any, ...], dict[str, Any]] = {}
    for rec in records:
        pk = tuple(rec.get(c) for c in pk_columns)
        if any(v is None for v in pk):
            raise ValueError(f"PK 컬럼 {pk_columns}에 None이 포함되었습니다: {pk}")
        seen[pk] = rec
    return list(seen.values())


def upsert_records(
    schema: str,
    table_name: str,
    records: Sequence[dict[str, Any]],
    pk_columns: Sequence[str],
    *,
    chunk_size: int = 1000,
    conn: Connection | None = None,
) -> UpsertStats:
    """PostgreSQL 18 Hash-Diff UPSERT.

    - GENERATED(computed) 컬럼은 자동 제외
    - row_hash 미지정 시 비즈니스 컬럼 기준으로 자동 SHA-256 계산
    - WHERE row_hash IS DISTINCT FROM EXCLUDED.row_hash 로 무변경 행 Zero-WAL 스킵
    - Soft Delete 되었던 행이 재등장하면 is_deleted=FALSE, deleted_at=NULL로 자동 복원
    - RETURNING (xmax = 0)으로 inserted / updated / unchanged 건수를 정확히 분리 집계
    """
    stats = UpsertStats(fetched=len(records))
    if not records:
        return stats

    engine = get_engine()
    table = _reflect_table(engine, schema, table_name)

    writable_cols = [col.name for col in table.columns if col.computed is None]
    writable_set = set(writable_cols)
    has_row_hash = "row_hash" in writable_set
    has_soft_delete = "is_deleted" in writable_set and "deleted_at" in writable_set

    business_cols = [c for c in writable_cols if c not in _META_COLUMNS]
    insert_cols = list(business_cols)
    if has_row_hash:
        insert_cols.append("row_hash")
    if has_soft_delete:
        insert_cols.extend(["is_deleted", "deleted_at"])

    deduped = _deduplicate_by_pk(records, pk_columns)
    prepared: list[dict[str, Any]] = []
    for rec in deduped:
        row = {c: rec.get(c) for c in business_cols}
        if has_row_hash:
            row["row_hash"] = rec.get("row_hash") or compute_row_hash(row)
        if has_soft_delete:
            row["is_deleted"] = False
            row["deleted_at"] = None
        prepared.append(row)

    def _run(c: Connection) -> None:
        pk_set = set(pk_columns)
        for start in range(0, len(prepared), chunk_size):
            chunk = prepared[start : start + chunk_size]
            stmt = insert(table).values(chunk)
            update_cols = {
                col: stmt.excluded[col] for col in insert_cols if col not in pk_set
            }
            if has_soft_delete:
                update_cols["is_deleted"] = False
                update_cols["deleted_at"] = None

            where_clause = None
            if has_row_hash and has_soft_delete:
                where_clause = table.c.row_hash.is_distinct_from(
                    stmt.excluded.row_hash
                ) | table.c.is_deleted.is_(True)
            elif has_row_hash:
                where_clause = table.c.row_hash.is_distinct_from(stmt.excluded.row_hash)

            upsert_stmt = stmt.on_conflict_do_update(
                index_elements=list(pk_columns),
                set_=update_cols,
                where=where_clause,
            ).returning(text("(xmax = 0) AS is_inserted"))

            rows = c.execute(upsert_stmt).all()
            ins_cnt = sum(1 for (is_ins,) in rows if is_ins)
            upd_cnt = len(rows) - ins_cnt
            stats.inserted += ins_cnt
            stats.updated += upd_cnt
            stats.unchanged += len(chunk) - len(rows)

    if conn is not None:
        _run(conn)
    else:
        with engine.begin() as owned_conn:
            _run(owned_conn)

    return stats


def soft_delete_missing(
    schema: str,
    table_name: str,
    pk_columns: Sequence[str],
    active_keys: Iterable[tuple[Any, ...]],
    *,
    chunk_size: int = 5000,
    allow_empty: bool = False,
    conn: Connection | None = None,
) -> int:
    """전량 대조 기준 원천에서 사라진 행만 Soft Delete(is_deleted=TRUE, deleted_at=NOW())."""
    unique_keys = list(set(active_keys))
    if not unique_keys and not allow_empty:
        raise ValueError(
            f"{schema}.{table_name}: active_keys가 비어 있어 Soft Delete를 차단했습니다."
        )

    engine = get_engine()
    q = engine.dialect.identifier_preparer.quote
    fq_table = f"{q(schema)}.{q(table_name)}"
    quoted_pks = ", ".join(q(c) for c in pk_columns)
    join_cond = " AND ".join(f"t.{q(c)} = s.{q(c)}" for c in pk_columns)
    placeholders = ", ".join(f":p{i}" for i in range(len(pk_columns)))

    def _run(c: Connection) -> int:
        c.execute(text("DROP TABLE IF EXISTS pg_temp._yak_seen_keys"))
        c.execute(
            text(
                f"CREATE TEMP TABLE _yak_seen_keys ON COMMIT DROP AS "
                f"SELECT {quoted_pks} FROM {fq_table} WHERE FALSE"
            )
        )
        insert_sql = text(
            f"INSERT INTO pg_temp._yak_seen_keys ({quoted_pks}) VALUES ({placeholders})"
        )
        for start in range(0, len(unique_keys), chunk_size):
            batch = [
                {f"p{i}": val for i, val in enumerate(key_tuple)}
                for key_tuple in unique_keys[start : start + chunk_size]
            ]
            c.execute(insert_sql, batch)

        result = c.execute(
            text(
                f"UPDATE {fq_table} AS t "
                f"SET is_deleted = TRUE, deleted_at = NOW() "
                f"WHERE NOT t.is_deleted "
                f"  AND NOT EXISTS ("
                f"      SELECT 1 FROM pg_temp._yak_seen_keys AS s "
                f"      WHERE {join_cond}"
                f"  )"
            )
        )
        return int(result.rowcount or 0)

    if conn is not None:
        return _run(conn)
    with engine.begin() as owned_conn:
        return _run(owned_conn)
