#!/usr/bin/env bash
# Repaint the 9 Ep5 key-pose guides (tools/ep5_keys/guide/gNNN.png, from tools/ep5_guides.mjs) with the local anime model.
# Same seed for every pose of a shot, so the character holds from pose to pose. Usage: tools/ep5_keys.sh [key ...]
set -e
cd "$(dirname "$0")/.."
PY=/home/user/tools/venv/bin/python
K=tools/ep5_keys
mkdir -p $K/in $K/out $K/prompt
STYLE="anime screencap, cinematic lighting, backlighting, golden hour, warm rim light, dust particles, thin lineart, cel shading, painted background, masterpiece, high score, great score, absurdres"
MAN="1boy, solo, adult man, tan skin, black open outer robe, dark charcoal robe, wide sleeves, grey thobe, embroidered thobe, plain round collar, brown woven sash, white kufi cap with dark turban cloth wound around it, turban, no hood, shaded face, shadow over eyes"
KAABA="beside the corner of a huge cube building made of bare grey stone blocks, plain dark oval stone set into the corner, desert, rocky hills, Makkah"
declare -A P SEED DN
P[g002]="extreme close-up, hand focus, a man's right hand loosely holding a heavy wooden club handle, fingers relaxed, black robe sleeve, grey embroidered cuff, depth of field, blurry background, sky"
P[g014]="extreme close-up, hand focus, a man's right hand gripping a heavy wooden club handle tightly, clenched fist, knuckles, tendons, black robe sleeve, grey embroidered cuff, depth of field, blurry background, sky"
P[g040]="extreme close-up, hand focus, a man's clenched fist lifting a heavy wooden club upward, black robe sleeve, grey embroidered cuff, depth of field, blurry background, sky"
P[g047]="$MAN, from below, low angle, worm's-eye view, dark silhouette against the bright sky, sun behind him, holding a heavy wooden club with both hands at chest height, $KAABA"
P[g080]="$MAN, from below, low angle, worm's-eye view, dark silhouette against the bright sky, sun behind him, both arms raised, holding a heavy wooden club high above his head, $KAABA"
P[g092]="$MAN, from side, both arms raised, heavy wooden club raised behind his head, about to strike, dynamic pose, $KAABA"
P[g104]="$MAN, from side, swinging a heavy wooden club downward with both hands, motion blur, speed lines, dynamic pose, action, $KAABA"
P[g121]="$MAN, upper body, close-up, looking up at the sky, head tilted back, sneer, smirk, closed mouth, from below, sky background, desert, rocky hills"
P[g145]="$MAN, upper body, close-up, looking up at the sky, head tilted back, sneer, open mouth, teeth, shouting, from below, sky background, desert, rocky hills"
for k in g002 g014 g040; do SEED[$k]=11; DN[$k]=0.58; done
for k in g047 g080; do SEED[$k]=21; DN[$k]=0.66; done
for k in g092 g104; do SEED[$k]=31; DN[$k]=0.66; done
for k in g121 g145; do SEED[$k]=7; DN[$k]=0.64; done
KEYS=("$@"); [ ${#KEYS[@]} -eq 0 ] && KEYS=(g080 g121 g145 g047 g002 g014 g040 g092 g104)
for k in "${KEYS[@]}"; do
  $PY -c "from PIL import Image; Image.open('$K/guide/$k.png').convert('RGB').resize((640,1136), Image.LANCZOS).save('$K/in/$k.png')"
  echo "${P[$k]}, $STYLE" > $K/prompt/$k.txt
  $PY tools/ep5_comfy.py $K/out/$k.png $K/prompt/$k.txt --seed ${SEED[$k]} --plain --steps 25 --init $K/in/$k.png --denoise ${DN[$k]}
done
