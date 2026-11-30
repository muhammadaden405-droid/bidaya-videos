#!/usr/bin/env bash
# Unattended finish for the Ep5 pilot: wait for the 9 repainted key poses, upscale them to 1080x1920 into
# public/ep5/keys, render Ep5Pilot to out/ep5_pilot.mp4, and write a contact sheet + report.
set -u
cd "$(dirname "$0")/.."
K=tools/ep5_keys/out
KEYS="g002 g014 g040 g047 g080 g092 g104 g121 g145"
PY=/home/user/tools/venv/bin/python
for i in $(seq 1 2400); do                       # up to ~2 h
  n=0; for k in $KEYS; do [ -f $K/$k.png ] && n=$((n+1)); done
  [ $n -eq 9 ] && break
  pgrep -f ep5_keys.sh >/dev/null || { echo "key script stopped with $n/9 keys"; break; }
  sleep 3
done
mkdir -p public/ep5/keys out
for k in $KEYS; do
  [ -f $K/$k.png ] && $PY -c "from PIL import Image, ImageFilter; im=Image.open('$K/$k.png').convert('RGB').resize((1080,1920), Image.LANCZOS); im.filter(ImageFilter.UnsharpMask(2,60,2)).save('public/ep5/keys/$k.png')" \
    || cp tools/ep5_keys/guide/$k.png public/ep5/keys/$k.png      # fall back to the guide frame if a key is missing
done
pkill -f "ComfyUI/main.py" ; sleep 2                       # free the CPU and RAM for the render
npx remotion render Ep5Pilot out/ep5_pilot.mp4 --browser-executable=/opt/pw-browsers/chromium-1243/chrome-linux64/chrome --concurrency=2 --log=error
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,nb_frames,r_frame_rate -of compact out/ep5_pilot.mp4 > out/ep5_report.txt 2>&1
ffmpeg -loglevel error -y -i out/ep5_pilot.mp4 -vf "select='eq(n\,5)+eq(n\,20)+eq(n\,40)+eq(n\,50)+eq(n\,75)+eq(n\,95)+eq(n\,104)+eq(n\,125)+eq(n\,145)',scale=240:-1,tile=9x1" -frames:v 1 out/ep5_sheet.png
ls -la out >> out/ep5_report.txt
echo FINISHED
