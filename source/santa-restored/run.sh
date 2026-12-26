#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
if [[ ! -e raster.so || raster.c -nt raster.so ]]; then gcc -shared -O3 -fPIC -o raster.so raster.c -lm;fi
if [ "$#" -eq 0 ];then set -- GPT Gem Clo;fi
node atlas.cjs "$@"
node skin.cjs "$@"
pids=()
for name in "$@";do python build.py "$name" & pids+=("$!"); done
for id in "${pids[@]}";do wait "$id";done
