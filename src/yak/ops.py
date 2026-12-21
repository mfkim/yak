from __future__ import annotations

import hashlib
import logging
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime

import httpx
from sqlalchemy import text

from yak.config import get_settings
from yak.db import UpsertStats, get_engine

logger = logging.getLogger("yak.ops")


class WapViolationError(RuntimeError):
    """직전 정상 스냅샷 대비 비정상적 건수 급감 감지(WAP 품질 게이트 차단)."""


class PipelineLockError(RuntimeError):
    """다른 ETL 동기화 또는 마트 갱신 프로세스가 이미 실행 중일 때 발생."""


_LOCK_GUARD = threading.RLock()
_HELD_LOCKS: dict[str, int] = {}


def _advisory_lock_key(lock_name: str) -> int:
    digest = hashlib.sha256(lock_name.encode("utf-8")).digest()[:8]
    return int.from_bytes(digest, byteorder="big", signed=True)


@contextmanager
def pipeline_lock(lock_name: str = "yak:pipeline") -> Iterator[None]:
    """PostgreSQL 세션 단위 Advisory Lock(재진입 지원)으로 배치·마트 갱신 동시 실행 차단."""
    with _LOCK_GUARD:
        held = _HELD_LOCKS.get(lock_name, 0)
        if held > 0:
            _HELD_LOCKS[lock_name] = held + 1
            reentered = True
        else:
            reentered = False

    if reentered:
        try:
            yield
        finally:
            with _LOCK_GUARD:
                rem = _HELD_LOCKS.get(lock_name, 1) - 1
                if rem <= 0:
                    _HELD_LOCKS.pop(lock_name, None)
                else:
                    _HELD_LOCKS[lock_name] = rem
        return

    key = _advisory_lock_key(lock_name)
    engine = get_engine()
    conn = engine.connect().execution_options(isolation_level="AUTOCOMMIT")
    acquired = False
    try:
        acquired = bool(
            conn.execute(
                text("SELECT pg_try_advisory_lock(:key)"), {"key": key}
            ).scalar_one()
        )
        if not acquired:
            raise PipelineLockError(
                f"다른 yak 배치/갱신 작업이 이미 실행 중입니다 (lock={lock_name})."
            )
        with _LOCK_GUARD:
            _HELD_LOCKS[lock_name] = 1
        yield
    finally:
        if acquired:
            with _LOCK_GUARD:
                _HELD_LOCKS.pop(lock_name, None)
            try:
                conn.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": key})
            except Exception as exc:  # noqa: BLE001
                logger.debug("Advisory unlock ignored (connection closing): %s", exc)
        conn.close()


@dataclass
class RunContext:
    run_id: int
    source_name: str
    schema_name: str
    run_mode: str
    watermark_from: str | None = None
    watermark_to: str | None = None
    api_total_count: int | None = None
    bronze_path: str | None = None
    stats: UpsertStats = field(default_factory=UpsertStats)

    def assert_wap_safe(
        self,
        current_count: int,
        *,
        max_drop_ratio: float | None = None,
        min_baseline: int = 100,
    ) -> None:
        """전량/주간/월간 적재 시 직전 성공 건수 대비 급감 여부를 검사."""
        if self.run_mode not in {"full", "weekly", "monthly"}:
            return
        ratio = (
            get_settings().wap_max_drop_ratio
            if max_drop_ratio is None
            else max_drop_ratio
        )
        prev = get_last_watermark(self.source_name)
        if not prev or prev["last_api_total"] is None:
            return
        baseline = int(prev["last_api_total"])
        if baseline < min_baseline:
            return
        drop_ratio = (baseline - current_count) / baseline
        if drop_ratio > ratio:
            raise WapViolationError(
                f"[WAP 차단] {self.source_name}: 직전 {baseline:,}건 -> 현재 {current_count:,}건 "
                f"({drop_ratio * 100:.1f}% 급감, 허용치 {ratio * 100:.1f}%)"
            )


def get_last_watermark(source_name: str) -> dict[str, object] | None:
    engine = get_engine()
    with engine.connect() as conn:
        row = (
            conn.execute(
                text(
                    "SELECT source_name, schema_name, last_watermark, last_run_id, "
                    "       last_api_total, last_success_at "
                    "FROM ops.etl_watermarks WHERE source_name = :source_name"
                ),
                {"source_name": source_name},
            )
            .mappings()
            .first()
        )
    return dict(row) if row else None


def send_ops_alert(
    title: str,
    message: str,
    *,
    level: str = "error",
    source: str | None = None,
    run_mode: str | None = None,
    webhook_url: str | None = None,
) -> bool:
    """배치 실패·WAP 차단 시 선택적 Webhook 알림 발송 (미설정·장애 시 Fail-Open)."""
    url = (
        webhook_url.strip()
        if webhook_url is not None
        else (get_settings().alert_webhook_url or "")
    )
    if not url:
        return False

    tag = "WARNING" if level == "warning" else "ERROR"
    meta_parts = [p for p in (source, run_mode) if p]
    meta_suffix = f" ({' / '.join(meta_parts)})" if meta_parts else ""
    body = f"[yak:{tag}] {title}{meta_suffix}\n{message}"

    is_discord = "discord.com/api/webhooks/" in url or "discordapp.com/api/webhooks/" in url
    payload: dict[str, object]
    if is_discord:
        payload = {"content": body[:1900]}
    else:
        payload = {
            "text": body[:3500],
            "level": level,
            "title": title,
            "source": source,
            "run_mode": run_mode,
            "timestamp": datetime.now(UTC).isoformat(),
        }

    try:
        resp = httpx.post(url, json=payload, timeout=5.0)
        resp.raise_for_status()
        return True
    except Exception as exc:  # noqa: BLE001
        logger.warning("Ops webhook alert delivery failed (fail-open): %s", exc)
        return False


