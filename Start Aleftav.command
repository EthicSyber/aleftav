#!/usr/bin/env bash
# Start Aleftav from a source checkout on http://localhost:8000 (needs only Python 3, which macOS includes).
# If you installed it with pip, just run:  aleftav serve
cd "$(dirname "$0")"
PYTHONPATH=src exec python3 -m aleftav serve --port "${1:-8000}"
