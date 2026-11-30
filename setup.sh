#!/usr/bin/env bash
# One-time setup on a new Mac: Python env, ffmpeg, headless Chrome driver.
set -euo pipefail
cd "$(dirname "$0")"
if ! command -v uv >/dev/null; then curl -LsSf https://astral.sh/uv/install.sh | sh; export PATH="$HOME/.local/bin:$PATH"; fi
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
ls "$HOME/Library/Fonts/Zoho Puvi Bold.ttf" >/dev/null 2>&1 || ls fonts/"Zoho Puvi Bold.ttf" >/dev/null 2>&1 \
  || echo "!! Zoho Puvi fonts not found: install them, or copy the .ttf files into ./fonts/"
[ -f sources/A011_10151333_C043.mp4 ] || echo "note: raw clip sources/A011_10151333_C043.mp4 is not in git (263 MB); copy it in to render reel 08"
echo "ready: .venv/bin/python reels.py --preview"
