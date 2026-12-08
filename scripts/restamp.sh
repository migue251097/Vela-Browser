#!/usr/bin/env bash
set -euo pipefail
SRC="$1"
if [[ -z "$SRC" ]]; then echo "Chromium source directory required"; exit 2; fi
python3 - "$SRC" <<'PY'
import os, sys
src=sys.argv[1]
epoch=1577836800
ns=(epoch*1_000_000_000, epoch*1_000_000_000)
skip={os.path.join(src,"out")}
count=0
for root, dirs, files in os.walk(src):
    dirs[:]=[d for d in dirs if os.path.join(root,d) not in skip and d != ".git"]
    for name in files:
        if name == ".git":
            continue
        path=os.path.join(root,name)
        try:
            os.utime(path,ns=ns,follow_symlinks=False)
            count+=1
        except OSError:
            pass
print(f"[restamp] stamped {count} source files to the fixed 2020 epoch; out/ and .git were preserved")
PY
