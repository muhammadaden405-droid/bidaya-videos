import React from "react";
import * as THREE from "three";
import { mergeVertices } from "three/examples/jsm/utils/BufferGeometryUtils.js";

// Cel-shading kit for the 3D anime test: hard 3-band toon ramp + inverted-hull ink outlines.
export type V3 = [number, number, number];

let GRAD: THREE.DataTexture | null = null;
/** 3 hard bands: deep shadow, mid, lit — the "anime" look */
export const grad = () => {
  if (!GRAD) {
    const d = new Uint8Array([78, 78, 78, 255, 158, 158, 158, 255, 255, 255, 255, 255]);
    GRAD = new THREE.DataTexture(d, 3, 1, THREE.RGBAFormat);
    GRAD.minFilter = THREE.NearestFilter;
    GRAD.magFilter = THREE.NearestFilter;
    GRAD.generateMipmaps = false;
    GRAD.needsUpdate = true;
  }
  return GRAD;
};

const OUT = new Map<string, THREE.ShaderMaterial>();
/** ink outline: the mesh drawn again, pushed out along its normals, back faces only */
export const inkMat = (t: number, color = "#0a0505") => {
  const k = `${t}|${color}`;
  let m = OUT.get(k);
  if (!m) {
    m = new THREE.ShaderMaterial({
      uniforms: { t: { value: t }, c: { value: new THREE.Color(color) } },
      vertexShader: "uniform float t; void main(){ vec3 p = position + normal * t; gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0); }",
      fragmentShader: "uniform vec3 c; void main(){ gl_FragColor = vec4(c, 1.0); }",
      side: THREE.BackSide,
    });
    OUT.set(k, m);
  }
  return m;
};

/** smooth normals across seams (lathe/sphere seams would otherwise split the outline) */
export const smooth = (g: THREE.BufferGeometry) => {
  g.deleteAttribute("normal");
  g.deleteAttribute("uv");
  const m = mergeVertices(g, 1e-4);
  m.computeVertexNormals();
  return m;
};

/** anime rim light: a hard warm edge where the surface turns away from the camera (added to the toon shader) */
const rimHook = (shader: { fragmentShader: string }) => {
  shader.fragmentShader = shader.fragmentShader.replace(
    "#include <dithering_fragment>",
    "float rimF = 1.0 - max(dot(normalize(normal), normalize(vViewPosition)), 0.0);\n" +
      "gl_FragColor.rgb += vec3(1.0, 0.76, 0.46) * smoothstep(0.64, 0.70, rimF) * 0.30;\n#include <dithering_fragment>",
  );
};

/** painted plaster: a seeded blotchy grey map (multiplies the wall colour) with a few hairline cracks */
const TEX = new Map<string, THREE.CanvasTexture>();
export const plaster = (seed = 1, repeat: [number, number] = [2, 2]) => {
  const k = `${seed}|${repeat}`;
  let t = TEX.get(k);
  if (!t) {
    const c = document.createElement("canvas");
    c.width = c.height = 256;
    const g = c.getContext("2d")!;
    let r = seed * 9301 + 49297;
    const rnd = () => ((r = (r * 9301 + 49297) % 233280) / 233280);
    g.fillStyle = "#e6e6e6";
    g.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 260; i++) {
      const v = Math.round(200 + rnd() * 55);
      g.fillStyle = `rgba(${v},${v},${v},${0.25 + rnd() * 0.35})`;
      g.beginPath();
      g.ellipse(rnd() * 256, rnd() * 256, 6 + rnd() * 34, 4 + rnd() * 22, rnd() * 3.1, 0, Math.PI * 2);
      g.fill();
    }
    g.strokeStyle = "rgba(90,80,70,0.35)";
    g.lineWidth = 1;
    for (let i = 0; i < 7; i++) {
      let x = rnd() * 256, y = rnd() * 256;
      g.beginPath();
      g.moveTo(x, y);
      for (let j = 0; j < 6; j++) g.lineTo((x += (rnd() - 0.5) * 30), (y += rnd() * 18));
      g.stroke();
    }
    t = new THREE.CanvasTexture(c);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(repeat[0], repeat[1]);
    t.colorSpace = THREE.SRGBColorSpace;
    TEX.set(k, t);
  }
  return t;
};

type TMProps = {
  geo: THREE.BufferGeometry; color: string; ink?: number; p?: V3; r?: V3; s?: V3 | number;
  emissive?: string; ei?: number; cast?: boolean; receive?: boolean; opacity?: number; double?: boolean; map?: THREE.Texture; rim?: boolean;
};
/** a toon-shaded mesh with an optional ink outline */
export const TM: React.FC<TMProps> = ({ geo, color, ink, p, r, s, emissive, ei, cast = true, receive = true, opacity, double, map, rim = true }) => (
  <group position={p} rotation={r} scale={typeof s === "number" ? [s, s, s] : s}>
    <mesh geometry={geo} castShadow={cast} receiveShadow={receive}>
      <meshToonMaterial key={rim ? "rim" : "plain"} color={color} gradientMap={grad()} map={map ?? null} onBeforeCompile={rim ? rimHook : undefined} customProgramCacheKey={() => (rim ? "toon-rim" : "toon")} emissive={emissive ?? "#000000"} emissiveIntensity={ei ?? 0} transparent={opacity !== undefined} opacity={opacity ?? 1} side={double ? THREE.DoubleSide : THREE.FrontSide} />
    </mesh>
    {ink ? <mesh geometry={geo} material={inkMat(ink)} /> : null}
  </group>
);

/** flat-colour mesh (mouths, glows): not lit */
export const FM: React.FC<{ geo: THREE.BufferGeometry; color: string; p?: V3; r?: V3; s?: V3 | number; opacity?: number; additive?: boolean }> = ({ geo, color, p, r, s, opacity, additive }) => (
  <mesh geometry={geo} position={p} rotation={r} scale={typeof s === "number" ? [s, s, s] : s}>
    <meshBasicMaterial color={color} transparent={opacity !== undefined || additive} opacity={opacity ?? 1} blending={additive ? THREE.AdditiveBlending : THREE.NormalBlending} depthWrite={!additive} polygonOffset polygonOffsetFactor={-4} fog={!additive} toneMapped={false} />
  </mesh>
);

// shared geometries
export const G = {
  sphere: smooth(new THREE.SphereGeometry(1, 40, 28)),
  disc: new THREE.CircleGeometry(1, 40),
  box: new THREE.BoxGeometry(1, 1, 1),
  cyl: smooth(new THREE.CylinderGeometry(1, 1, 1, 28, 1, false)),
  torus: smooth(new THREE.TorusGeometry(1, 0.42, 18, 44)),
  ring: smooth(new THREE.TorusGeometry(1, 0.085, 12, 56)),
};
