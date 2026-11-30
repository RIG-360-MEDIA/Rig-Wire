#!/usr/bin/env bash
# bradcast_assemble.sh — FFmpeg audio assembly on Hetzner
# Usage: bash bradcast_assemble.sh <broadcast_id> <wavs_dir>
# e.g.:  bash bradcast_assemble.sh rig_20260623_1400 /root/broadcasts/wavs/rig_20260623_1400
#
# Expects:
#   <wavs_dir>/wav_list.txt  — ordered list of WAV paths (one per line)
#   /root/bradcast/rig_hero_theme.mp3
#   /root/bradcast/rig_bg_bed.mp3
#
# Output: /root/broadcasts/YYYY-MM-DD/<HH>00.mp3

set -euo pipefail

BROADCAST_ID="${1:?Usage: $0 <broadcast_id> <wavs_dir>}"
WAVS_DIR="${2:?Usage: $0 <broadcast_id> <wavs_dir>}"
ASSETS_DIR="/root/bradcast"
HERO="${ASSETS_DIR}/rig_hero_theme.mp3"
BED="${ASSETS_DIR}/rig_bg_bed.mp3"
WAV_LIST="${WAVS_DIR}/wav_list.txt"
WORK_DIR="${WAVS_DIR}/assembly"
mkdir -p "${WORK_DIR}"

# Derive output path from broadcast_id (format: rig_YYYYMMDD_HHMM)
DATE_PART=$(echo "${BROADCAST_ID}" | grep -oP '\d{8}')
HOUR_PART=$(echo "${BROADCAST_ID}" | grep -oP '\d{4}$' | cut -c1-2)
OUT_DATE="${DATE_PART:0:4}-${DATE_PART:4:2}-${DATE_PART:6:2}"
OUT_DIR="/root/broadcasts/${OUT_DATE}"
mkdir -p "${OUT_DIR}"
OUT_MP3="${OUT_DIR}/${HOUR_PART}00.mp3"

echo "[assemble] Broadcast: ${BROADCAST_ID}"
echo "[assemble] WAVs dir:  ${WAVS_DIR}"
echo "[assemble] Output:    ${OUT_MP3}"

# ── Step 1: Build FFmpeg concat list with 0.3-0.5s silence pads ──────────────
SILENCE_SHORT="${WORK_DIR}/sil_short.wav"   # 0.3s between B2-B4
SILENCE_MED="${WORK_DIR}/sil_med.wav"       # 0.5s between stories

ffmpeg -y -loglevel error \
  -f lavfi -i "anullsrc=r=44100:cl=stereo" -t 0.3 \
  "${SILENCE_SHORT}"

ffmpeg -y -loglevel error \
  -f lavfi -i "anullsrc=r=44100:cl=stereo" -t 0.5 \
  "${SILENCE_MED}"

# Read WAV list and build concat file with silences
CONCAT_LIST="${WORK_DIR}/concat.txt"
> "${CONCAT_LIST}"

mapfile -t WAVS < "${WAV_LIST}"
TOTAL=${#WAVS[@]}

for i in "${!WAVS[@]}"; do
  wav="${WAVS[$i]}"
  echo "file '${wav}'" >> "${CONCAT_LIST}"

  # Insert silence based on position
  if [ "${i}" -lt 3 ]; then
    # Between B2/B3/B4 — short gap
    echo "file '${SILENCE_SHORT}'" >> "${CONCAT_LIST}"
  elif [ "${i}" -lt $((TOTAL - 1)) ]; then
    # Between stories — medium gap
    echo "file '${SILENCE_MED}'" >> "${CONCAT_LIST}"
  fi
  # No silence after sign-off (last item)
done

# ── Step 2: Concat all speech to single WAV ───────────────────────────────────
SPEECH_WAV="${WORK_DIR}/speech.wav"
ffmpeg -y -loglevel error \
  -f concat -safe 0 -i "${CONCAT_LIST}" \
  -ar 44100 -ac 2 \
  "${SPEECH_WAV}"

SPEECH_DUR=$(ffprobe -v quiet -show_entries format=duration -of csv=p=0 "${SPEECH_WAV}")
echo "[assemble] Speech duration: ${SPEECH_DUR}s"

# ── Step 3: Mix hero + speech with looped bg bed ──────────────────────────────
#   Layout:
#   t=0       Hero at full volume (15s)
#   t=0       BG bed starts, volume=0.07 (~-23dB rel), delayed 15s
#   t=15      Speech track starts
#   t=end     Music fades out over 5s
TOTAL_DUR=$(echo "${SPEECH_DUR} + 15" | bc)
BED_VOLUME=0.07

ffmpeg -y -loglevel warning \
  -i "${HERO}" \
  -stream_loop -1 -i "${BED}" \
  -i "${SPEECH_WAV}" \
  -filter_complex "
    [0:a]atrim=0:15,asetpts=PTS-STARTPTS,volume=1.0[hero];
    [2:a]adelay=15000|15000,asetpts=PTS-STARTPTS[speech_del];
    [1:a]atrim=0:${TOTAL_DUR},asetpts=PTS-STARTPTS,
         volume=${BED_VOLUME},
         adelay=15000|15000,
         afade=t=out:st=$(echo "${TOTAL_DUR} - 5" | bc):d=5[bed];
    [hero][speech_del]amix=inputs=2:duration=longest:dropout_transition=0[hs];
    [hs][bed]amix=inputs=2:duration=first:dropout_transition=0[mixed];
    [mixed]loudnorm=I=-16:TP=-1.5:LRA=11[out]
  " \
  -map "[out]" \
  -ar 44100 -ac 2 -b:a 192k \
  "${OUT_MP3}"

echo "[assemble] Done -> ${OUT_MP3}"
du -h "${OUT_MP3}"
