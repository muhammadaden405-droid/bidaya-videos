import React from "react";
import { AbsoluteFill, Easing, interpolate, random, staticFile, useCurrentFrame } from "remotion";

// Episode 5 pilot, anime pass: the key poses (tools/ep5_keys.sh: the 2D-over-3D guide frames repainted by the local
// anime model, one seed per shot) played as limited animation: each pose holds, then snaps to the next through a short
// smear (both poses blurred along the motion), with camera moves, shake, dust, speed lines and the cut to black.
// Frame numbers here are relative to each shot (the Sequence in Pilot.tsx starts them at 0).
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const W = 1080;
const H = 1920;
const key = (k: string) => staticFile(`ep5/keys/${k}.png`);

// optional extra eye shadow per key, in 1080x1920 image space (polygon points), for any key where the eyes show
export const EYE_BANDS: Record<string, string> = {};

type Pose = { k: string; at: number }; // pose k is fully on from frame `at`
type Cam = { z: number; x: number; y: number; r: number };

/** pose layer: the image, its optional eye band, all moved by one camera so the band stays on the face */
const Layer: React.FC<{ k: string; cam: Cam; opacity: number; blurX?: number; blurY?: number; id: string }> = ({ k, cam, opacity, blurX = 0, blurY = 0, id }) => (
  <svg viewBox={`0 0 ${W} ${H}`} width={W} height={H} style={{ position: "absolute", inset: 0, opacity }}>
    <defs>
      <filter id={`${id}-mb`} x="-10%" y="-10%" width="120%" height="120%">
        <feGaussianBlur stdDeviation={`${blurX} ${blurY}`} />
      </filter>
    </defs>
    <g transform={`translate(${W / 2 + cam.x} ${H / 2 + cam.y}) rotate(${cam.r}) scale(${cam.z}) translate(${-W / 2} ${-H / 2})`} filter={blurX || blurY ? `url(#${id}-mb)` : undefined}>
      <image href={key(k)} x={0} y={0} width={W} height={H} preserveAspectRatio="xMidYMid slice" />
      {EYE_BANDS[k] ? <polygon points={EYE_BANDS[k]} fill="#07050a" /> : null}
    </g>
  </svg>
);

/** limited animation: holds each pose, smears across `smear` frames into the next */
const Poses: React.FC<{ poses: Pose[]; smear: number; cam: (f: number) => Cam; dir: [number, number]; id: string }> = ({ poses, smear, cam, dir, id }) => {
  const f = useCurrentFrame();
  const c = cam(f);
  let cur = 0;
  while (cur < poses.length - 1 && f >= poses[cur + 1].at) cur++;
  const next = poses[cur + 1];
  const t = next ? interpolate(f, [next.at - smear, next.at], [0, 1], clamp) : 0;
  if (t <= 0) return <Layer k={poses[cur].k} cam={c} opacity={1} id={`${id}a`} />;
  const blur = Math.sin(Math.PI * t) * 16;
  const push = Math.sin(Math.PI * t) * 26;
  const moved = { ...c, x: c.x + dir[0] * push, y: c.y + dir[1] * push };
  return (
    <>
      <Layer k={poses[cur].k} cam={moved} opacity={1} blurX={Math.abs(dir[0]) * blur} blurY={Math.abs(dir[1]) * blur} id={`${id}a`} />
      <Layer k={next.k} cam={moved} opacity={t} blurX={Math.abs(dir[0]) * blur} blurY={Math.abs(dir[1]) * blur} id={`${id}b`} />
    </>
  );
};

/** dust drifting through the light */
const Dust: React.FC<{ n?: number; drift?: number }> = ({ n = 40, drift = 1 }) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ pointerEvents: "none", mixBlendMode: "screen" }}>
      {Array.from({ length: n }, (_, i) => {
        const x = (random(`dx${i}`) * W + f * drift * (0.6 + random(`dv${i}`)) * 2) % W;
        const y = random(`dy${i}`) * H + Math.sin((f + i * 13) * 0.07) * 18 - f * 0.6;
        const s = 2 + random(`ds${i}`) * 5;
        const o = 0.25 + 0.45 * random(`do${i}`) * (0.7 + 0.3 * Math.sin(f * 0.3 + i));
        return <div key={i} style={{ position: "absolute", left: x, top: y, width: s, height: s, borderRadius: 99, background: "#ffe6bf", opacity: o, boxShadow: `0 0 ${s * 2}px ${s}px rgba(255,210,140,0.5)` }} />;
      })}
    </AbsoluteFill>
  );
};

const Grade: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: "none", background: "radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 50%, rgba(0,0,0,0.3) 82%, rgba(0,0,0,0.55) 100%)" }} />
);

