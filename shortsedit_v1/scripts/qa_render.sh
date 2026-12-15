#!/usr/bin/env bash
# QA for a finished /professionalshot video: a 2 fps contact sheet to look at, a 12 fps strip
# of the first 2 seconds (hook timing), loudness / true peak, and basic specs.
#   bash qa_render.sh final.mp4 [outdir]
set -euo pipefail
f="$1"; o="${2:-qa}"; mkdir -p "$o"
ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,r_frame_rate:format=duration \
  -of default=nw=1 "$f" | tee "$o/specs.txt"
ffmpeg -v error -y -i "$f" -vf "fps=2,scale=-2:420,tile=8x3" "$o/sheet_%02d.jpg"
ffmpeg -v error -y -t 2 -i "$f" -vf "fps=12,scale=-2:360,tile=12x2" -frames:v 1 "$o/hook_strip.jpg"
ffmpeg -v info -i "$f" -map 0:a:0 -af ebur128=peak=true -f null - 2>&1 \
  | grep -E "^\s+(I:|LRA:|Peak:)" | tail -3 | tee "$o/loudness.txt"
echo "sheets: $(ls "$o"/sheet_*.jpg | wc -l)  -> $o/"
