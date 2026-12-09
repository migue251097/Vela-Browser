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
# Prefer this revision's bank. The previous build used identical pinned
# Chromium/Bare sources, so its checked partial outputs are a one-time seed.
# Keep its release separate, and invalidate every edited source below.
NEW_BANK=$(gh api "repos/$GITHUB_REPOSITORY/releases?per_page=100" --jq '.[] | select(.draft and .tag_name=="banking-android-'"$VELA_BUILD_KEY"'") | .id')
if [[ -n "$NEW_BANK" ]]; then
    bash "$ROOT/scripts/bank.sh" restore android "$PWD" Vela
else
    # The previous source-overlay revision may have banked a large incremental
    # Chromium tree under its own key. Reuse it before falling back to the seed.
    PREVIOUS_BUILD_KEY=dbbc015c78e376db
    PREVIOUS_BANK=$(gh api "repos/$GITHUB_REPOSITORY/releases?per_page=100" --jq '.[] | select(.draft and .tag_name=="banking-android-'"$PREVIOUS_BUILD_KEY"'") | .id')
    if [[ -n "$PREVIOUS_BANK" ]]; then
        echo "[bank] restoring previous Vela overlay tree $PREVIOUS_BUILD_KEY"
        VELA_BUILD_KEY="$PREVIOUS_BUILD_KEY" bash "$ROOT/scripts/bank.sh" restore android "$PWD" Vela
    else
        echo "::error::No completed incremental Vela bank '$PREVIOUS_BUILD_KEY' is available. Refusing to start a seed rebuild."
        exit 1
    fi
fi

echo "=== Apply pinned Bare patches and uBlock Origin ==="
git apply --index "$WORK/bare"/patches/*.patch
mkdir -p chrome/browser/resources/bare
cp "$WORK/bare/third_party/ublock_origin/uBlockOrigin-1.75.0.crx" chrome/browser/resources/bare/ublock_origin.crx
python3 "$ROOT/scripts/brand.py" "$PWD"
python3 "$ROOT/scripts/apply-microg.py" "$PWD"
python3 "$ROOT/scripts/restore-account-ui.py" "$PWD" "$WORK/vela-account-ui-files.txt"
git diff --check
git diff --cached --check

echo "=== Preserve Ninja's incremental state ==="
bash "$ROOT/scripts/restamp.sh" "$PWD"
# The old bank was stamped against the previous overlay. Never let those
# timestamps cause Ninja to trust changed Java/XML/C++ input files.
# The commit time stays stable on successive resume runs of this revision.
UI_EPOCH=$(git -C "$ROOT" show -s --format=%ct HEAD)
while IFS= read -r file; do
    [[ -n "$file" ]] && touch -d "@$UI_EPOCH" -- "$file"
done < "$WORK/vela-account-ui-files.txt"

# MicroG source edits also need a stable post-restamp mtime. Otherwise an
# incremental bank could keep the previous delegate/reconcile objects even
# though apply-microg.py has changed their source.
while IFS= read -r file; do
    [[ -n "$file" ]] && touch -d "@$UI_EPOCH" -- "$file"
done <<'MICROG_FILES'
chrome/android/java/AndroidManifest.xml
chrome/android/java/src/org/chromium/chrome/browser/services/gcm/ChromeGcmListenerService.java
components/signin/public/android/BUILD.gn
components/signin/public/android/java/src/org/chromium/components/signin/AccountManagerFacadeProvider.java
components/signin/public/android/java/src/org/chromium/components/signin/MicroGAccountManagerDelegate.java
chrome/browser/signin/services/android/java/src/org/chromium/chrome/browser/signin/services/SigninManagerImpl.java
components/signin/core/browser/account_reconcilor.cc
components/signin/internal/identity_manager/account_tracker_service.cc
components/trusted_vault/android/BUILD.gn
components/trusted_vault/android/java/src/org/chromium/components/trusted_vault/MicroGTrustedVaultBackend.java
components/trusted_vault/android/java/src/org/chromium/components/trusted_vault/MicroGTrustedVaultBackendFactory.java
MICROG_FILES

mkdir -p out/Vela
cp "$ROOT/args.gn" out/Vela/args.gn
gn gen out/Vela
gn args out/Vela --list --short >/dev/null
echo "=== Ready to compile ==="
df -h /
free -h
