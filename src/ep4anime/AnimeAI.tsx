import React from "react";
import { AbsoluteFill, Html5Audio, OffthreadVideo, Sequence, interpolate, random, staticFile, useCurrentFrame } from "remotion";
import { Captions, Pinned, Watermark, MovingMark } from "../ep4/Episode";

// Episode 4, first 15 s, anime version: the owner's Gemini stills (upscaled with Real-ESRGAN anime, depth from
// Depth Anything V2) moved in 2.5D by tools/ep4anime_plates.py → public/ep4anime/plates.mp4 (not committed).
// This pass adds embers, focus lines, smash-zoom flashes, the episode's captions/title/logo and the sound.
export const ANIME_AI_LEN = 450;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const SMASH = [61, 172, 289, 339];
const CUTS = [106, 203, 284, 383];

/** glowing embers drifting up through the lamplight */
const Embers: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ pointerEvents: "none", mixBlendMode: "screen" }}>
      {Array.from({ length: 46 }, (_, i) => {
        const life = 90 + random(`l${i}`) * 90, born = -random(`b${i}`) * life;
        const t = ((f - born) % life) / life;
        const x = random(`x${i}`) * 1080 + Math.sin((f + i * 17) * 0.05) * 30;
        const y = 1950 - t * (900 + random(`h${i}`) * 900);
        const s = 2 + random(`s${i}`) * 5;
        const o = Math.sin(Math.PI * t) * (0.5 + 0.5 * random(`o${i}`)) * (0.8 + 0.2 * Math.sin(f * 0.4 + i));
        return <div key={i} style={{ position: "absolute", left: x, top: y, width: s, height: s, borderRadius: 99, background: "#ffc46a", opacity: o, boxShadow: `0 0 ${s * 3}px ${s}px rgba(255,140,40,0.8)` }} />;
      })}
    </AbsoluteFill>
  );
};

/** anime focus lines around the edges while the nephew accuses */
const FocusLines: React.FC = () => {
  const f = useCurrentFrame();
  if (f < 284 || f >= 383) return null;
  const k = Math.max(0, ...SMASH.filter((s) => f >= s).map((s) => Math.exp(-(f - s) / 6)));
  const seed = Math.floor(f / 2);
  return (
    <svg width={1080} height={1920} style={{ position: "absolute", opacity: 0.22 + 0.45 * k }}>
      {Array.from({ length: 70 }, (_, i) => {
        const a = (i / 70) * Math.PI * 2 + random(`a${seed}-${i}`) * 0.08;
        const r0 = 620 + random(`r${seed}-${i}`) * 260, r1 = 1500;
        const w = 1.5 + random(`w${seed}-${i}`) * 5;
        const cx = 540, cy = 760;
        return <line key={i} x1={cx + Math.cos(a) * r0} y1={cy + Math.sin(a) * r0 * 1.5} x2={cx + Math.cos(a) * r1} y2={cy + Math.sin(a) * r1 * 1.5} stroke="#fff" strokeWidth={w} strokeLinecap="round" />;
      })}
    </svg>
  );
};

const Flash: React.FC = () => {
  const f = useCurrentFrame();
  const at = SMASH.find((a) => f >= a - 1 && f < a + 6);
  if (at === undefined) return null;
  return <AbsoluteFill style={{ background: "#fff3df", opacity: interpolate(f, [at - 1, at, at + 6], [0, 0.4, 0], clamp), mixBlendMode: "screen" }} />;
};

const Grade: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none", background: "radial-gradient(ellipse at 50% 50%, rgba(0,0,0,0) 45%, rgba(0,0,0,0.35) 80%, rgba(0,0,0,0.6) 100%)" }} />
);

const whoosh = "trailer/sfx/short-video-whoosh-01.mp3";
export const Ep4AnimeAI: React.FC = () => (
  <AbsoluteFill style={{ background: "#000" }}>
    <OffthreadVideo src={staticFile("ep4anime/plates.mp4")} muted />
    <Embers />
    <FocusLines />
    <Grade />
    <Flash />
    <Captions />
    <Pinned />
    <Watermark />
    <MovingMark />
    <Html5Audio src={staticFile("ep4/voice.mp3")} volume={(f) => interpolate(f, [434, 440], [1, 0], clamp)} />
    <Sequence from={2}><Html5Audio src={staticFile("ep4/sfx/door-open.mp3")} volume={0.7} /></Sequence>
    {SMASH.map((a) => <Sequence key={`s${a}`} from={a - 4}><Html5Audio src={staticFile(whoosh)} volume={0.34} /></Sequence>)}
    {CUTS.filter((c) => !SMASH.some((s) => Math.abs(s - c) < 8)).map((a) => <Sequence key={`c${a}`} from={a - 3}><Html5Audio src={staticFile(whoosh)} volume={0.13} /></Sequence>)}
  </AbsoluteFill>
);
