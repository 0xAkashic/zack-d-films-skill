#!/bin/bash
# Assembly encode — template. Edit the CONFIG block, then run from your
# project root (the folder that contains assembly/ and voice/).
set -e

# ---------- CONFIG ----------
OUTFILE="assembly/My_Video_Final.mp4"   # output MP4
DURATION=42.9                            # seconds = total frames / 30
VOLUME_DB=-1.55                          # final trim: MEASURE the mix loudness
                                         # and set this so the MP4 lands at
                                         # about -15 LUFS, true peak <= -2 dB.
                                         # (Worked example value; yours differs.)
# -----------------------------

cd "$(dirname "$0")/.."

# 1) mix voice + SFX (voice stays dominant; SFX track is pre-levelled in prep.py)
ffmpeg -y -i voice/vo.wav -i assembly/sfx.wav \
  -filter_complex "[0:a][1:a]amix=inputs=2:duration=first:normalize=0" \
  -ar 48000 assembly/mix.wav

# 2) encode: upscale 720x1280 -> 1080x1920, burn captions, loudness trim
ffmpeg -y \
  -framerate 30 -start_number 1 -i assembly/seq/f_%04d.png \
  -i assembly/mix.wav \
  -filter_complex "[0:v]scale=1080:1920:flags=lanczos,unsharp=5:5:0.6:5:5:0.0,subtitles=assembly/captions.ass[vout];[1:a]volume=${VOLUME_DB}dB[aout]" \
  -map "[vout]" -map "[aout]" \
  -c:v libx264 -preset fast -crf 17 -pix_fmt yuv420p -r 30 \
  -c:a aac -b:a 192k -t "$DURATION" -movflags +faststart \
  "$OUTFILE"
echo "ENCODE DONE -> $OUTFILE"

# Loudness rules that matter:
# - Measure the finished MP4 (ffmpeg loudnorm in analysis mode, or ebur128)
#   and adjust VOLUME_DB; never guess.
# - Do NOT use ffmpeg's alimiter as a ceiling — it auto-levels UP.
#   Use loudnorm + pure gain trims only.