const shakeAt = (f: number, hits: number[], amp: number) => {
  let x = 0;
  let y = 0;
  for (const h of hits) {
    const t = f - h;
    if (t >= 0 && t < 14) {
      const k = (1 - t / 14) * amp;
      x += Math.sin(t * 2.7 + h) * k;
      y += Math.cos(t * 3.3 + h) * k;
    }
  }
  return { x, y };
};

// ---------------------------------------------------------------- shot 1 (45 f): the grip tightens, then the club lifts
export const AShot1: React.FC = () => {
  const f = useCurrentFrame();
  const lift = interpolate(f, [24, 44], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) });
  const tremble = f >= 9 && f < 24 ? Math.sin(f * 2.6) * 4 : 0;
  return (
    <AbsoluteFill>
      <Poses
        id="a1"
        poses={[{ k: "g002", at: 0 }, { k: "g014", at: 10 }, { k: "g040", at: 26 }]}
        smear={3}
        dir={[0, -1]}
        cam={(fr) => ({ z: interpolate(fr, [0, 44], [1.06, 1.14]), x: tremble, y: interpolate(fr, [0, 44], [12, -30]) - 40 * lift, r: 0 })}
      />
      <Dust n={30} />
      <Grade />
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- shot 2 (45 f): low angle, the club goes up over the Stone
export const AShot2: React.FC = () => {
  const f = useCurrentFrame();
  const s = shakeAt(f, [20], 7);
  return (
    <AbsoluteFill>
      <Poses
        id="a2"
        poses={[{ k: "g047", at: 0 }, { k: "g080", at: 20 }]}
        smear={4}
        dir={[0, -1]}
        cam={(fr) => ({ z: interpolate(fr, [0, 44], [1.04, 1.13], { easing: Easing.inOut(Easing.sin) }), x: s.x, y: s.y + interpolate(fr, [0, 44], [18, -14]), r: interpolate(fr, [0, 44], [-0.6, 0.6]) })}
      />
      <Dust n={46} drift={1.4} />
      <Grade />
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- shot 3 (30 f): the swing smears down; black before contact
export const AShot3: React.FC<{ impact?: number }> = ({ impact = 18 }) => {
  const f = useCurrentFrame();
  if (f >= impact) return <AbsoluteFill style={{ backgroundColor: "#000" }} />;
  const s = shakeAt(f, [8], 16);
  const lines = interpolate(f, [7, 12], [0, 1], clamp);
  return (
    <AbsoluteFill>
      <Poses
        id="a3"
        poses={[{ k: "g092", at: 0 }, { k: "g104", at: 9 }]}
        smear={3}
        dir={[0.6, 0.8]}
        cam={(fr) => ({ z: interpolate(fr, [0, 7, 17], [1.05, 1.04, 1.16], { easing: Easing.in(Easing.quad) }), x: s.x, y: s.y, r: interpolate(fr, [0, 17], [0, 1.6]) })}
      />
      <svg width={W} height={H} style={{ position: "absolute", inset: 0, opacity: lines * 0.8 }}>
        {Array.from({ length: 60 }, (_, i) => {
          const seed = Math.floor(f / 2);
          const a = (i / 60) * Math.PI * 2 + random(`a${seed}-${i}`) * 0.1;
          const r0 = 380 + random(`r${seed}-${i}`) * 300;
          const w = 1.5 + random(`w${seed}-${i}`) * 6;
          const cx = 640;
          const cy = 1150;
          return <line key={i} x1={cx + Math.cos(a) * r0} y1={cy + Math.sin(a) * r0 * 1.4} x2={cx + Math.cos(a) * 1700} y2={cy + Math.sin(a) * 1700 * 1.4} stroke="#fff" strokeWidth={w} strokeLinecap="round" />;
        })}
      </svg>
      <Grade />
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- shot 4 (30 f): the sneer up at the sky; the mouth opens
export const AShot4: React.FC = () => {
  const f = useCurrentFrame();
  const pop = interpolate(f, [12, 15, 20], [0, 1, 0], clamp);
  return (
    <AbsoluteFill>
      <Poses
        id="a4"
        poses={[{ k: "g121", at: 0 }, { k: "g145", at: 14 }]}
        smear={3}
        dir={[0, -1]}
        cam={(fr) => ({ z: interpolate(fr, [0, 29], [1.03, 1.12], { easing: Easing.out(Easing.sin) }) + 0.015 * pop, x: 0, y: interpolate(fr, [0, 29], [10, -24]), r: interpolate(fr, [0, 29], [0, -1.2]) })}
      />
      <Dust n={26} />
      <Grade />
    </AbsoluteFill>
  );
};

export const ANIME_SHOTS: Record<number, React.FC<{ impact?: number }>> = { 1: AShot1, 2: AShot2, 3: AShot3, 4: AShot4 };
