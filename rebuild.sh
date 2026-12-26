#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
unset SANTA_R1 FAST NEW_UV GPT_REST TIP_ALPHA HEM_BODIES
if [[ -e rebuilt-models ]]; then echo 'Use a fresh working copy. rebuilt-models already exists.' >&2; exit 2; fi
bash source/santa-restored/run.sh
(cd source/santa-restored/output && sha256sum --quiet -c ../../OUTPUT.sha256)
python pipeline/build.py source/santa-restored/output --output rebuilt-models
python pipeline/verify.py rebuilt-models
(cd rebuilt-models && sha256sum --quiet -c ../models.sha256)
echo 'All 49 published assets match.'
