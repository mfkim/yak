#!/usr/bin/env bash
# yak 무인 정기 배치 실행 래퍼 (cron / systemd timer 공용)
# 사용법: ./scripts/run_batch.sh daily|weekly|monthly|external
set -euo pipefail

MODE="${1:-}"
if [[ -z "${MODE}" ]]; then
  echo "Usage: $0 <daily|weekly|monthly|external>" >&2
  exit 2
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
LOG_DIR="${PROJECT_DIR}/logs"
mkdir -p "${LOG_DIR}"

STAMP="$(date +%Y%m%d_%H%M%S)"
LOG_FILE="${LOG_DIR}/batch_${MODE}_${STAMP}.log"

cd "${PROJECT_DIR}"

case "${MODE}" in
  daily|weekly|monthly)
    CMD=(uv run yak sync "${MODE}")
    ;;
  external)
    CMD=(uv run yak sync external --workers 4 --refresh-days 180)
    ;;
  *)
    echo "Unsupported batch mode: ${MODE}" >&2
    exit 2
    ;;
esac

{
  echo "=== [yak batch:${MODE}] started at $(date -Iseconds) ==="
  "${CMD[@]}"
  echo "=== [yak batch:${MODE}] finished successfully at $(date -Iseconds) ==="
} 2>&1 | tee -a "${LOG_FILE}"

# 30일 초과 배치 로그 자동 정리
find "${LOG_DIR}" -maxdepth 1 -type f -name 'batch_*.log' -mtime +30 -delete 2>/dev/null || true
