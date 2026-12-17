#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p build
tectonic -Z "search-path=$PWD/../../working/impl/src" -o build src/coursework.tex
