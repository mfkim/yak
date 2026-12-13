#!/usr/bin/env bash
set -Eeuo pipefail

BATCH_SIZE="${1:-1000}"
DELAY="${2:-0.5}"
MAX_BATCHES="${3:-45}"
COOLDOWN_SEC=300
MAX_CONSECUTIVE_FAILS=3

PROJECT_DIR="/home/mingu/mfkim/yak"
LOG_FILE="${PROJECT_DIR}/logs/nedrug_backfill.log"
LOCK_FILE="/tmp/yak-nedrug.lock"
STOP_FILE="/tmp/yak-nedrug.stop"
UV_BIN="$(command -v uv || echo "/home/mingu/.local/bin/uv")"

cd "${PROJECT_DIR}"
rm -f "${STOP_FILE}"

exec 9>"${LOCK_FILE}"
if ! flock -n 9; then
  echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] [SKIP] 이미 nedrug 백필 프로세스가 실행 중입니다." | tee -a "${LOG_FILE}"
  exit 0
fi

export PYTHONUNBUFFERED=1
CONSECUTIVE_FAILS=0

echo "================================================================" | tee -a "${LOG_FILE}"
echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] [BACKFILL START] batch=${BATCH_SIZE} delay=${DELAY}s max_batches=${MAX_BATCHES}" | tee -a "${LOG_FILE}"

for ((b=1; b<=MAX_BATCHES; b++)); do
  if [[ -f "${STOP_FILE}" ]]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] [STOP] ${STOP_FILE} 감지로 정상 중단합니다." | tee -a "${LOG_FILE}"
    rm -f "${STOP_FILE}"
    break
  fi

  REMAINING=$("${UV_BIN}" run python -c "from yak.etl.nedrug.sync import select_nedrug_candidates; print(len(select_nedrug_candidates(limit=1)))")
  if [[ "${REMAINING}" == "0" ]]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] [DONE] 남은 1·2순위 수집 대상이 없습니다." | tee -a "${LOG_FILE}"
    break
  fi

  echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] [BATCH ${b}/${MAX_BATCHES}] 시작" | tee -a "${LOG_FILE}"

  if "${UV_BIN}" run yak sync nedrug --limit "${BATCH_SIZE}" --delay "${DELAY}" 2>&1 | tee -a "${LOG_FILE}"; then
    CONSECUTIVE_FAILS=0
  else
    CONSECUTIVE_FAILS=$((CONSECUTIVE_FAILS + 1))
    echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] [WARN] 배치 실패 (${CONSECUTIVE_FAILS}/${MAX_CONSECUTIVE_FAILS})" | tee -a "${LOG_FILE}"
    if (( CONSECUTIVE_FAILS >= MAX_CONSECUTIVE_FAILS )); then
      echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] [ABORT] 연속 ${MAX_CONSECUTIVE_FAILS}회 배치 실패 — 서버 보호를 위해 백필을 중단합니다." | tee -a "${LOG_FILE}"
      exit 1
    fi
    echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] [COOLDOWN] ${COOLDOWN_SEC}초 대기 후 재시도..." | tee -a "${LOG_FILE}"
    sleep "${COOLDOWN_SEC}"
  fi
done

echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] [BACKFILL END]" | tee -a "${LOG_FILE}"
