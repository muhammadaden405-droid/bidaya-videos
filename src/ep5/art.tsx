import React from "react";

// Episode 5 pilot: 2D anime-style characters drawn over the 3D background plates (public/ep5/bg*.mp4).
// Look (from the owner's reference frames): thin brown ink lines, soft painted shading with a hard shadow shape,
// a warm golden back light with a rim glow, a hard black band over the eyes right under the cap/wrap (no eyes are ever
// drawn), grey embroidered qamis with a stand collar, a dark open outer robe, a woven brown sash, embroidered cap with a
// wound cloth band. Only what the source gives: one man, a heavy club, the bare Kaaba corner (in the plates).

export const C = {
  ink: "#2a1a14",
  skinL: "#eab98f",
  skin: "#c98d63",
  skinS: "#93603f",
  skinD: "#5f3b2a",
  nail: "#e9bda2",
  rim: "#ffe2a6",
  robe: "#2d2a3d",
  robeS: "#17151f",
  robeL: "#4b4762",
  qamis: "#9da1a8",
  qamisS: "#686c76",
  qamisL: "#c9ccd2",
  sash: "#7a5a3b",
  sashS: "#4a3522",
  cap: "#8e9198",
  capS: "#5b5e65",
  wrap: "#3b3641",
  wrapS: "#1f1c24",
  hair: "#1b1516",
  wood: "#7a4e2c",
  woodS: "#45291a",
  woodL: "#a8774c",
  iron: "#55585e",
  ironS: "#2e3035",
  ironL: "#c7c3ba",
  band: "#09070a",
  mouth: "#3a1414",
  teeth: "#efe6d6",
};

export const ink = (w = 3) => ({ stroke: C.ink, strokeWidth: w, strokeLinejoin: "round" as const, strokeLinecap: "round" as const });

// darken (k<0) or lighten (k>0) a hex colour
export const tone = (hex: string, k: number) => {
  const n = parseInt(hex.slice(1), 16);
  const ch = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map((c) => Math.round(k < 0 ? c * (1 + k) : c + (255 - c) * k));
  return `#${ch.map((c) => c.toString(16).padStart(2, "0")).join("")}`;
};

type V = [number, number];
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const add = (a: V, b: V): V => [a[0] + b[0], a[1] + b[1]];
const pt = (p: V) => `${p[0].toFixed(1)} ${p[1].toFixed(1)}`;

// two-bone IK: elbow position for shoulder s, hand h, bone lengths a, b; bend = +1 / -1 picks the side
export const ik = (s: V, h: V, a: number, b: number, bend: number): V => {
  const dx = h[0] - s[0];
  const dy = h[1] - s[1];
  const d = Math.min(Math.hypot(dx, dy), a + b - 1);
  const base = Math.atan2(dy, dx);
  const al = Math.acos(Math.max(-1, Math.min(1, (a * a + d * d - b * b) / (2 * a * d))));
  return [s[0] + a * Math.cos(base + bend * al), s[1] + a * Math.sin(base + bend * al)];
};

// a tapered limb segment from p to q (widths w1 -> w2) with round ends
export const taper = (p: V, q: V, w1: number, w2: number) => {
  const ang = Math.atan2(q[1] - p[1], q[0] - p[0]);
  const nx = -Math.sin(ang);
  const ny = Math.cos(ang);
  const a1: V = [p[0] + nx * w1 / 2, p[1] + ny * w1 / 2];
  const a2: V = [q[0] + nx * w2 / 2, q[1] + ny * w2 / 2];
  const b2: V = [q[0] - nx * w2 / 2, q[1] - ny * w2 / 2];
  const b1: V = [p[0] - nx * w1 / 2, p[1] - ny * w1 / 2];
  return `M ${pt(a1)} L ${pt(a2)} A ${w2 / 2} ${w2 / 2} 0 0 0 ${pt(b2)} L ${pt(b1)} A ${w1 / 2} ${w1 / 2} 0 0 0 ${pt(a1)} Z`;
};

