import React from "react";
import { AbsoluteFill, Easing, Html5Audio, OffthreadVideo, Sequence, interpolate, random, staticFile, useCurrentFrame } from "remotion";
import { amiri, sans } from "../fonts";
import { Grain } from "../ep1/kit";
import { MovingMark, Watermark } from "../ep4/Episode";
import { C, Defs, Fist, Head, RaiderLow, SwingArm, SwingBody, lerp } from "./art";
import { ANIME_SHOTS } from "./Anime";
import P from "./pilot.json";

// Episode 5 pilot (al-Bidāya, Shīrī ed., 11/182): "A man raised a heavy club… over the Black Stone. He struck it, and said:"
// 9:16, 5 s. 3D background plates from Blender (blender/ep5/ep5_pilot.py) with the 2D characters from ./art drawn over
// them. Silent for now: captions run on fixed timings (pilot.json) until the narration is recorded.
export const EP5_PILOT_LENGTH = P.total;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const W = 1080;
const H = 1920;

const Svg: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <svg viewBox={`0 0 ${W} ${H}`} width={W} height={H} style={{ position: "absolute", inset: 0 }}>
    {children}
  </svg>
);

const Plate: React.FC<{ n: number }> = ({ n }) => (
  <AbsoluteFill>
    <OffthreadVideo src={staticFile(`ep5/bg${n}.mp4`)} muted style={{ width: W, height: H }} />
  </AbsoluteFill>
);

