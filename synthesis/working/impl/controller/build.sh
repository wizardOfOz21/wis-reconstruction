#!/bin/sh
set -eu
cd "$(dirname "$0")/../view"
case "${1:-all}" in
    pdf) sh tooling/pdf.sh ;;
    pages) sh tooling/pages.sh ;;
    all) sh tooling/pdf.sh && sh tooling/pages.sh ;;
    *) echo "Usage: $0 [pdf|pages|all]" >&2; exit 2 ;;
esac
