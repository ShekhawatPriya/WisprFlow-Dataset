#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
if [ ! -x .venv/bin/python ]; then
    python3 -m venv .venv
fi
.venv/bin/python -m pip install --quiet -r requirements.txt
.venv/bin/python -m unittest -v
exec .venv/bin/python run.py start -n 2
