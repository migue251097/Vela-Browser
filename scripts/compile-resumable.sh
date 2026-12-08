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

# Run Ninja under a watchdog. A completed edge updates .ninja_log; if no
# edge completes for 45 minutes, capture diagnostics and stop cleanly so the
# workflow can bank the incremental tree instead of burning the full time cap.
NINJA_LOG="out/Vela/.ninja_log"
timeout --preserve-status -s INT -k 120 "$BUDGET"s autoninja -C out/Vela -j 4 chrome_public_apk &
BUILD_PID=$!
LAST_MARK="$(stat -c '%Y:%s' "$NINJA_LOG" 2>/dev/null || echo 0:0)"
IDLE_SECONDS=0
STALLED=0
while kill -0 "$BUILD_PID" 2>/dev/null; do
  sleep 300
  kill -0 "$BUILD_PID" 2>/dev/null || break
  MARK="$(stat -c '%Y:%s' "$NINJA_LOG" 2>/dev/null || echo 0:0)"
  if [[ "$MARK" != "$LAST_MARK" ]]; then
    LAST_MARK="$MARK"
    IDLE_SECONDS=0
  else
    IDLE_SECONDS=$((IDLE_SECONDS + 300))
  fi
  echo "Ninja watchdog: no completed edge for $((IDLE_SECONDS/60)) minutes"
  if (( IDLE_SECONDS >= 45*60 )); then
    echo "::warning::No Ninja edge completed for 45 minutes. Capturing runner diagnostics."
    date -u
    free -h
    df -h .
    cat /proc/pressure/cpu /proc/pressure/memory /proc/pressure/io 2>/dev/null || true
    ps -eo pid,ppid,stat,etime,%cpu,%mem,rss,args --sort=-%cpu | head -35 || true
    STALLED=1
    kill -INT "$BUILD_PID" 2>/dev/null || true
    break
  fi
done
wait "$BUILD_PID"
RC=$?
DURATION=$(( $(date +%s) - NOW ))
echo "autoninja exit=$RC; compile duration=$((DURATION/60)) minutes"
if [[ "$STALLED" -eq 1 ]]; then
  echo "BUILD_REASON=stalled" >> "$GITHUB_ENV"
elif [[ "$RC" -eq 0 ]]; then
  echo "BUILD_DONE=1" >> "$GITHUB_ENV"
elif (( DURATION >= BUDGET - 45 )); then
  echo "BUILD_REASON=cap" >> "$GITHUB_ENV"
else
  echo "BUILD_REASON=error" >> "$GITHUB_ENV"
fi
echo "NINJA_EDGES=$(wc -l < out/Vela/.ninja_log 2>/dev/null || echo 0)" >> "$GITHUB_ENV"
exit 0