// Shared defs: embroidery on the qamis, a diamond lattice on the cap, a weave on the sash, glows.
export const Defs: React.FC<{ id: string }> = ({ id }) => (
  <defs>
    <pattern id={`${id}-emb`} width={34} height={34} patternUnits="userSpaceOnUse">
      <path d="M 4 17 C 4 8 14 6 17 12 C 20 18 12 22 10 17 M 21 4 C 30 4 32 14 26 17 M 17 30 C 17 24 24 22 27 27" fill="none" stroke={C.qamisL} strokeWidth={1.6} opacity={0.55} />
    </pattern>
    <pattern id={`${id}-cap`} width={26} height={22} patternUnits="userSpaceOnUse">
      <path d="M 13 1 L 25 11 L 13 21 L 1 11 Z M 13 7 L 18 11 L 13 15 L 8 11 Z" fill="none" stroke="#c9ccd2" strokeWidth={1.4} opacity={0.6} />
    </pattern>
    <pattern id={`${id}-weave`} width={22} height={22} patternUnits="userSpaceOnUse" patternTransform="rotate(28)">
      <path d="M 0 5 L 22 5 M 0 16 L 22 16" stroke={C.sashS} strokeWidth={3} opacity={0.8} />
      <path d="M 6 0 L 6 22" stroke={tone(C.sash, 0.25)} strokeWidth={1.5} opacity={0.6} />
    </pattern>
    <filter id={`${id}-glow`} x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation={7} />
    </filter>
    <filter id={`${id}-soft`} x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation={2.2} />
    </filter>
    <filter id={`${id}-blur`} x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation={14} />
    </filter>
    <linearGradient id={`${id}-skinV`} x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stopColor={C.skinL} />
      <stop offset="0.45" stopColor={C.skin} />
      <stop offset="1" stopColor={C.skinS} />
    </linearGradient>
    <linearGradient id={`${id}-skinD`} x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stopColor={C.skinL} />
      <stop offset="0.5" stopColor={C.skin} />
      <stop offset="1" stopColor={C.skinS} />
    </linearGradient>
    <linearGradient id={`${id}-wood`} x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stopColor={C.woodS} />
      <stop offset="0.3" stopColor={C.woodL} />
      <stop offset="0.55" stopColor={C.wood} />
      <stop offset="1" stopColor={C.woodS} />
    </linearGradient>
    <linearGradient id={`${id}-robe`} x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stopColor={C.robeL} />
      <stop offset="0.35" stopColor={C.robe} />
      <stop offset="1" stopColor={C.robeS} />
    </linearGradient>
    <linearGradient id={`${id}-qamis`} x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stopColor={C.qamisL} />
      <stop offset="0.4" stopColor={C.qamis} />
      <stop offset="1" stopColor={C.qamisS} />
    </linearGradient>
  </defs>
);

// ======================================================================================== the head (3/4 view, facing left)
// Head-local coordinates: origin at the centre of the head, about 420 px wide. o = mouth open 0..1, s = sneer 0..1,
// sway = wrap tail flutter. The eye band is part of this drawing, so it stays locked to the face in every frame.
const FACE = "M -175 -215 C -200 -150 -215 -60 -208 10 C -203 70 -190 120 -165 170 C -145 210 -120 240 -85 252 C -40 262 40 225 95 185 C 130 158 160 120 175 70 L 185 -40 C 200 -120 195 -190 170 -225 Z";
const NOSE = "M -168 -40 C -188 0 -212 34 -226 58 C -230 70 -220 81 -202 81 C -186 83 -172 80 -158 72 L -150 -40 Z";
const RIM_FACE = "M -178 -205 C -202 -150 -215 -60 -208 10 C -203 70 -190 120 -165 170 C -145 210 -120 240 -85 252";

