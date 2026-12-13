from __future__ import annotations

import datetime
import gzip
import hashlib
import json
import os
from collections.abc import Iterable, Iterator
from pathlib import Path
from types import TracebackType
from typing import Any, Self

from yak.config import get_settings


class BronzeWriter:
    """원천 API 응답을 무손실 .jsonl.gz + sample.json(20건) + manifest.json으로 원자적 저장."""

    def __init__(
        self,
        source_name: str,
        *,
        mode: str = "full",
        run_date: str | None = None,
        run_id: int | str | None = None,
        overwrite: bool = False,
        sample_limit: int = 20,
        base_dir: Path | None = None,
    ) -> None:
        if mode not in {"full", "delta"}:
            raise ValueError(f"Bronze mode는 'full' 또는 'delta'여야 합니다: {mode}")
        self.source_name = source_name
        self.mode = mode
        self.run_date = run_date or datetime.datetime.now().strftime("%Y%m%d")
        self.run_id = run_id
        self.overwrite = overwrite
        self.sample_limit = sample_limit
        self.base_dir = base_dir or get_settings().bronze_dir

        self.run_dir = self.base_dir / self.mode / self.run_date
        self.sample_dir = self.run_dir / "samples"
        stem = self._resolve_stem()
        self.file_path = self.run_dir / f"{stem}.jsonl.gz"
        self.tmp_path = self.run_dir / f".{stem}.jsonl.gz.tmp"
        self.sample_path = self.sample_dir / f"{stem}_sample.json"
        self.manifest_path = self.run_dir / "manifest.json"

        self._gz: gzip.GzipFile | None = None
        self.record_count = 0
        self.api_total_count: int | None = None
        self._samples: list[dict[str, Any]] = []

    def _resolve_stem(self) -> str:
        base = (
            f"{self.source_name}_run{self.run_id}"
            if self.run_id is not None
            else self.source_name
        )
        if self.overwrite:
            return base
        candidate = base
        seq = 2
        while (self.run_dir / f"{candidate}.jsonl.gz").exists():
            candidate = f"{base}_r{seq:02d}"
            seq += 1
        return candidate

    def __enter__(self) -> Self:
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.sample_dir.mkdir(parents=True, exist_ok=True)
        self._gz = gzip.open(
            self.tmp_path, mode="wt", encoding="utf-8", compresslevel=6
        )
        return self

    def write(self, record: dict[str, Any]) -> None:
        if self._gz is None:
            raise RuntimeError("BronzeWriter는 with 문 안에서 사용해야 합니다.")
        self._gz.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
        self.record_count += 1
        if len(self._samples) < self.sample_limit:
            self._samples.append(record)

    def write_many(self, records: Iterable[dict[str, Any]]) -> int:
        cnt = 0
        for rec in records:
            self.write(rec)
            cnt += 1
        return cnt

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if self._gz is not None:
            self._gz.close()
            self._gz = None

        if exc_type is not None:
            if self.tmp_path.exists():
                self.tmp_path.unlink()
            return

        os.replace(self.tmp_path, self.file_path)
        self._write_sample()
        self._update_manifest()

    def _write_sample(self) -> None:
        tmp_sample = self.sample_dir / f".{self.sample_path.name}.tmp"
        tmp_sample.write_text(
            json.dumps(self._samples, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        os.replace(tmp_sample, self.sample_path)

    def _update_manifest(self) -> None:
        sha256 = hashlib.sha256()
        with self.file_path.open("rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                sha256.update(chunk)

        manifest: dict[str, Any] = {}
        if self.manifest_path.exists():
            manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))

        manifest.setdefault("mode", self.mode)
        manifest.setdefault("run_date", self.run_date)
        sources = manifest.setdefault("sources", {})

        entry: dict[str, Any] = {
            "file": self.file_path.name,
            "sample_file": f"samples/{self.sample_path.name}",
            "record_count": self.record_count,
            "api_total_count": self.api_total_count,
            "size_bytes": self.file_path.stat().st_size,
            "sha256": sha256.hexdigest(),
            "saved_at_utc": datetime.datetime.now(datetime.UTC).isoformat(),
        }
        if self.run_id is not None:
            entry["run_id"] = self.run_id

        prev = sources.get(self.source_name)
        runs: list[dict[str, Any]] = []
        if isinstance(prev, dict):
            if isinstance(prev.get("runs"), list):
                runs = [r for r in prev["runs"] if isinstance(r, dict)]
            elif "file" in prev:
                legacy = {
                    k: v
                    for k, v in prev.items()
                    if k not in {"runs", "run_count", "total_record_count"}
                }
                runs = [legacy]

        runs = [r for r in runs if r.get("file") != entry["file"]]
        runs.append(entry)

        sources[self.source_name] = {
            **entry,
            "run_count": len(runs),
            "total_record_count": sum(int(r.get("record_count", 0)) for r in runs),
            "runs": runs,
        }

        tmp_manifest = self.run_dir / f".manifest.{os.getpid()}.json.tmp"
        tmp_manifest.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.replace(tmp_manifest, self.manifest_path)

    @property
    def relative_path(self) -> str:
        return f"{self.mode}/{self.run_date}/{self.file_path.name}"


def iter_bronze(file_path: Path) -> Iterator[dict[str, Any]]:
    """저장된 Bronze .jsonl.gz 파일을 스트리밍으로 읽기."""
    with gzip.open(file_path, mode="rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)
