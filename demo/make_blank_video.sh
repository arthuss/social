#!/usr/bin/env bash
set -euo pipefail
TARGET=${1:-demo/assets/videos/demo_clip.mp4}
mkdir -p "$(dirname "$TARGET")"
ffmpeg -y -f lavfi -i color=c=black:s=720x1280:d=2 -vf "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='TagPilot Demo':fontcolor=white:fontsize=48:x=(w-text_w)/2:y=(h-text_h)/2" -c:v libx264 -pix_fmt yuv420p "$TARGET"
echo "Created $TARGET"