export const Head: React.FC<{ id: string; o: number; s: number; sway: number; detail?: boolean; dim?: number }> = ({ id, o, s, sway, detail = true, dim = 0 }) => {
  const sk = (c: string) => (dim ? tone(c, -dim) : c);
  const L: V = [-196, 140 - 4 * s];
  const R: V = [-96, 133 - 14 * s];
  const top: V = [-148, 124 - 14 * s];
  const bot: V = [-145, 146 + 74 * o];
  const mouth = `M ${pt(L)} Q ${pt(top)} ${pt(R)} Q ${pt(bot)} ${pt(L)} Z`;
  const tY = top[1] - 4;
  return (
    <g>
      <clipPath id={`${id}-face`}>
        <path d={FACE} />
        <path d={NOSE} />
      </clipPath>
      <clipPath id={`${id}-mouth`}>
        <path d={mouth} />
      </clipPath>
      {/* hair at the back, under the cap */}
      <path d="M 120 -200 C 190 -180 215 -110 200 -40 L 168 -40 C 172 -110 160 -160 110 -190 Z" fill={C.hair} />
      {/* ear */}
      <path d="M 176 -100 C 228 -126 250 -46 230 10 C 216 46 192 56 174 38 Z" fill={sk(C.skin)} {...ink(3)} />
      <path d="M 192 -72 C 222 -82 230 -32 214 2 M 200 -40 C 210 -36 210 -20 202 -12" fill="none" stroke={C.skinD} strokeWidth={3} />
      {/* face */}
      <path d={FACE} fill={`url(#${id}-skinD)`} />
      <path d={NOSE} fill={sk(C.skin)} />
      <g clipPath={`url(#${id}-face)`}>
        {/* the far side of the face in shadow, and the shadow of the nose */}
        <path d="M 30 -240 C 70 -120 50 0 62 80 C 72 140 100 170 92 200 L 200 200 L 200 -240 Z" fill={sk(C.skinS)} opacity={0.9} />
        <path d="M -160 -10 C -166 25 -166 52 -156 74 C -140 66 -128 46 -134 18 Z" fill={C.skinS} opacity={0.75} />
        <path d="M -150 168 C -120 200 -60 205 -20 190 C -60 230 -110 240 -150 220 Z" fill={C.skinS} opacity={0.45} />
        {/* rim of warm back light down the front of the face */}
        <path d={RIM_FACE} fill="none" stroke={C.rim} strokeWidth={13} opacity={0.95} />
        {/* the hard black band over the eyes, from under the wrap to the middle of the nose */}
        <path d="M -260 -190 L 230 -190 L 228 -28 C 150 -20 40 -6 -60 10 C -140 22 -200 30 -262 38 Z" fill={C.band} filter={`url(#${id}-soft)`} />
      </g>
      <path d={FACE} fill="none" {...ink(3.4)} />
      <path d="M -168 -30 C -190 10 -214 40 -225 62 C -229 74 -218 82 -202 81" fill="none" {...ink(3)} />
      <path d="M -204 74 C -196 69 -186 69 -177 76" fill="none" stroke={C.skinD} strokeWidth={3} strokeLinecap="round" />
      {/* mouth: lips, teeth, open interior; the sneer lifts the back corner and deepens the crease */}
      <path d={`M -178 84 C -165 105 -122 118 ${R[0] + 2} ${R[1] - 2}`} fill="none" stroke={C.skinD} strokeWidth={3} opacity={0.25 + 0.75 * s} strokeLinecap="round" />
      <path d={mouth} fill={C.mouth} />
      <g clipPath={`url(#${id}-mouth)`}>
        <rect x={-210} y={tY - 10} width={130} height={16 + 12 * s + 8 * o} fill={C.teeth} />
        {[-178, -160, -142, -124, -108].map((x) => (
          <line key={x} x1={x} y1={tY} x2={x + 1} y2={tY + 14 + 8 * s} stroke="#b9ab98" strokeWidth={1.4} />
        ))}
        <rect x={-210} y={bot[1] - 30} width={130} height={40} fill={C.teeth} opacity={Math.max(0, (o - 0.45) * 1.6)} />
        <ellipse cx={-146} cy={bot[1] - 6} rx={34} ry={12 * o} fill="#5a2020" opacity={o} />
      </g>
      <path d={`M ${pt(L)} Q ${pt([top[0], top[1] - 2])} ${pt(R)}`} fill="none" {...ink(3.2)} />
      <path d={`M ${pt([L[0] + 14, L[1] + 4])} Q ${pt([bot[0], bot[1] + 10])} ${pt([R[0] - 6, R[1] + 5])}`} fill="none" stroke="#e7a98a" strokeWidth={5} opacity={0.75} strokeLinecap="round" />
      <path d={`M ${pt([L[0] + 8, L[1] + 2])} Q ${pt(bot)} ${pt([R[0] - 4, R[1] + 3])}`} fill="none" stroke={C.ink} strokeWidth={2} opacity={0.55} />
      {detail ? <path d="M -60 200 C -50 214 -30 220 -10 214" fill="none" stroke={C.skinS} strokeWidth={3} opacity={0.6} /> : null}
      {/* cap with the wound cloth band; the band overhangs the brow and throws the shadow over the eyes */}
      <path d="M -208 -165 C -214 -250 -196 -318 -160 -340 C -70 -378 100 -380 186 -344 C 228 -316 234 -248 220 -160 Z" fill={C.cap} />
      <path d="M -208 -165 C -214 -250 -196 -318 -160 -340 C -70 -378 100 -380 186 -344 C 228 -316 234 -248 220 -160 Z" fill={`url(#${id}-cap)`} />
      <path d="M 80 -376 C 180 -360 234 -300 220 -160 L 120 -165 C 136 -250 124 -330 80 -376 Z" fill={C.capS} opacity={0.75} />
      <path d="M -208 -165 C -214 -250 -196 -318 -160 -340 C -70 -378 100 -380 186 -344 C 228 -316 234 -248 220 -160 Z" fill="none" {...ink(3.2)} />
      <path d="M -212 -175 C -216 -260 -196 -318 -160 -340 C -110 -362 -40 -374 20 -378" fill="none" stroke={C.rim} strokeWidth={6} opacity={0.9} />
      <path d={`M 205 -150 C 265 -120 ${300 + sway} 0 ${284 + sway} 165 L ${238 + sway} 176 C ${250 + sway} 30 222 -80 180 -120 Z`} fill={C.wrapS} {...ink(3)} />
      <path d="M -224 -178 C -120 -205 60 -210 228 -172 L 232 -108 C 70 -150 -110 -140 -232 -98 Z" fill={C.wrap} />
      <path d="M -150 -192 L -120 -128 M -60 -200 L -36 -136 M 30 -202 L 52 -140 M 120 -194 L 140 -136 M 190 -182 L 205 -124" stroke={C.wrapS} strokeWidth={6} opacity={0.8} strokeLinecap="round" />
      <path d="M 60 -205 C 140 -200 200 -190 228 -172 L 232 -108 C 180 -125 120 -138 60 -146 Z" fill={C.wrapS} opacity={0.7} />
      <path d="M -224 -178 C -120 -205 60 -210 228 -172 L 232 -108 C 70 -150 -110 -140 -232 -98 Z" fill="none" {...ink(3.2)} />
      <path d="M -226 -176 C -150 -196 -60 -206 20 -208" fill="none" stroke={C.rim} strokeWidth={5} opacity={0.85} />
    </g>
  );
};

