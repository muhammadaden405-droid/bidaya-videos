import React from "react";
import { AbsoluteFill, Easing, Html5Audio, Img, interpolate, random, staticFile, useCurrentFrame } from "remotion";
import { sans } from "../fonts";
import { MovingMark, Watermark } from "../ep4/Episode";

// Companions of the Cave, 5 s test: the owner's Flow pictures 1A-1E (the crowd bowing to the idols) crossfaded in
// order under a slow push toward the idols, with dust, light rays and the caption.
export const KAHF_TEST_LEN = 150;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const KEYS = ["1A", "1B", "1C", "1D", "1E"];
const AT = [0, 26, 52, 78, 104]; // each picture fully on from this frame, 10-frame dissolves
const WORDS = "On their festival day, the whole city bowed to its idols.".split(" ");

export const KahfTest: React.FC = () => {
  const f = useCurrentFrame();
  const z = interpolate(f, [0, 149], [1.0, 1.16], { ...clamp, easing: Easing.inOut(Easing.sin) });
  const x = interpolate(f, [0, 149], [0, -40], clamp);
  const y = interpolate(f, [0, 149], [0, 60], clamp);
  return (
    <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
      <AbsoluteFill style={{ transform: `translate(${x}px, ${y}px) scale(${z})` }}>
        {KEYS.map((k, i) => {
          const o = i === 0 ? 1 : interpolate(f, [AT[i] - 10, AT[i]], [0, 1], clamp);
          return <Img key={k} src={staticFile(`kahf/${k}.jpg`)} style={{ position: "absolute", left: -54, top: -96, width: 1188, height: 2112, opacity: o }} />;
        })}
      </AbsoluteFill>
      {/* light rays shimmering down from the top right */}
      <AbsoluteFill style={{ mixBlendMode: "screen", opacity: 0.22 + 0.08 * Math.sin(f * 0.12), background: "linear-gradient(200deg, rgba(255,214,150,0.7) 0%, rgba(255,214,150,0) 45%)" }} />
      {/* dust */}
      <AbsoluteFill style={{ mixBlendMode: "screen" }}>
        {Array.from({ length: 40 }, (_, i) => {
          const s = 1.5 + random(`s${i}`) * 4;
          const px = (random(`x${i}`) * 1080 + f * (0.4 + random(`v${i}`))) % 1080;
          const py = random(`y${i}`) * 1920 - f * (0.3 + random(`u${i}`) * 0.6) + Math.sin((f + i * 11) * 0.06) * 12;
          return <div key={i} style={{ position: "absolute", left: px, top: py, width: s, height: s, borderRadius: 99, background: "#ffe6bf", opacity: 0.35 + 0.4 * random(`o${i}`), boxShadow: `0 0 ${s * 2}px ${s}px rgba(255,210,140,0.45)` }} />;
        })}
      </AbsoluteFill>
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 50%, rgba(0,0,0,0) 50%, rgba(0,0,0,0.5) 100%)" }} />
      {/* caption, word by word, Episode 4 style */}
      <div style={{ position: "absolute", top: "70%", width: "100%", textAlign: "center", padding: "0 60px", fontFamily: sans, fontWeight: 800, fontSize: 66, lineHeight: 1.16, color: "#fff", textShadow: "0 3px 0 #000, 0 0 14px rgba(0,0,0,0.85), 0 0 4px #000" }}>
        {WORDS.map((w, i) => {
          const t = 8 + i * 11;
          const cur = f >= t && f < t + 11;
          return <span key={i} style={{ opacity: f >= t ? 1 : 0, color: cur ? "#ffc83a" : "#fff" }}>{w} </span>;
        })}
      </div>
      <Watermark />
      <MovingMark />
      <Html5Audio src={staticFile("trailer/sfx/busy-market-crowd-murmur-walla-01.mp3")} volume={(fr) => 0.28 * Math.min(1, fr / 10) * interpolate(fr, [100, 149], [1, 0.4], clamp)} />
      <Html5Audio src={staticFile("trailer/sfx/blizzard-wind-01.mp3")} volume={0.08} />
    </AbsoluteFill>
  );
};
