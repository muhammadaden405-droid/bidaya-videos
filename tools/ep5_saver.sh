#!/usr/bin/env bash
# Every 5 minutes: commit and push any new Ep5 key images and the finished MP4, so nothing is lost if the machine stops.
cd "$(dirname "$0")/.."
mkdir -p renders
for i in $(seq 1 40); do
  [ -f out/ep5_pilot.mp4 ] && grep -q FINISHED /dev/null 2>&1; [ -f out/ep5_report.txt ] && cp out/ep5_pilot.mp4 out/ep5_sheet.png out/ep5_report.txt renders/ 2>/dev/null
  git add tools/ep5_keys/out public/ep5/keys renders 2>/dev/null
  if ! git diff --cached --quiet; then
    git commit -q -m "Ep5 pilot: save generated key poses / render ($(ls tools/ep5_keys/out 2>/dev/null | wc -l)/9 keys)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01RFkR5q8ZpxX2n9ikrbPFXM" && git -c push.negotiate=true push -q 2>&1 | tail -1
  fi
  [ -f renders/ep5_report.txt ] && exit 0
  sleep 300
done
