#!/bin/bash
cd "$(dirname "$0")" || exit 1
python3 muse_patch.py --restore
rc=$?
if [ $rc -eq 0 ]; then echo "[MUSE-UNBOUND] restored to original. Restart Muse AI."; else echo "[MUSE-UNBOUND] failed rc=$rc. See output above."; fi
exit $rc
