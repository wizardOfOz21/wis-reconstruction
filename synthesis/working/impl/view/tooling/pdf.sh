#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p build
export SOURCE_DATE_EPOCH=1797552000
tectonic -Z "search-path=$PWD/../model/coursework" \
    -Z "search-path=$PWD/../model/code/src" \
    -o build src/pdf/coursework.tex
