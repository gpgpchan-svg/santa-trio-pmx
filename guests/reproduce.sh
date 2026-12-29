#!/usr/bin/env bash
# Run in a disposable checkout. The release ZIP remains the comparison target.
set -euo pipefail
cd "$(dirname "$0")"
node packet.cjs
PMX_REUSE_UV=1 python3 build.py
python3 neck.py
for id in mannequin gold-sweep silver-suit round-glasses black-jacket
do
  node bake.cjs "$id"
done
if [[ -n "${TALKING_BAR_CHECK_DIR:-}" ]]; then
  node render.cjs
else
  echo 'Using the saved engine results in preview/ for comparison. No new render.'
fi
python3 verify.py
python3 check_rig.py
