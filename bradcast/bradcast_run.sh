#!/usr/bin/env bash
# bradcast_run.sh — Master orchestration script for Rig World Brief
# Runs the full pipeline: engine → copy to TRIJYA-8 → TTS → copy back → assemble
#
# Install cron on Hetzner:
#   crontab -e
#   0 * * * * /root/bradcast/bradcast_run.sh >> /root/broadcasts/logs/cron.log 2>&1
#
# Prerequisites on Hetzner:
#   - Docker with rig-backend container running
#   - SSH key auth to TRIJYA-8 (user: sshuser, via hetzner jump)
#   - /root/bradcast/ contains: bradcast_assemble.sh, rig_hero_theme.mp3, rig_bg_bed.mp3
#   - /root/broadcasts/logs/ exists

set -euo pipefail

HETZNER_SCRIPT_DIR="/root/rig/scripts/bradcast"
DOCKER_CONTAINER="rig-backend"
TRIJYA_IP="${TRIJYA_IP:?set TRIJYA_IP}"
TRIJYA_USER="sshuser"
TRIJYA_PASS="${TRIJYA_PASS:?set TRIJYA_PASS}"
TRIJYA_HOME="/Users/sshuser"                  # maps to C:\Users\sshuser via Windows OpenSSH
TRIJYA_WAVS="${TRIJYA_HOME}/broadcast_wavs"
TRIJYA_RUNNER="${TRIJYA_HOME}/bradcast_tts_runner.py"
HETZNER_WAVS="/root/broadcasts/wavs"
ASSETS_DIR="/root/bradcast"
LOG_DIR="/root/broadcasts/logs"
mkdir -p "${LOG_DIR}" "${HETZNER_WAVS}"

# sshpass wrappers — TRIJYA-8 uses password auth only
T_SSH="sshpass -p ${TRIJYA_PASS} ssh -o StrictHostKeyChecking=no ${TRIJYA_USER}@${TRIJYA_IP}"
T_SCP="sshpass -p ${TRIJYA_PASS} scp -o StrictHostKeyChecking=no"

TIMESTAMP=$(date +"%Y-%m-%d %H:%M:%S")
echo ""
echo "=========================================="
echo "[bradcast] ${TIMESTAMP}"
echo "=========================================="

# ── Step 1: Script engine inside Docker ───────────────────────────────────────
echo "[1/5] Running script engine..."
ENGINE_OUTPUT=$(docker exec "${DOCKER_CONTAINER}" \
  python /app/scripts/bradcast/bradcast_script_engine.py 2>&1)
echo "${ENGINE_OUTPUT}"

# Extract broadcast_id from output
BROADCAST_ID=$(echo "${ENGINE_OUTPUT}" | grep -oP 'rig_\d{8}_\d{4}' | tail -1)
if [ -z "${BROADCAST_ID}" ]; then
  echo "[ERROR] Could not extract broadcast_id from engine output. Aborting."
  exit 1
fi
JSON_PATH="${HETZNER_SCRIPT_DIR}/output/${BROADCAST_ID}.json"
echo "[1/5] Broadcast ID: ${BROADCAST_ID}"
echo "[1/5] JSON: ${JSON_PATH}"

# ── Step 2: Copy JSON + TTS runner to TRIJYA-8 ───────────────────────────────
echo "[2/5] Copying JSON and runner to TRIJYA-8..."
${T_SCP} "${JSON_PATH}" "${TRIJYA_USER}@${TRIJYA_IP}:${TRIJYA_HOME}/${BROADCAST_ID}.json"
${T_SCP} "${ASSETS_DIR}/bradcast_tts_runner.py" "${TRIJYA_USER}@${TRIJYA_IP}:${TRIJYA_RUNNER}"
echo "[2/5] Done."

# ── Step 3: Run TTS on TRIJYA-8 ──────────────────────────────────────────────
echo "[3/5] Running TTS on TRIJYA-8 (this takes ~15-25 minutes)..."
${T_SSH} "python ${TRIJYA_RUNNER} ${TRIJYA_HOME}/${BROADCAST_ID}.json"
echo "[3/5] TTS complete."

# ── Step 4: Copy WAVs back to Hetzner ────────────────────────────────────────
echo "[4/5] Copying WAVs back to Hetzner..."
LOCAL_WAVS="${HETZNER_WAVS}/${BROADCAST_ID}"
mkdir -p "${LOCAL_WAVS}"
# Copy WAVs without -r (Windows OpenSSH doesn't support recursive scp)
${T_SCP} "${TRIJYA_USER}@${TRIJYA_IP}:${TRIJYA_WAVS}/${BROADCAST_ID}/*.wav" \
         "${TRIJYA_USER}@${TRIJYA_IP}:${TRIJYA_WAVS}/${BROADCAST_ID}/wav_list.txt" \
         "${LOCAL_WAVS}/"
echo "[4/5] WAVs at ${LOCAL_WAVS}: $(ls ${LOCAL_WAVS}/*.wav 2>/dev/null | wc -l) files"

# Fix Windows backslash paths in wav_list.txt to Linux paths
python3 "${ASSETS_DIR}/fix_wavlist.py" "${LOCAL_WAVS}"

# ── Step 5: FFmpeg assembly ───────────────────────────────────────────────────
echo "[5/5] Assembling final MP3..."
bash "${ASSETS_DIR}/bradcast_assemble.sh" "${BROADCAST_ID}" "${LOCAL_WAVS}"

echo ""
echo "[bradcast] Pipeline complete for ${BROADCAST_ID}"
echo "[bradcast] $(date +"%Y-%m-%d %H:%M:%S")"