// ======================================================================================== shot 1: the hand tightens on the club
// Hand-local coordinates: the shaft runs along y through x = 0. k = grip 0 (loose) .. 1 (tight).
const FINGERS = [
  { yt: 66, yb: 128, short: 20 },
  { yt: -12, yb: 70, short: 4 },
  { yt: -92, yb: -8, short: 0 },
  { yt: -165, yb: -88, short: 6 },
];

const finger = (yt: number, yb: number, tipX: number) =>
  `M 98 ${yt} C 30 ${yt - 10} ${tipX + 30} ${yt - 8} ${tipX} ${yt + 12} C ${tipX - 15} ${yt + (yb - yt) * 0.45} ${tipX - 8} ${yb - 8} ${tipX + 18} ${yb} C ${tipX + 60} ${yb + 6} 40 ${yb + 4} 98 ${yb} Z`;

export const Fist: React.FC<{ id: string; k: number }> = ({ id, k }) => {
  const squeeze = 1 - 0.05 * k;
  return (
    <g>
      {/* the shaft: dark wood, a cord-wrapped grip under the hand */}
      <rect x={-56} y={-1700} width={112} height={2900} fill={`url(#${id}-wood)`} />
      {[-30, -8, 18, 36].map((x, i) => (
        <path key={i} d={`M ${x} -1700 C ${x + 6} -900 ${x - 8} -300 ${x + 4} 1200`} fill="none" stroke={C.woodS} strokeWidth={2} opacity={0.45} />
      ))}
      <path d="M -56 -1700 L -56 1200" stroke={C.rim} strokeWidth={5} opacity={0.75} />
      {Array.from({ length: 16 }).map((_, i) => (
        <path key={i} d={`M -56 ${-300 + i * 34} L 56 ${-322 + i * 34}`} stroke={C.sashS} strokeWidth={5} opacity={0.85} />
      ))}
      <path d="M -56 -1700 L -56 1200 M 56 -1700 L 56 1200" {...ink(3)} />
      {/* back of the hand, with tendons that rise as he squeezes */}
      <path d="M 60 -185 C 140 -228 262 -208 344 -152 L 374 112 C 282 164 160 172 70 142 C 96 60 102 -100 60 -185 Z" fill={`url(#${id}-skinD)`} {...ink(3.2)} />
      {[-128, -50, 28, 96].map((y, i) => (
        <path key={i} d={`M 330 ${-120 + i * 70} C 250 ${-110 + i * 62} 170 ${y + 4} 104 ${y}`} fill="none" stroke={C.skinS} strokeWidth={5} opacity={0.15 + 0.5 * k} strokeLinecap="round" />
      ))}
      <path d="M 70 -180 C 150 -222 262 -204 340 -150" fill="none" stroke={C.rim} strokeWidth={6} opacity={0.9} />
      {/* fingers, little finger first so the index finger lies on top */}
      <g transform={`translate(0 ${(1 - squeeze) * -20}) scale(1 ${squeeze})`}>
        {FINGERS.map((f, i) => {
          const tip = -92 + f.short + (1 - k) * -24;
          return (
            <g key={i}>
              <path d={finger(f.yt, f.yb, tip)} fill={`url(#${id}-skinV)`} {...ink(3.2)} />
              <path d={`M -6 ${f.yt + 8} C -14 ${(f.yt + f.yb) / 2} -14 ${(f.yt + f.yb) / 2} -8 ${f.yb - 6}`} fill="none" stroke={C.skinD} strokeWidth={2.4} opacity={0.55} />
              <path d={`M ${tip + 44} ${f.yt + 6} C ${tip + 38} ${(f.yt + f.yb) / 2} ${tip + 40} ${f.yb - 12} ${tip + 46} ${f.yb - 4}`} fill="none" stroke={C.skinD} strokeWidth={2} opacity={0.45} />
              <path d={`M ${tip + 4} ${f.yb - 14} C ${tip - 4} ${f.yb - 28} ${tip + 6} ${f.yb - 38} ${tip + 22} ${f.yb - 32} L ${tip + 30} ${f.yb - 10} Z`} fill={C.nail} {...ink(2)} />
              <ellipse cx={84} cy={f.yt + (f.yb - f.yt) * 0.38} rx={22} ry={13} fill={C.skinL} opacity={0.35 + 0.45 * k} />
              <path d={`M 96 ${f.yt + 2} C 40 ${f.yt - 8} ${tip + 30} ${f.yt - 6} ${tip + 4} ${f.yt + 12}`} fill="none" stroke={C.rim} strokeWidth={i === 3 ? 5 : 2.5} opacity={i === 3 ? 0.9 : 0.5} />
            </g>
          );
        })}
      </g>
      {/* thumb wrapped over the index finger */}
      <g transform={`translate(${8 * k} ${6 * k})`}>
        <path d="M 252 -190 C 170 -258 50 -248 -36 -206 C -74 -190 -80 -160 -52 -146 C 0 -158 92 -168 176 -140 Z" fill={`url(#${id}-skinV)`} {...ink(3.2)} />
        <path d="M -50 -194 C -64 -188 -68 -168 -56 -156 L -26 -162 C -22 -180 -30 -194 -50 -194 Z" fill={C.nail} {...ink(2)} />
        <path d="M 60 -232 C 54 -210 56 -186 66 -168" fill="none" stroke={C.skinD} strokeWidth={2.4} opacity={0.5} />
        <path d="M 248 -192 C 168 -256 50 -246 -30 -208" fill="none" stroke={C.rim} strokeWidth={6} opacity={0.95} />
      </g>
      {/* sleeve: grey embroidered qamis cuff, bound with cord, under the dark outer robe */}
      <path d="M 330 -214 C 362 -100 372 30 356 162 L 476 196 C 494 50 484 -124 452 -244 Z" fill={C.qamis} />
      <path d="M 330 -214 C 362 -100 372 30 356 162 L 476 196 C 494 50 484 -124 452 -244 Z" fill={`url(#${id}-emb)`} />
      <path d="M 372 -226 C 402 -100 410 40 396 176 M 404 -234 C 434 -100 442 40 428 184" stroke={C.sashS} strokeWidth={7} fill="none" />
      <path d="M 330 -214 C 362 -100 372 30 356 162 L 476 196 C 494 50 484 -124 452 -244 Z" fill="none" {...ink(3)} />
      <path d="M 440 -320 C 486 -130 494 60 462 250 L 1000 460 L 1000 -600 Z" fill={`url(#${id}-robe)`} {...ink(3.4)} />
      <path d="M 540 -330 C 580 -100 580 120 560 300 M 660 -360 C 700 -100 700 150 680 360" stroke={C.robeS} strokeWidth={6} fill="none" opacity={0.8} />
      <path d="M 444 -310 C 488 -130 494 60 464 246" fill="none" stroke={C.rim} strokeWidth={7} opacity={0.85} />
    </g>
  );
};