// ---------------------------------------------------------------- shot 1: extreme close-up, the hand tightens and lifts
const Shot1: React.FC = () => {
  const f = useCurrentFrame();
  const k = interpolate(f, [0, 12], [0, 1], { ...clamp, easing: Easing.out(Easing.back(1.6)) });
  const lift = interpolate(f, [15, 44], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) });
  const tremble = f > 7 && f < 22 ? Math.sin(f * 2.4) * 3 : 0;
  return (
    <AbsoluteFill>
      <Plate n={1} />
      <Svg>
        <Defs id="s1" />
        <g transform={`translate(${560 + tremble} ${1010 - 560 * lift}) rotate(${-12 - 9 * lift}) scale(${1.32 + 0.08 * lift})`}>
          <Fist id="s1" k={k} />
        </g>
      </Svg>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- shot 2: low angle at the corner, the club raised over the Stone
const Shot2: React.FC = () => {
  const f = useCurrentFrame();
  const t = interpolate(f, [0, 34], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) });
  const sway = Math.sin(f / 4) * 14;
  const drift = interpolate(f, [0, 45], [0, -26]);
  return (
    <AbsoluteFill>
      <Plate n={2} />
      <Svg>
        <Defs id="s2" />
        <radialGradient id="s2-sun" cx="0.5" cy="0.5" r="0.5">
          <stop offset="0" stopColor="#fff3cf" stopOpacity={0.85} />
          <stop offset="1" stopColor="#ffd98f" stopOpacity={0} />
        </radialGradient>
        <circle cx={250} cy={820} r={420} fill="url(#s2-sun)" />
        <g transform={`translate(360 ${1990 + drift}) scale(0.8)`}>
          <RaiderLow id="s2" t={t} sway={sway} />
        </g>
      </Svg>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- shot 3: the swing, smeared; hard cut to black before contact
const STONE = [712, 1180];
const SHOULDER = [118, 1112];
const swingAngle = (f: number) => {
  const end = (Math.atan2(STONE[1] - SHOULDER[1], STONE[0] - SHOULDER[0]) * 180) / Math.PI - 1;
  if (f < 5) return lerp(-112, -126, Easing.out(Easing.quad)(Math.max(0, f) / 5));
  return lerp(-126, end, Easing.in(Easing.quad)(Math.min(1, (f - 5) / 12)));
};

const Shot3: React.FC<{ impact?: number }> = ({ impact = 18 }) => {
  const f = useCurrentFrame();
  if (f >= impact) return <AbsoluteFill style={{ backgroundColor: "#000" }} />;
  const a = swingAngle(f);
  const speed = Math.abs(a - swingAngle(f - 1));
  const lean = interpolate(f, [0, 5, 17], [-8, -12, 16], clamp);
  const shake = f > 8 ? Math.sin(f * 3.1) * (f - 8) * 1.6 : 0;
  const samples = 10;
  const lines = interpolate(f, [7, 15], [0, 1], clamp);
  return (
    <AbsoluteFill style={{ transform: `translate(${shake}px, ${shake * 0.6}px)` }}>
      <Plate n={3} />
      <Svg>
        <Defs id="s3" />
        {/* radial speed lines toward the Stone */}
        <g opacity={lines}>
          {Array.from({ length: 34 }).map((_, i) => {
            const ang = random(`ang${i}`) * Math.PI * 2;
            const r0 = 260 + random(`r0${i}`) * 260;
            const r1 = r0 + 300 + random(`r1${i}`) * 700;
            const w = 3 + random(`w${i}`) * 9;
            const x0 = STONE[0] + Math.cos(ang) * r0;
            const y0 = STONE[1] + Math.sin(ang) * r0;
            const x1 = STONE[0] + Math.cos(ang) * r1;
            const y1 = STONE[1] + Math.sin(ang) * r1;
            return <path key={i} d={`M ${x0} ${y0} L ${x1 + w} ${y1} L ${x1 - w} ${y1 + w} Z`} fill="#ffffff" opacity={0.75} />;
          })}
        </g>
        <g transform={`translate(${SHOULDER[0] - 40} ${SHOULDER[1] + 150})`}>
          <SwingBody id="s3" lean={lean} sway={Math.sin(f / 3) * 18} />
        </g>
        {/* smear: the club drawn across the shutter interval, then a light streak on the arc */}
        {speed > 2
          ? Array.from({ length: samples }).map((_, i) => (
              <g key={i} transform={`translate(${SHOULDER[0]} ${SHOULDER[1]}) rotate(${swingAngle(f - 0.9 * (1 - i / samples))})`} opacity={0.1}>
                <SwingArm ghost />
              </g>
            ))
          : null}
        {speed > 2 ? (
          <path
            d={(() => {
              const a0 = (swingAngle(f - 1) * Math.PI) / 180;
              const a1 = (a * Math.PI) / 180;
              const arc = (r: number, x: number) => `${SHOULDER[0] + Math.cos(x) * r} ${SHOULDER[1] + Math.sin(x) * r}`;
              return `M ${arc(500, a0)} A 500 500 0 0 1 ${arc(500, a1)} L ${arc(650, a1)} A 650 650 0 0 0 ${arc(650, a0)} Z`;
            })()}
            fill="#fff6dc"
            opacity={0.45}
          />
        ) : null}
        <g transform={`translate(${SHOULDER[0]} ${SHOULDER[1]}) rotate(${a})`} opacity={speed > 6 ? 0.7 : 1}>
          <SwingArm />
        </g>
      </Svg>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- shot 4: medium close-up, sneering up at the sky, mouth opening
const Shot4: React.FC = () => {
  const f = useCurrentFrame();
  const tilt = interpolate(f, [0, 29], [5, 15], { ...clamp, easing: Easing.inOut(Easing.sin) });
  const o = interpolate(f, [9, 24], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
  const s = interpolate(f, [0, 12], [0.35, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
  const sway = Math.sin(f / 3.5) * 16;
  const push = interpolate(f, [0, 29], [1.0, 1.05]);
  return (
    <AbsoluteFill>
      <Plate n={4} />
      <Svg>
        <Defs id="s4" />
        <radialGradient id="s4-sun" cx="0.5" cy="0.5" r="0.5">
          <stop offset="0" stopColor="#fff1c8" stopOpacity={0.8} />
          <stop offset="1" stopColor="#ffd690" stopOpacity={0} />
        </radialGradient>
        <circle cx={260} cy={640} r={520} fill="url(#s4-sun)" />
        <g transform={`translate(540 960) scale(${push}) translate(-540 -960)`}>
          {/* shoulders: dark open outer robe over the grey embroidered qamis with its stand collar */}
          <g transform="translate(600 945)">
            <path d="M -150 360 L 200 360 L 250 1100 L -170 1100 Z" fill={C.qamis} />
            <path d="M -150 360 L 200 360 L 250 1100 L -170 1100 Z" fill="url(#s4-emb)" />
            <path d="M -140 365 C -290 375 -470 430 -570 560 L -600 1100 L -60 1100 C -50 900 -70 600 -110 420 Z" fill="url(#s4-robe)" stroke={C.ink} strokeWidth={3.4} strokeLinejoin="round" />
            <path d="M 190 360 C 330 370 520 430 620 570 L 640 1100 L 180 1100 C 186 900 206 620 236 420 Z" fill={C.robeS} stroke={C.ink} strokeWidth={3.4} strokeLinejoin="round" />
            <path d="M -142 368 C -292 378 -470 432 -566 556" fill="none" stroke={C.rim} strokeWidth={8} />
            <path d="M -330 520 C -320 700 -300 900 -300 1100 M 380 520 C 400 700 410 900 420 1100" stroke={C.robeS} strokeWidth={6} fill="none" opacity={0.8} />
            {/* neck: stretched as he looks up */}
            <path d="M -110 20 C -100 140 -90 260 -80 330 L 160 330 C 150 220 140 100 130 -40 Z" fill={C.skin} stroke={C.ink} strokeWidth={3.2} strokeLinejoin="round" />
            <path d="M -96 30 C 0 80 90 40 132 -36 L 150 160 C 100 200 30 190 -70 140 Z" fill={C.skinS} opacity={0.85} />
            <path d="M -92 150 C -108 175 -106 196 -90 210" fill="none" stroke={C.skinD} strokeWidth={3} />
            <path d="M 110 30 C 70 130 10 230 -30 320" fill="none" stroke={C.skinD} strokeWidth={3} opacity={0.5} />
            <path d="M -110 20 C -100 140 -90 260 -80 330" fill="none" stroke={C.rim} strokeWidth={8} />
            <path d="M -124 300 C -60 332 80 332 178 290 L 188 372 C 80 412 -70 408 -138 372 Z" fill={C.qamis} stroke={C.ink} strokeWidth={3.2} strokeLinejoin="round" />
            <path d="M -124 300 C -60 332 80 332 178 290 L 188 372 C 80 412 -70 408 -138 372 Z" fill="url(#s4-emb)" />
            <path d="M 20 330 L 24 410" stroke={C.ink} strokeWidth={3} />
          </g>
          <g transform={`translate(560 860) rotate(${tilt} 40 190)`}>
            <Head id="s4" o={o} s={s} sway={sway} />
          </g>
        </g>
      </Svg>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- the Episode 4 overlay set: pinned headline, captions, sound
// Pinned headline in the Episode 4 style (red box near the top), on screen the whole clip.
const Pinned: React.FC<{ text: string }> = ({ text }) => {
  const frame = useCurrentFrame();
  const pulse = 1 + 0.03 * Math.sin(frame * 0.15);
  return (
    <div style={{ position: "absolute", top: 250, left: 0, width: "100%", textAlign: "center" }}>
      <span style={{ display: "inline-block", transform: `scale(${pulse})`, fontFamily: sans, fontWeight: 900, fontSize: 46, color: "#fff", background: "rgba(150,10,10,0.82)", padding: "8px 24px", borderRadius: 12, letterSpacing: 1 }}>{text}</span>
    </div>
  );
};

type Sfx = { src: string; from: number; len?: number; vol: number; fadeIn?: number; fadeOut?: number; loop?: boolean };
const vol = (s: Sfx) => (f: number) => {
  const len = s.len ?? 99999;
  const a = s.fadeIn ? Math.min(1, f / s.fadeIn) : 1;
  const b = s.fadeOut ? Math.min(1, Math.max(0, (len - f) / s.fadeOut)) : 1;
  return s.vol * a * b;
};

// Captions: the Episode 4 caption type (Montserrat 800, white) in a dark rounded box, a few words at a time.
type Cap = { from: number; to: number; words: { t: number; w: string }[] };
const Captions: React.FC = () => {
  const frame = useCurrentFrame();
  const cap = (P.captions as Cap[]).find((c) => frame >= c.from && frame < c.to);
  if (!cap) return null;
  const pop = interpolate(frame, [cap.from, cap.from + 4], [0.9, 1], clamp);
  return (
    <div style={{ position: "absolute", top: 1430, width: "100%", display: "flex", justifyContent: "center" }}>
      <div style={{ transform: `scale(${pop})`, backgroundColor: "rgba(12,9,8,0.78)", borderRadius: 28, padding: "16px 38px", fontFamily: `"${sans}", "${amiri}"`, fontWeight: 800, fontSize: 70, lineHeight: 1.16, color: "#ffffff", textAlign: "center", maxWidth: 960 }}>
        {cap.words.map((w, i) =>
          frame >= w.t ? (
            <span key={i}>
              {i ? " " : ""}
              {w.w}
            </span>
          ) : null,
        )}
      </div>
    </div>
  );
};

const SHOTS: Record<number, React.FC<{ impact?: number }>> = { 1: Shot1, 2: Shot2, 3: Shot3 as React.FC<{ impact?: number }>, 4: Shot4 };

// The 2D-over-3D shots with no text, grain or sound: the layout guides the anime keyframes are repainted from
// (tools/ep5_keys.py renders these frames, then the anime model repaints each one at the same seed per shot).
export const Ep5Guide: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: "#000" }}>
    {P.shots.map((s) => {
      const S = SHOTS[s.shot];
      return (
        <Sequence key={s.shot} from={s.from} durationInFrames={s.len} premountFor={0}>
          <S impact={99} />
        </Sequence>
      );
    })}
  </AbsoluteFill>
);

export const Ep5Pilot: React.FC<{ muted?: boolean }> = ({ muted }) => (
  <AbsoluteFill style={{ backgroundColor: "#000" }}>
    {P.shots.map((s) => {
      const S = ANIME_SHOTS[s.shot];
      return (
        <Sequence key={s.shot} from={s.from} durationInFrames={s.len} premountFor={0}>
          <S impact={(s as { impact?: number }).impact} />
        </Sequence>
      );
    })}
    <Grain opacity={0.05} />
    <Captions />
    <Pinned text={P.headline} />
    <Watermark />
    <MovingMark />
    {muted
      ? null
      : (P.sfx as Sfx[]).map((s, i) => (
          <Sequence key={`s${i}`} from={s.from} durationInFrames={Math.max(1, Math.min(s.len ?? P.total, P.total - s.from))}>
            <Html5Audio src={staticFile(`trailer/sfx/${s.src}.mp3`)} volume={vol(s)} loop={s.loop} />
          </Sequence>
        ))}
  </AbsoluteFill>
);
