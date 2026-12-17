#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then python3 -m venv .venv; fi
if ! .venv/bin/python -c 'import fastapi,uvicorn,sklearn,pandas,cryptography,pypdf,multipart' 2>/dev/null; then
 .venv/bin/python -m pip install -r requirements.txt
fi
echo 'Open http://127.0.0.1:8765 in your browser. Keep this terminal open.'
exec .venv/bin/python app.py