// ======================================================================================== shot 2: low angle, club raised over the Stone
// Figure-local coordinates: feet at y = 0 (just below the frame), up is -y. t = how far the club has been raised (0..1).
export const RaiderLow: React.FC<{ id: string; t: number; sway: number }> = ({ id, t, sway }) => {
  const dim = 0.28; // back-lit: the front of the figure falls into shade
  const d = (c: string) => tone(c, -dim);
  const hand: V = [lerp(40, 70, t), lerp(-800, -1420, t)];
  const ang = (lerp(38, 16, t) * Math.PI) / 180; // club angle from vertical, leaning toward the Stone
  const dir: V = [Math.sin(ang), -Math.cos(ang)];
  const handL = add(hand, [dir[0] * -60, dir[1] * -60]);
  const shL: V = [-232, -892];
  const shR: V = [232, -892];
  const elL = ik(shL, handL, 300, 290, -1);
  const elR = ik(shR, hand, 300, 290, 1);
  const shaftA = add(hand, [dir[0] * -120, dir[1] * -120]);
  const shaftB = add(hand, [dir[0] * 320, dir[1] * 320]);
  const headB = add(hand, [dir[0] * 450, dir[1] * 450]);
  const band = (u: number) => add(hand, [dir[0] * u, dir[1] * u]);
  const sleeve = (s: V, e: V, side: number) => {
    const mid: V = [(s[0] + e[0]) / 2 + side * 70, (s[1] + e[1]) / 2 + 60];
    return `M ${pt([s[0] - side * 40, s[1] + 30])} L ${pt([e[0] - side * 30, e[1]])} Q ${pt(mid)} ${pt([s[0] + side * 60, s[1] + 90])} Z`;
  };
  return (
    <g>
      {/* qamis front, robe panels, sash */}
      <path d="M -175 60 L 175 60 L 96 -884 L -96 -884 Z" fill={d(C.qamis)} />
      <path d="M -175 60 L 175 60 L 96 -884 L -96 -884 Z" fill={`url(#${id}-emb)`} opacity={0.6} />
      <path d="M -40 -880 L -46 -700 M 40 -880 L 46 -700" stroke={d(C.qamisS)} strokeWidth={4} />
      <path d="M -175 60 L 175 60 L 96 -884 L -96 -884 Z" fill="none" {...ink(3)} />
      <path d="M -96 -904 C -170 -926 -232 -934 -268 -902 C -302 -600 -332 -300 -366 60 L -168 60 C -122 -300 -102 -600 -72 -884 Z" fill={d(C.robe)} {...ink(3.4)} />
      <path d="M 96 -904 C 170 -926 232 -934 268 -902 C 302 -600 332 -300 366 60 L 168 60 C 122 -300 102 -600 72 -884 Z" fill={d(C.robeS)} {...ink(3.4)} />
      <path d="M -220 -700 C -240 -400 -250 -200 -270 60 M 200 -700 C 222 -400 236 -200 256 60 M -150 -500 C -160 -300 -170 -100 -190 60" stroke={C.robeS} strokeWidth={6} fill="none" opacity={0.8} />
      <path d="M -268 -902 C -302 -600 -332 -300 -366 60" fill="none" stroke={C.rim} strokeWidth={14} opacity={0.5} filter={`url(#${id}-glow)`} />
      <path d="M -268 -902 C -302 -600 -332 -300 -366 60" fill="none" stroke={C.rim} strokeWidth={5} />
      <path d="M -126 -646 C -40 -668 40 -668 126 -646 L 132 -560 C 40 -582 -40 -582 -132 -560 Z" fill={d(C.sash)} />
      <path d="M -126 -646 C -40 -668 40 -668 126 -646 L 132 -560 C 40 -582 -40 -582 -132 -560 Z" fill={`url(#${id}-weave)`} />
      <path d="M -126 -646 C -40 -668 40 -668 126 -646 L 132 -560 C 40 -582 -40 -582 -132 -560 Z" fill="none" {...ink(3)} />
      {/* collar, neck, head */}
      <path d="M -60 -886 C -20 -902 20 -902 60 -886 L 54 -944 C 20 -958 -20 -958 -54 -944 Z" fill={d(C.qamis)} {...ink(3)} />
      <path d="M -40 -940 L -36 -1010 L 40 -1010 L 36 -940 Z" fill={d(C.skinS)} {...ink(3)} />
      <g transform="translate(0 -1100) scale(0.5) scale(-1 1) rotate(-10)">
        <Head id={`${id}-h`} o={0} s={0.6} sway={sway} dim={0.25} detail={false} />
      </g>
      {/* arms raising the club: wide robe sleeves slide back to the elbows, bound qamis sleeves on the forearms */}
      {([[shL, elL, handL, -1], [shR, elR, hand, 1]] as [V, V, V, number][]).map(([s, e, h, side], i) => (
        <g key={i}>
          <path d={sleeve(s, e, side)} fill={d(i ? C.robeS : C.robe)} {...ink(3)} />
          <path d={taper(s, e, 120, 96)} fill={d(i ? C.robeS : C.robe)} {...ink(3.2)} />
          <path d={taper(e, h, 64, 48)} fill={d(C.qamis)} {...ink(3)} />
          <path d={taper([lerp(e[0], h[0], 0.62), lerp(e[1], h[1], 0.62)], [lerp(e[0], h[0], 0.74), lerp(e[1], h[1], 0.74)], 60, 56)} fill={C.sashS} />
          {side < 0 ? <path d={`M ${pt([s[0] - 50, s[1] + 20])} L ${pt([e[0] - 40, e[1]])}`} stroke={C.rim} strokeWidth={5} /> : null}
        </g>
      ))}
      <path d={`M ${pt(shaftA)} L ${pt(shaftB)}`} stroke={C.ink} strokeWidth={34} strokeLinecap="round" />
      <path d={`M ${pt(shaftA)} L ${pt(shaftB)}`} stroke={d(C.wood)} strokeWidth={28} strokeLinecap="round" />
      <path d={`M ${pt(shaftB)} L ${pt(headB)}`} stroke={C.ink} strokeWidth={78} strokeLinecap="round" />
      <path d={`M ${pt(shaftB)} L ${pt(headB)}`} stroke={d(C.wood)} strokeWidth={72} strokeLinecap="round" />
      {[340, 420].map((u) => (
        <path key={u} d={`M ${pt(band(u))} L ${pt(band(u + 22))}`} stroke={C.iron} strokeWidth={80} />
      ))}
      <path d={`M ${pt(add(shaftB, [-36, 0]))} L ${pt(add(headB, [-36, 0]))}`} stroke={C.rim} strokeWidth={5} opacity={0.9} />
      {[hand, handL].map((h, i) => (
        <ellipse key={i} cx={h[0]} cy={h[1]} rx={42} ry={36} fill={d(C.skin)} {...ink(3)} />
      ))}
    </g>
  );
};

