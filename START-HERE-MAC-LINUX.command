#!/bin/bash
# ELECTRA CODE — start the app on macOS or Linux.
cd "$(dirname "$0")" || exit 1
echo
echo "   ELECTRA CODE"
echo "   ============"
echo

PY=""
for candidate in python3 python; do
    if command -v "$candidate" >/dev/null 2>&1; then PY="$candidate"; break; fi
done

if [ -z "$PY" ]; then
    echo "   Python is not installed, so the app cannot start."
    echo "   Install it once from https://www.python.org/downloads/"
    echo "   then run this file again."
    echo
    read -r -p "   Press Enter to close."
    exit 1
fi

if ! "$PY" -c "import pymupdf" >/dev/null 2>&1; then
    echo "   First run only: installing the two libraries this needs."
    echo
    "$PY" -m pip install --quiet --upgrade pymupdf pillow
fi

echo "   Starting. Your browser opens by itself in a moment."
echo "   Leave this window open while you use the app."
echo "   Press Ctrl+C to stop."
echo
"$PY" run.py serve
echo
read -r -p "   The app has stopped. Press Enter to close."
