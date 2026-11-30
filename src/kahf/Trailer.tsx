import React from "react";
import { AbsoluteFill, Html5Audio, Img, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame } from "remotion";
import { display, sans } from "../fonts";
import { MovingMark, Watermark } from "../ep4/Episode";

// Companions of the Cave, 15 s trailer (9:16). Six smooth PS2-style Blender shots (blender/kahf-trailer, rendered at
// 540x960 and scaled up with hard pixels) cut into quick shots: wides and punch-ins from the same footage, whip-pans and
// flash cuts, then the title. No music: real sounds only. Never says how many young men (18:22).
export const KAHF_TRAILER_LEN = 450;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
type Cut = { at: number; len: number; shot: number; from: number; z: number; fx: number; fy: number; t?: "whip" | "flash" };
// fx/fy: where the punch-in is centred (0..1 of the frame)
// each scene video already holds 2-3 camera angles (Blender switches cameras on markers); scenes change with a whip or flash
const CUTS: Cut[] = [
  { at: 0, len: 60, shot: 1, from: 0, z: 1.0, fx: 0.5, fy: 0.5 },
  { at: 60, len: 60, shot: 2, from: 0, z: 1.0, fx: 0.5, fy: 0.5, t: "flash" },
  { at: 120, len: 75, shot: 3, from: 0, z: 1.0, fx: 0.5, fy: 0.5, t: "whip" },
  { at: 195, len: 75, shot: 4, from: 0, z: 1.0, fx: 0.5, fy: 0.5, t: "whip" },
  { at: 270, len: 75, shot: 5, from: 0, z: 1.0, fx: 0.5, fy: 0.5, t: "flash" },
  { at: 345, len: 60, shot: 6, from: 0, z: 1.0, fx: 0.5, fy: 0.5, t: "whip" },
];
// camera cuts inside the scene videos (timeline frames), for a soft whoosh on each
const CAM_CUTS = [20, 40, 80, 100, 145, 170, 220, 245, 295, 320, 375];
const CAPS: [number, number, string][] = [
  [4, 58, "A whole city bowed to idols."],
  [62, 118, "A few young men refused."],
  [124, 193, "They fled with their faith…"],
  [199, 268, "…into a cave."],
  [274, 343, "They slept…"],
  [349, 403, "…309 years."],
];

const Frame: React.FC<{ shot: number; from: number; z: number; fx: number; fy: number; len: number; t?: Cut["t"] }> = ({ shot, from, z, fx, fy, len, t }) => {
  const f = useCurrentFrame();
  const drift = interpolate(f, [0, len], [0, 0.04]);           // a slow push inside every cut keeps it alive
  const zz = z + drift;
  const tx = (0.5 - fx) * 1080 * (zz - 1);
  const ty = (0.5 - fy) * 1920 * (zz - 1);
  const whipIn = t === "whip" ? interpolate(f, [0, 4], [1, 0], clamp) : 0;
  const blur = whipIn * 18;
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <AbsoluteFill style={{ transform: `translate(${tx + whipIn * 260}px, ${ty}px) scale(${zz})`, filter: blur ? `blur(${blur}px)` : undefined }}>
        <OffthreadVideo src={staticFile(`kahf/trailer/t${shot}.mp4`)} startFrom={from} muted style={{ width: 1080, height: 1920, imageRendering: "pixelated" }} />
      </AbsoluteFill>
      {t === "flash" ? <AbsoluteFill style={{ background: "#fff8e8", opacity: interpolate(f, [0, 5], [0.85, 0], clamp) }} /> : null}
    </AbsoluteFill>
  );
};

const Caption: React.FC = () => {
  const f = useCurrentFrame();
  const c = CAPS.find(([a, b]) => f >= a && f < b);
  if (!c) return null;
  const pop = interpolate(f, [c[0], c[0] + 4], [0.8, 1], clamp);
  return (
    <div style={{ position: "absolute", top: "68%", width: "100%", textAlign: "center", padding: "0 70px", transform: `scale(${pop})`, fontFamily: sans, fontWeight: 900, fontSize: 74, lineHeight: 1.1, color: "#fff", textShadow: "0 4px 0 #000, 0 0 18px rgba(0,0,0,0.9), 0 0 4px #000" }}>
      {c[2]}
    </div>
  );
};

const Title: React.FC = () => {
  const f = useCurrentFrame();
  const a = interpolate(f, [0, 6], [1.25, 1], clamp);
  const o = interpolate(f, [0, 4], [0, 1], clamp);
  const b = interpolate(f, [10, 18], [0, 1], clamp);
  return (
    <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 45%, #2a2118 0%, #0c0906 70%)", alignItems: "center", justifyContent: "center" }}>
      <div style={{ textAlign: "center", transform: `scale(${a})`, opacity: o }}>
        <div style={{ fontFamily: display, fontWeight: 700, fontSize: 92, lineHeight: 1.05, color: "#f1d9a0", letterSpacing: 4, textShadow: "0 0 30px rgba(255,190,90,0.45), 0 4px 0 #000" }}>THE<br />COMPANIONS<br />OF THE CAVE</div>
        <div style={{ marginTop: 40, fontFamily: sans, fontWeight: 800, fontSize: 44, letterSpacing: 10, color: "#fff", opacity: b }}>NEXT EPISODE</div>
        <Img src={staticFile("logo.png")} style={{ width: 150, marginTop: 40, opacity: b, borderRadius: 999 }} />
      </div>
    </AbsoluteFill>
  );
};

const sfx = (n: string) => staticFile(`trailer/sfx/${n}.mp3`);

export const KahfTrailer: React.FC = () => (
  <AbsoluteFill style={{ background: "#000" }}>
    {CUTS.map((c, i) => (
      <Sequence key={i} from={c.at} durationInFrames={c.len}>
        <Frame {...c} />
      </Sequence>
    ))}
    <Sequence from={405} durationInFrames={45}><Title /></Sequence>
    <Caption />
    <AbsoluteFill style={{ pointerEvents: "none", background: "radial-gradient(ellipse at 50% 50%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.5) 100%)" }} />
    <Watermark />
    <MovingMark />
    {/* real sounds, no music */}
    <Sequence durationInFrames={120}><Html5Audio src={sfx("busy-market-crowd-murmur-walla-01")} volume={(f) => 0.3 * interpolate(f, [100, 120], [1, 0], clamp)} /></Sequence>
    <Sequence from={120} durationInFrames={75}><Html5Audio src={sfx("footsteps-stone-01")} volume={0.45} /></Sequence>
    <Sequence from={195} durationInFrames={75}><Html5Audio src={sfx("blizzard-wind-01")} volume={0.16} /></Sequence>
    <Sequence from={270} durationInFrames={135}><Html5Audio src={sfx("cave-ambience-01")} volume={0.35} /></Sequence>
    {CUTS.filter((c) => c.t === "whip").map((c) => <Sequence key={`w${c.at}`} from={Math.max(0, c.at - 3)}><Html5Audio src={sfx("short-video-whoosh-01")} volume={0.3} /></Sequence>)}
    {CAM_CUTS.map((a) => <Sequence key={`cw${a}`} from={a - 2}><Html5Audio src={sfx("short-video-whoosh-01")} volume={0.12} /></Sequence>)}
    <Sequence from={405}><Html5Audio src={sfx("stone-door-grind-02")} volume={0.55} /></Sequence>
    <Sequence from={406}><Html5Audio src={sfx("rock-crumbling-01")} volume={0.3} /></Sequence>
  </AbsoluteFill>
);
