#!/usr/bin/env bash
# Re-download the YouTube source + English captions into sources/ (only needed if sources/ is missing).
set -euo pipefail
cd "$(dirname "$0")/.."
.venv/bin/yt-dlp --js-runtimes node -f "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[ext=mp4]" \
  --merge-output-format mp4 --write-subs --sub-langs en --sub-format json3 \
  -o "sources/vidya-mandir.%(ext)s" "https://www.youtube.com/watch?v=6vnQ8c_LVuI"