@contextmanager
def etl_run(
    source_name: str,
    *,
    schema_name: str = "src",
    run_mode: str = "full",
    watermark_from: str | None = None,
    watermark_to: str | None = None,
) -> Iterator[RunContext]:
    """ops.etl_run_logs 시작/종료와 ops.etl_watermarks 갱신을 자동 관리하는 컨텍스트."""
    engine = get_engine()
    with engine.begin() as conn:
        run_id = conn.execute(
            text(
                "INSERT INTO ops.etl_run_logs "
                "  (schema_name, source_name, run_mode, watermark_from, watermark_to, status) "
                "VALUES (:schema_name, :source_name, :run_mode, :watermark_from, :watermark_to, 'RUNNING') "
                "RETURNING run_id"
            ),
            {
                "schema_name": schema_name,
                "source_name": source_name,
                "run_mode": run_mode,
                "watermark_from": watermark_from,
                "watermark_to": watermark_to,
            },
        ).scalar_one()

    ctx = RunContext(
        run_id=int(run_id),
        source_name=source_name,
        schema_name=schema_name,
        run_mode=run_mode,
        watermark_from=watermark_from,
        watermark_to=watermark_to,
    )

    try:
        yield ctx
    except WapViolationError as exc:
        _finish_run(ctx, status="ROLLED_BACK", error_message=str(exc))
        send_ops_alert(
            "WAP 무결성 가드 차단 (ROLLED_BACK)",
            str(exc),
            level="warning",
            source=source_name,
            run_mode=run_mode,
        )
        raise
    except Exception as exc:
        err_text = f"{type(exc).__name__}: {exc}"
        _finish_run(ctx, status="FAILED", error_message=err_text)
        send_ops_alert(
            "ETL 배치 실행 실패 (FAILED)",
            err_text,
            level="error",
            source=source_name,
            run_mode=run_mode,
        )
        raise
    else:
        _finish_run(ctx, status="SUCCESS", error_message=None)


def _finish_run(ctx: RunContext, *, status: str, error_message: str | None) -> None:
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE ops.etl_run_logs "
                "SET finished_at     = GREATEST(NOW(), started_at), "
                "    duration_sec    = ROUND(EXTRACT(EPOCH FROM GREATEST(NOW() - started_at, INTERVAL '0 seconds'))::numeric, 2), "
                "    watermark_to    = COALESCE(:watermark_to, watermark_to), "
                "    api_total_count = :api_total_count, "
                "    rows_fetched    = :rows_fetched, "
                "    rows_inserted   = :rows_inserted, "
                "    rows_updated    = :rows_updated, "
                "    rows_unchanged  = :rows_unchanged, "
                "    rows_deleted    = :rows_deleted, "
                "    bronze_path     = :bronze_path, "
                "    status          = :status, "
                "    error_message   = :error_message "
                "WHERE run_id = :run_id"
            ),
            {
                "run_id": ctx.run_id,
                "watermark_to": ctx.watermark_to,
                "api_total_count": ctx.api_total_count,
                "rows_fetched": ctx.stats.fetched,
                "rows_inserted": ctx.stats.inserted,
                "rows_updated": ctx.stats.updated,
                "rows_unchanged": ctx.stats.unchanged,
                "rows_deleted": ctx.stats.deleted,
                "bronze_path": ctx.bronze_path,
                "status": status,
                "error_message": error_message,
            },
        )

        if status == "SUCCESS":
            update_api_total = (
                ctx.run_mode in {"full", "weekly", "monthly"}
                and ctx.api_total_count is not None
            )
            conn.execute(
                text(
                    "INSERT INTO ops.etl_watermarks "
                    "  (source_name, schema_name, last_watermark, last_run_id, last_api_total, last_success_at) "
                    "VALUES (:source_name, :schema_name, :last_watermark, :last_run_id, :last_api_total, NOW()) "
                    "ON CONFLICT (source_name) DO UPDATE SET "
                    "  schema_name     = EXCLUDED.schema_name, "
                    "  last_watermark  = COALESCE(EXCLUDED.last_watermark, ops.etl_watermarks.last_watermark), "
                    "  last_run_id     = EXCLUDED.last_run_id, "
                    "  last_api_total  = CASE WHEN :update_api_total THEN EXCLUDED.last_api_total "
                    "                         ELSE ops.etl_watermarks.last_api_total END, "
                    "  last_success_at = NOW()"
                ),
                {
                    "source_name": ctx.source_name,
                    "schema_name": ctx.schema_name,
                    "last_watermark": ctx.watermark_to,
                    "last_run_id": ctx.run_id,
                    "last_api_total": ctx.api_total_count if update_api_total else None,
                    "update_api_total": update_api_total,
                },
            )