// ======================================================================================== shot 3: the swing (arm + club assembly)
// Assembly-local coordinates: the shoulder at the origin, pointing along +x.
export const SwingArm: React.FC<{ ghost?: boolean }> = ({ ghost }) => (
  <g>
    <path d={taper([0, 0], [120, 6], 96, 82)} fill={C.robeS} {...(ghost ? {} : ink(3))} />
    <path d={taper([110, 6], [200, 4], 62, 50)} fill={C.qamis} {...(ghost ? {} : ink(3))} />
    <rect x={168} y={-24} width={18} height={52} fill={C.sashS} />
    <rect x={190} y={-17} width={340} height={34} fill={C.wood} {...(ghost ? {} : ink(3))} />
    <rect x={520} y={-37} width={120} height={74} rx={18} fill={C.wood} {...(ghost ? {} : ink(3))} />
    <rect x={540} y={-40} width={18} height={80} fill={C.iron} />
    <rect x={604} y={-40} width={18} height={80} fill={C.iron} />
    <ellipse cx={214} cy={2} rx={36} ry={32} fill={C.skin} {...(ghost ? {} : ink(3))} />
    <ellipse cx={170} cy={4} rx={30} ry={28} fill={C.skinS} {...(ghost ? {} : ink(3))} />
    {ghost ? null : <path d="M 190 -17 L 640 -37" stroke={C.rim} strokeWidth={4} opacity={0.8} />}
  </g>
);

export const SwingBody: React.FC<{ id: string; lean: number; sway: number }> = ({ id, lean, sway }) => (
  <g transform={`rotate(${lean} -40 420)`}>
    <path d="M -260 820 C -230 500 -160 120 -60 -20 C 0 -60 70 -50 110 20 C 150 200 170 500 190 820 Z" fill={C.robe} {...ink(3.4)} />
    <path d="M -40 0 C 10 40 50 40 90 10 L 110 120 C 60 140 0 130 -40 100 Z" fill={C.qamis} {...ink(3)} />
    <path d="M -30 220 C 40 230 120 225 160 210 L 168 290 C 110 305 40 308 -40 300 Z" fill={C.sash} />
    <path d="M -30 220 C 40 230 120 225 160 210 L 168 290 C 110 305 40 308 -40 300 Z" fill={`url(#${id}-weave)`} />
    <path d="M -260 820 C -230 500 -160 120 -60 -20" fill="none" stroke={C.rim} strokeWidth={6} />
    <g transform="translate(40 -170) scale(0.55) scale(-1 1) rotate(-18)">
      <Head id={`${id}-h`} o={0.25} s={1} sway={sway} detail={false} />
    </g>
  </g>
);
