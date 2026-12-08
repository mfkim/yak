from __future__ import annotations

import datetime
import gzip
import json
import os
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any, Self, TextIO

DEFAULT_BRONZE_DIR = Path("data/bronze")


def get_bronze_run_dir(run_date: str | None = None) -> Path:
    base_dir = Path(os.environ.get("BRONZE_DIR", str(DEFAULT_BRONZE_DIR)))
    tag = (
        run_date
        or os.environ.get("BRONZE_RUN_DATE")
        or datetime.date.today().strftime("%Y%m%d")
    )
    return base_dir / tag


class BronzeWriter:
    """API 100% 원본 응답을 .jsonl.gz + 열람용 샘플 JSON으로 동시 저장"""

    def __init__(
        self,
        source_name: str,
        *,
        run_date: str | None = None,
        sample_limit: int = 20,
        append: bool = False,
        enabled: bool | None = None,
    ) -> None:
        self.source_name = source_name
        self.sample_limit = sample_limit
        self.append = append
        self.enabled = (
            os.environ.get("BRONZE_ENABLED", "1").strip() != "0"
            if enabled is None
            else enabled
        )
        self.run_dir = get_bronze_run_dir(run_date)
        self.sample_dir = self.run_dir / "samples"
        self.jsonl_path = self.run_dir / f"{source_name}.jsonl.gz"
        self.sample_path = self.sample_dir / f"{source_name}_sample.json"
        self.manifest_path = self.run_dir / "manifest.json"
        self._fp: TextIO | None = None
        self._samples: list[dict[str, Any]] = []
        self.rows_written = 0

    def __enter__(self) -> Self:
        if not self.enabled:
            return self
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.sample_dir.mkdir(parents=True, exist_ok=True)
        mode = "at" if self.append else "wt"
        self._fp = gzip.open(self.jsonl_path, mode, encoding="utf-8", compresslevel=6)
        return self

    def write_batch(self, items: Iterable[dict[str, Any]]) -> int:
        if not self.enabled or self._fp is None:
            return 0
        count = 0
        for item in items:
            self._fp.write(json.dumps(item, ensure_ascii=False, default=str) + "\n")
            if len(self._samples) < self.sample_limit:
                self._samples.append(item)
            count += 1
        self.rows_written += count
        return count

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        if not self.enabled:
            return
        if self._fp is not None:
            self._fp.close()
            self._fp = None

        if self._samples and not (self.append and self.sample_path.exists()):
            self.sample_path.write_text(
                json.dumps(self._samples, ensure_ascii=False, indent=2, default=str),
                encoding="utf-8",
            )

        if self.jsonl_path.exists():
            self._update_manifest(completed=exc_type is None)
            size_mb = self.jsonl_path.stat().st_size / (1024 * 1024)
            print(
                f"  [Bronze] {self.jsonl_path} "
                f"({self.rows_written:,}건 기록, {size_mb:.2f} MB)"
            )

    def _update_manifest(self, *, completed: bool) -> None:
        manifest: dict[str, Any] = {}
        if self.manifest_path.exists():
            try:
                manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
            except ValueError:
                manifest = {}
        sources = manifest.setdefault("sources", {})
        prev = sources.get(self.source_name, {})
        prev_rows = int(prev.get("rows_written", 0)) if self.append else 0
        sources[self.source_name] = {
            "file": self.jsonl_path.name,
            "sample_file": f"samples/{self.sample_path.name}",
            "rows_written": prev_rows + self.rows_written,
            "size_bytes": self.jsonl_path.stat().st_size,
            "completed": completed,
            "updated_at": datetime.datetime.now(datetime.UTC).isoformat(),
        }
        manifest["run_dir"] = str(self.run_dir)
        self.manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


def iter_bronze_records(jsonl_gz_path: str | Path) -> Iterator[dict[str, Any]]:
    """오프라인 리플레이용: .jsonl.gz 파일에서 원본 dict를 한 행씩 스트리밍 읽기"""
    with gzip.open(jsonl_gz_path, "rt", encoding="utf-8") as fp:
        for line in fp:
            text = line.strip()
            if text:
                yield json.loads(text)
