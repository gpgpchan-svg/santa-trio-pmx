#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
unset SANTA_R1 FAST NEW_UV GPT_REST TIP_ALPHA HEM_BODIES
for path in rebuilt-base rebuilt-models rebuilt-qa; do
  if [[ -e "$path" || -L "$path" ]]; then
    echo "Use a fresh working copy. $path already exists." >&2
    exit 2
  fi
done
python pipeline/measure_inputs.py
bash source/santa-restored/run.sh
(cd source/santa-restored/output && sha256sum --quiet -c ../../OUTPUT.sha256)
python pipeline/build.py source/santa-restored/output --output rebuilt-base
(cd rebuilt-base && sha256sum --quiet -c ../source/BASELINE.sha256)
python pipeline/refit.py rebuilt-base --output rebuilt-models --reports rebuilt-qa
(cd rebuilt-models && sha256sum --quiet -c ../source/R4.sha256)
echo 'All 52 published R4 assets match.'
