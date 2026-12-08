#!/usr/bin/env bash
set -u
WORK="$VELA_WORK"
if [[ -z "$WORK" ]]; then WORK="$HOME/vela-work"; fi
export PATH="$WORK/depot_tools:$PATH"
cd "$WORK/chromium/src"
NOW=$(date +%s)
START="$JOB_START"
if [[ -z "$START" ]]; then START="$NOW"; fi
ELAPSED=$((NOW - START))
BUDGET=$((350*60 - ELAPSED - 20*60))
if (( BUDGET > 300*60 )); then BUDGET=$((300*60)); fi
if (( BUDGET < 60*60 )); then BUDGET=$((60*60)); fi
echo "Vela compile budget: $((BUDGET/60)) minutes; job setup used $((ELAPSED/60)) minutes"
df -h .
free -h

timeout --preserve-status -s INT -k 120 "$BUDGET"s autoninja -C out/Vela -j 4 chrome_public_apk
RC=$?
DURATION=$(( $(date +%s) - NOW ))
echo "autoninja exit=$RC; compile duration=$((DURATION/60)) minutes"
if [[ "$RC" -eq 0 ]]; then
  echo "BUILD_DONE=1" >> "$GITHUB_ENV"
elif (( DURATION >= BUDGET - 45 )); then
  echo "BUILD_REASON=cap" >> "$GITHUB_ENV"
else
  echo "BUILD_REASON=error" >> "$GITHUB_ENV"
fi
echo "NINJA_EDGES=$(wc -l < out/Vela/.ninja_log 2>/dev/null || echo 0)" >> "$GITHUB_ENV"
exit 0
