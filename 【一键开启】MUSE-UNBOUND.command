#!/bin/bash
cd "$(dirname "$0")" || exit 1
python3 muse_patch.py --auto
rc=$?
if [ $rc -eq 0 ]; then echo "[MUSE-UNBOUND] patched. Restart Muse AI and open a NEW session."; else echo "[MUSE-UNBOUND] failed rc=$rc. See output above."; fi
exit $rc
