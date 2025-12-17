#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT_DIR"
source venv/bin/activate
export PYTHONPATH="$ROOT_DIR"
if [ ! -f config/settings.yaml ]; then
  cp config/settings.demo.yaml config/settings.yaml
  echo "Copied config/settings.demo.yaml to config/settings.yaml for demo run"
fi
mkdir -p demo/data demo/logs
if [ ! -f demo/assets/videos/demo_clip.mp4 ]; then
  echo "Demo video missing. Run demo/make_blank_video.sh first or drop any MP4 at demo/assets/videos/demo_clip.mp4"
  exit 1
fi
social-pipeline refresh-trends
social-pipeline index-videos
social-pipeline preview-matches --limit 1
social-pipeline run-once --dry-run
