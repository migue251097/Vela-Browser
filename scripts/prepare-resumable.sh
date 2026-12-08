#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$VELA_WORK"
if [[ -z "$WORK" ]]; then WORK="$HOME/vela-work"; fi
BASE=52bdd21723d5db0c9ab11716d38feac74828cf84
TAG=v2.0.10
BARE_COMMIT=a0765154d82db7a521e22774a4ad6c4143543582

[[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]] || { echo "::error::Requires Linux x86_64"; exit 1; }
for cmd in git python3 curl gh zstd gcc; do command -v "$cmd" >/dev/null || { echo "::error::Missing $cmd"; exit 1; }; done
mkdir -p "$WORK"
[[ ! -e "$WORK/chromium" && ! -e "$WORK/bare" ]] || { echo "::error::Expected a fresh runner workspace"; exit 1; }

echo "=== Fetch pinned Bare overlay ==="
git clone --branch "$TAG" --single-branch --depth 1 https://github.com/BareBrowser/bare-browser.git "$WORK/bare"
[[ "$(git -C "$WORK/bare" rev-parse HEAD)" == "$BARE_COMMIT" ]] || { echo "::error::Bare source tag changed"; exit 1; }

echo "=== Install depot_tools and fetch pinned Chromium ==="
git clone --depth 1 https://chromium.googlesource.com/chromium/tools/depot_tools.git "$WORK/depot_tools"
export PATH="$WORK/depot_tools:$PATH"
mkdir -p "$WORK/chromium"
cd "$WORK/chromium"
gclient config --name src --unmanaged https://chromium.googlesource.com/chromium/src.git
printf '\ntarget_os = ["android"]\n' >> .gclient
gclient sync --no-history --nohooks --revision "src@$BASE" -j 4
cd "$WORK/chromium/src"
[[ "$(git rev-parse HEAD)" == "$BASE" ]] || { echo "::error::Chromium revision mismatch"; exit 1; }

echo "=== Install Android build dependencies and run hooks ==="
./build/install-build-deps.sh --android --no-prompt
gclient runhooks

echo "=== Restore the previous incremental build tree, if present ==="
export WANT_CHROMIUM_TAG="$BASE"
export AEGIS_HEAD_SHA="$GITHUB_SHA"
bash "$ROOT/scripts/bank.sh" restore android "$PWD" Vela

echo "=== Apply pinned Bare patches and uBlock Origin ==="
git apply --index "$WORK/bare"/patches/*.patch
mkdir -p chrome/browser/resources/bare
cp "$WORK/bare/third_party/ublock_origin/uBlockOrigin-1.75.0.crx" chrome/browser/resources/bare/ublock_origin.crx
python3 "$ROOT/scripts/brand.py" "$PWD"
python3 "$ROOT/scripts/apply-microg.py" "$PWD"
git diff --check
git diff --cached --check

echo "=== Preserve Ninja's incremental state ==="
bash "$ROOT/scripts/restamp.sh" "$PWD"
mkdir -p out/Vela
cp "$ROOT/args.gn" out/Vela/args.gn
gn gen out/Vela
gn args out/Vela --list --short >/dev/null
echo "=== Ready to compile ==="
df -h /
free -h
