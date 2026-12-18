#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/tooling/.deps${PYTHONPATH:+:$PYTHONPATH}"
for py in python3 "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"; do
    if "$py" -c 'import sys; assert sys.version_info >= (3,11); import pages, pypandoc' 2>/dev/null; then
        exec "$py" tooling/render_pages.py
    fi
done
echo "Нужен Python 3.11+. В view выполните python3 -m pip install -t tooling/.deps -r tooling/requirements.txt" >&2
exit 1
