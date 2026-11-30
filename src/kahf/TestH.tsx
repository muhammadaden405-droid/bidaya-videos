import React from "react";
import { AbsoluteFill, Easing, Html5Audio, Img, OffthreadVideo, Sequence, interpolate, random, staticFile, useCurrentFrame } from "remotion";
import { sans } from "../fonts";
import { MovingMark, Watermark } from "../ep4/Episode";

// Companions of the Cave, 5 s, 16:9 HD: two 3x3 storyboard grids from the owner's Flow (cut into 1A-1I, 2A-2I).
// Shot 1 (0-74): the crowd bows in a wave, quick dissolves under a slow push. Shot 2 (75-149): the camera tilts up the
// idol: each frame slides down out of view as the next slides in from above, ending in the white sun flare.
export const KAHF_H_LEN = 300;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const L = "ABCDEFGHI".split("");
const WORDS = "On their festival day, the whole city bowed to its idols.".split(" ");

const Shot1: React.FC<{ f: number }> = ({ f }) => {
  const z = interpolate(f, [0, 74], [1.0, 1.1], { ...clamp, easing: Easing.inOut(Easing.sin) });
  return (
    <AbsoluteFill style={{ transform: `scale(${z})` }}>
      {L.map((k, i) => {
        const at = i * 8;
        const o = i === 0 ? 1 : interpolate(f, [at - 4, at], [0, 1], clamp);
        return o > 0 ? <Img key={k} src={staticFile(`kahf/1${k}_h.jpg`)} style={{ position: "absolute", left: -48, top: -27, width: 2016, height: 1134, opacity: o }} /> : null;
      })}
    </AbsoluteFill>
  );
};

const Shot2: React.FC<{ f: number }> = ({ f }) => {
  const step = 8;
  const i = Math.min(8, Math.floor(f / step));
  const t = interpolate(f - i * step, [step - 4, step], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) });
  const shake = Math.sin(f * 1.7) * 2;
  const img = (k: string, y: number, o: number) => <Img key={k} src={staticFile(`kahf/2${k}_h.jpg`)} style={{ position: "absolute", left: -48 + shake, top: -27 + y, width: 2016, height: 1134, opacity: o }} />;
  return (
    <AbsoluteFill>
      {img(L[i], i < 8 ? t * 260 : 0, i < 8 ? 1 - t * 0.6 : 1)}
      {i < 8 && t > 0 ? img(L[i + 1], -260 * (1 - t), t) : null}
      <AbsoluteFill style={{ background: "#fffaf0", opacity: interpolate(f, [62, 74], [0, 0.9], clamp), mixBlendMode: "screen" }} />
    </AbsoluteFill>
  );
};

// (the keyframe-only versions, kept for comparison)
export const KahfKeysH: React.FC = () => { const f = useCurrentFrame(); return f < 75 ? <Shot1 f={f} /> : <Shot2 f={f - 75} />; };

export const KahfTestH: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
      {/* the RIFE-smoothed shots (tools/kahf_rife.py): in-between frames invented between the storyboard keyframes */}
      <Sequence durationInFrames={150}>
        <AbsoluteFill style={{ transform: `scale(${interpolate(f, [0, 149], [1.0, 1.08], { ...clamp, easing: Easing.inOut(Easing.sin) })})` }}>
          <OffthreadVideo src={staticFile("kahf/rife_1.mp4")} muted />
        </AbsoluteFill>
      </Sequence>
      <Sequence from={150} durationInFrames={150}>
        <OffthreadVideo src={staticFile("kahf/rife_2.mp4")} muted />
        <AbsoluteFill style={{ background: "#fffaf0", opacity: interpolate(f, [282, 299], [0, 0.85], clamp), mixBlendMode: "screen" }} />
      </Sequence>
      <AbsoluteFill style={{ mixBlendMode: "screen" }}>
        {Array.from({ length: 46 }, (_, i) => {
          const s = 1.5 + random(`s${i}`) * 4;
          const px = (random(`x${i}`) * 1920 + f * (0.5 + random(`v${i}`))) % 1920;
          const py = random(`y${i}`) * 1080 - f * (0.3 + random(`u${i}`) * 0.6) + Math.sin((f + i * 11) * 0.06) * 10;
          return <div key={i} style={{ position: "absolute", left: px, top: py, width: s, height: s, borderRadius: 99, background: "#ffe6bf", opacity: 0.3 + 0.4 * random(`o${i}`), boxShadow: `0 0 ${s * 2}px ${s}px rgba(255,210,140,0.45)` }} />;
        })}
      </AbsoluteFill>
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 50%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.45) 100%)" }} />
      <div style={{ position: "absolute", bottom: 64, width: "100%", textAlign: "center", fontFamily: sans, fontWeight: 800, fontSize: 52, color: "#fff", textShadow: "0 3px 0 #000, 0 0 14px rgba(0,0,0,0.85), 0 0 4px #000" }}>
        {WORDS.map((w, i) => {
          const t = 12 + i * 16;
          return <span key={i} style={{ opacity: f >= t ? 1 : 0, color: f >= t && f < t + 16 ? "#ffc83a" : "#fff" }}>{w} </span>;
        })}
      </div>
      <Watermark />
      <MovingMark />
      <Html5Audio src={staticFile("trailer/sfx/busy-market-crowd-murmur-walla-01.mp3")} volume={(fr) => 0.3 * Math.min(1, fr / 10) * interpolate(fr, [130, 170], [1, 0.25], clamp)} />
      <Html5Audio src={staticFile("trailer/sfx/blizzard-wind-01.mp3")} volume={0.08} />
    </AbsoluteFill>
  );
};
