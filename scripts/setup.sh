#!/usr/bin/env bash
# One-time setup. Safe to re-run: prints READY when everything is in place.
set -e
cd "$(dirname "$0")/.."
command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null || { echo "NEED_FFMPEG: install ffmpeg (Mac: brew install ffmpeg)"; exit 1; }
if [ -x .venv/bin/python ] && .venv/bin/python -c "import mediapipe, cv2, PIL, numpy" 2>/dev/null; then echo READY; exit 0; fi
if command -v uv >/dev/null 2>&1; then uv venv -q -p 3.12 .venv && uv pip install -q -p .venv/bin/python -r requirements.txt
else
  for v in python3.12 python3.11 python3.13 python3.10; do command -v $v >/dev/null && PY=$v && break; done
  [ -n "$PY" ] || { echo "NEED_PYTHON: install Python 3.10+"; exit 1; }
  $PY -m venv .venv && .venv/bin/python -m pip install -q -r requirements.txt
fi
.venv/bin/python -c "import mediapipe, cv2, PIL, numpy; print('READY')"
