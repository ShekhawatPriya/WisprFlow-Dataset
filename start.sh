#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
if [ ! -x .venv/bin/python ]; then
    python3 -m venv .venv
fi
.venv/bin/python -m pip install --quiet -r requirements.txt
.venv/bin/python -m unittest -v
archive="${1:-${OWF_VOICE_DIR:-work}/Voice15-Saved-Transcripts.zip}"
if [ -f "$archive" ]; then
    .venv/bin/python run.py restore "$archive"
fi
exec .venv/bin/python run.py start -n 2
