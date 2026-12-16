#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p build
tectonic -o build src/coursework.tex
