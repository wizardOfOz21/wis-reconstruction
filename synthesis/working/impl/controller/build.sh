#!/bin/sh
set -eu
cd "$(dirname "$0")/../view"
case "${1:-all}" in
    pdf) exec sh tooling/pdf.sh ;;
    all|docx) sh tooling/pdf.sh ;;
    *) echo "Usage: $0 [all|pdf|docx]" >&2; exit 2 ;;
esac
export PYTHONPATH="$PWD/tooling/.deps${PYTHONPATH:+:$PYTHONPATH}"
py="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
if [ ! -x "$py" ]; then py=python3; fi
exec "$py" tooling/docx_view.py
