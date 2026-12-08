#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${VELA_WORK:-$HOME/vela-build}"
BASE=52bdd21723d5db0c9ab11716d38feac74828cf84
TAG=v2.0.10
BARE_COMMIT=a0765154d82db7a521e22774a4ad6c4143543582
mkdir -p "$WORK"
[[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]] || { echo 'Requires Linux x86_64'; exit 1; }
free_kb=$(df -Pk "$WORK" | awk 'END {print $4}')
(( free_kb >= 100*1024*1024 )) || { echo 'Not enough free disk for this build recipe'; exit 1; }
for cmd in git python3 curl; do command -v "$cmd" >/dev/null || exit 1; done
[[ ! -e "$WORK/chromium" && ! -e "$WORK/bare" ]] || { echo 'Use a fresh VELA_WORK directory'; exit 1; }
git clone --branch "$TAG" --single-branch --depth 1 https://github.com/BareBrowser/bare-browser.git "$WORK/bare"
[[ "$(git -C "$WORK/bare" rev-parse HEAD)" == "$BARE_COMMIT" ]]
if [[ ! -d "$WORK/depot_tools/.git" ]]; then git clone --depth 1 https://chromium.googlesource.com/chromium/tools/depot_tools.git "$WORK/depot_tools"; fi
export PATH="$WORK/depot_tools:$PATH"
mkdir -p "$WORK/chromium"
cd "$WORK/chromium"
gclient config --name src --unmanaged https://chromium.googlesource.com/chromium/src.git
printf '\ntarget_os = ["android"]\n' >> .gclient
gclient sync --no-history --nohooks --revision "src@$BASE" -j 4
cd src
[[ "$(git rev-parse HEAD)" == "$BASE" ]]
./build/install-build-deps.sh --android --no-prompt
gclient runhooks
git apply --index "$WORK"/bare/patches/*.patch
mkdir -p chrome/browser/resources/bare
cp "$WORK/bare/third_party/ublock_origin/uBlockOrigin-1.75.0.crx" chrome/browser/resources/bare/ublock_origin.crx
python3 "$ROOT/scripts/brand.py" "$PWD"
git diff --check
git diff --cached --check
mkdir -p out/Vela
cp "$ROOT/args.gn" out/Vela/args.gn
gn gen out/Vela
df -h .
free -h
autoninja -C out/Vela -j 4 chrome_public_apk
mkdir -p "$ROOT/output"
cp out/Vela/apks/ChromePublic.apk "$ROOT/output/Vela-0.1.0-dev-NOT-RELEASE.apk"
(cd "$ROOT/output" && sha256sum Vela-0.1.0-dev-NOT-RELEASE.apk > BUILD.sha256)
printf '%s\n' 'Development build only. Release signing and security tests required.'
