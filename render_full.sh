#!/usr/bin/env bash
set -euo pipefail

mkdir -p out/vinland_viking/frames out/vinland_viking/qa

LOG="out/vinland_viking/render_progress.log"
echo "[$(date -u '+%Y-%m-%dT%H:%M:%SZ')] Starting full 1050-frame EEVEE Next render (720x1280, 16 samples)" | tee -a "$LOG"

for sid in 1 2 3 4 5 6 7; do
    echo "[$(date -u '+%Y-%m-%dT%H:%M:%SZ')] Rendering shot $sid..." | tee -a "$LOG"
    python3 templates/scripts/render_blender.py \
        --story shorts/vinland_viking/story_vinland.py \
        --mode render-shots \
        --out-dir out/vinland_viking \
        --samples 16 \
        --shots "$sid" \
        --no-stitch
    cnt=$(find "out/vinland_viking/frames/shot_0${sid}" -maxdepth 1 -name 'frame_*.png' 2>/dev/null | wc -l)
    echo "[$(date -u '+%Y-%m-%dT%H:%M:%SZ')] Shot $sid complete ($cnt frames)" | tee -a "$LOG"
done

echo "[$(date -u '+%Y-%m-%dT%H:%M:%SZ')] Assembling 720x1280 @ 30fps CFR MP4 with captions, HUD & -14 LUFS audio..." | tee -a "$LOG"
python3 templates/scripts/assemble_ffmpeg.py \
    --timeline out/vinland_viking/timeline.json \
    --frames-dir out/vinland_viking/frames \
    --audio shorts/vinland_viking/audio/mix.wav \
    --words shorts/vinland_viking/voice/words.json \
    --out out/vinland_viking/vinland_viking-720p.mp4

echo "[$(date -u '+%Y-%m-%dT%H:%M:%SZ')] Running frame-by-frame QA (short_qa.py)..." | tee -a "$LOG"
python3 templates/scripts/short_qa.py \
    out/vinland_viking/vinland_viking-720p.mp4 \
    out/vinland_viking/qa \
    out/vinland_viking/shots_qa.json

echo "[$(date -u '+%Y-%m-%dT%H:%M:%SZ')] ALL DONE -> out/vinland_viking/vinland_viking-720p.mp4" | tee -a "$LOG"
