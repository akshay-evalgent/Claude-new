import * as THREE from "three";

/**
 * One light rig per set. Every stylised material in the set shares these uniform objects,
 * so a shot "relights" the whole world by changing a handful of values.
 */
export class LightRig {
  u = {
    uTime: { value: 0 },
    uKeyDir: { value: new THREE.Vector3(0.4, 0.8, 0.45).normalize() },
    uKeyColor: { value: new THREE.Color(0.6, 0.7, 1.0) },
    uSkyColor: { value: new THREE.Color(0.08, 0.12, 0.22) },
    uGroundColor: { value: new THREE.Color(0.02, 0.04, 0.07) },
    uRimDir: { value: new THREE.Vector3(-0.3, 0.5, -0.8).normalize() },
    uRimColor: { value: new THREE.Color(0.5, 0.7, 1.0) },
    uFogColor: { value: new THREE.Color(0.01, 0.02, 0.05) },
    uFogDensity: { value: 0.01 },
    uPointPos: { value: new THREE.Vector3(0, -1000, 0) },
    uPointColor: { value: new THREE.Color(0, 0, 0) },
    uPointRange: { value: 3 },
    uPoint2Pos: { value: new THREE.Vector3(0, -1000, 0) },
    uPoint2Color: { value: new THREE.Color(0, 0, 0) },
    uPoint2Range: { value: 3 },
  };
  set(o: {
    keyDir?: [number, number, number]; key?: THREE.ColorRepresentation; keyI?: number;
    sky?: THREE.ColorRepresentation; skyI?: number; ground?: THREE.ColorRepresentation; groundI?: number;
    rimDir?: [number, number, number]; rim?: THREE.ColorRepresentation; rimI?: number;
    fog?: THREE.ColorRepresentation; fogI?: number; fogDensity?: number;
  }) {
    const u = this.u;
    if (o.keyDir) u.uKeyDir.value.set(...o.keyDir).normalize();
    if (o.key !== undefined) u.uKeyColor.value.set(o.key).multiplyScalar(o.keyI ?? 1);
    if (o.sky !== undefined) u.uSkyColor.value.set(o.sky).multiplyScalar(o.skyI ?? 1);
    if (o.ground !== undefined) u.uGroundColor.value.set(o.ground).multiplyScalar(o.groundI ?? 1);
    if (o.rimDir) u.uRimDir.value.set(...o.rimDir).normalize();
    if (o.rim !== undefined) u.uRimColor.value.set(o.rim).multiplyScalar(o.rimI ?? 1);
    if (o.fog !== undefined) u.uFogColor.value.set(o.fog).multiplyScalar(o.fogI ?? 1);
    if (o.fogDensity !== undefined) u.uFogDensity.value = o.fogDensity;
  }
  point(pos: THREE.Vector3, color: THREE.ColorRepresentation, intensity: number, range: number) {
    this.u.uPointPos.value.copy(pos);
    this.u.uPointColor.value.set(color).multiplyScalar(intensity);
    this.u.uPointRange.value = range;
  }
  point2(pos: THREE.Vector3, color: THREE.ColorRepresentation, intensity: number, range: number) {
    this.u.uPoint2Pos.value.copy(pos);
    this.u.uPoint2Color.value.set(color).multiplyScalar(intensity);
    this.u.uPoint2Range.value = range;
  }
}

export const RIG_PARS = /* glsl */ `
uniform float uTime;
uniform vec3 uKeyDir; uniform vec3 uKeyColor; uniform vec3 uSkyColor; uniform vec3 uGroundColor;
uniform vec3 uRimDir; uniform vec3 uRimColor; uniform vec3 uFogColor; uniform float uFogDensity;
uniform vec3 uPointPos; uniform vec3 uPointColor; uniform float uPointRange;
uniform vec3 uPoint2Pos; uniform vec3 uPoint2Color; uniform float uPoint2Range;
`;

export const NOISE_GLSL = /* glsl */ `
float hash21(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p+45.32); return fract(p.x*p.y); }
float hash31(vec3 p){ p = fract(p*vec3(443.897, 441.423, 437.195)); p += dot(p, p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float vnoise(vec2 p){ vec2 i=floor(p), f=fract(p); vec2 u=f*f*(3.-2.*f);
  return mix(mix(hash21(i),hash21(i+vec2(1,0)),u.x), mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),u.x), u.y); }
float vnoise3(vec3 p){ vec3 i=floor(p), f=fract(p); vec3 u=f*f*(3.-2.*f);
  return mix(mix(mix(hash31(i),hash31(i+vec3(1,0,0)),u.x), mix(hash31(i+vec3(0,1,0)),hash31(i+vec3(1,1,0)),u.x), u.y),
             mix(mix(hash31(i+vec3(0,0,1)),hash31(i+vec3(1,0,1)),u.x), mix(hash31(i+vec3(0,1,1)),hash31(i+vec3(1,1,1)),u.x), u.y), u.z); }
float fbm(vec2 p){ float a=.5, s=0.; for(int i=0;i<4;i++){ s+=a*vnoise(p); p=p*2.03+vec2(17.3,9.1); a*=.5; } return s; }
float fbm3(vec3 p){ float a=.5, s=0.; for(int i=0;i<3;i++){ s+=a*vnoise3(p); p=p*2.03+vec3(17.3,9.1,4.7); a*=.5; } return s; }
`;

export type ToonOpts = {
  color: THREE.ColorRepresentation;
  /** second colour blended in along object-space Y (belly / gradient) */
  color2?: THREE.ColorRepresentation;
  gradient?: [number, number];
  rim?: number; rimPower?: number;
  /** velvet sheen: reads as short fur */
  fuzz?: number;
  spec?: number; shine?: number;
  emissive?: THREE.ColorRepresentation; emissiveI?: number;
  opacity?: number;
  /** cloth/hair flutter amplitude (object units), strongest at low object-space Y */
  flutter?: number;
  /** procedural surface detail: 1 = turtle scutes, 2 = fur mottling, 3 = mud/earth */
  pattern?: number;
  side?: THREE.Side;
  /** 0..1: ignore fog (for objects that must glow through murk) */
  noFog?: boolean;
  depthWrite?: boolean;
};

/** The film's one surface shader: wrapped diffuse, hemisphere ambient, back rim, fur sheen, two point lights, fog. */
export function toon(rig: LightRig, o: ToonOpts): THREE.ShaderMaterial {
  const uniforms = {
    ...rig.u,
    uColor: { value: new THREE.Color(o.color) },
    uColor2: { value: new THREE.Color(o.color2 ?? o.color) },
    uGrad: { value: new THREE.Vector2(...(o.gradient ?? [-1, 1])) },
    uRim: { value: o.rim ?? 1 },
    uRimPower: { value: o.rimPower ?? 2.5 },
    uFuzz: { value: o.fuzz ?? 0 },
    uSpec: { value: o.spec ?? 0 },
    uShine: { value: o.shine ?? 40 },
    uEmissive: { value: new THREE.Color(o.emissive ?? 0x000000).multiplyScalar(o.emissiveI ?? 1) },
    uOpacity: { value: o.opacity ?? 1 },
    uFlutter: { value: o.flutter ?? 0 },
    uWet: { value: 0 },
    uDarken: { value: 1 },
  };
  const mat = new THREE.ShaderMaterial({
    uniforms,
    defines: { PATTERN: o.pattern ?? 0, NOFOG: o.noFog ? 1 : 0 },
    side: o.side ?? THREE.FrontSide,
    transparent: (o.opacity ?? 1) < 1,
    depthWrite: o.depthWrite ?? true,
    vertexShader: /* glsl */ `
      ${RIG_PARS}
      uniform float uFlutter;
      varying vec3 vWorld; varying vec3 vNormal; varying vec3 vObj; varying vec3 vObjN;
      void main(){
        vec3 p = position;
        if (uFlutter > 0.0) {
          float w = smoothstep(0.9, -0.6, position.y);
          p.x += sin(uTime*5.3 + position.y*5.0 + position.z*3.0) * uFlutter * w;
          p.z += cos(uTime*4.1 + position.y*4.0 + position.x*3.0) * uFlutter * w;
        }
        mat4 mm = modelMatrix;
        #ifdef USE_INSTANCING
          mm = modelMatrix * instanceMatrix;
        #endif
        vec4 wp = mm * vec4(p, 1.0);
        vWorld = wp.xyz; vObj = position; vObjN = normal;
        vNormal = normalize(transpose(inverse(mat3(mm))) * normal);
        gl_Position = projectionMatrix * viewMatrix * wp;
      }`,
    fragmentShader: /* glsl */ `
      ${RIG_PARS}
      ${NOISE_GLSL}
      uniform vec3 uColor; uniform vec3 uColor2; uniform vec2 uGrad;
      uniform float uRim; uniform float uRimPower; uniform float uFuzz; uniform float uSpec; uniform float uShine;
      uniform vec3 uEmissive; uniform float uOpacity; uniform float uWet; uniform float uDarken;
      varying vec3 vWorld; varying vec3 vNormal; varying vec3 vObj; varying vec3 vObjN;
      void main(){
        vec3 N = normalize(vNormal);
        if (!gl_FrontFacing) N = -N;
        vec3 V = normalize(cameraPosition - vWorld);
        float NdV = max(dot(N, V), 0.0);
        vec3 base = mix(uColor2, uColor, smoothstep(uGrad.x, uGrad.y, vObj.y));
        #if PATTERN == 1
          // turtle scutes: hexagonal plates with dark grooves and a pale growth ring
          vec2 q = vObj.xz * 3.1; q.x *= 1.1547; q.y += floor(q.x) * 0.5;
          vec2 c = fract(q) - 0.5; vec2 id = floor(q);
          float d = max(abs(c.x)*0.9, abs(c.y)*0.55 + abs(c.x)*0.45);
          float groove = smoothstep(0.36, 0.45, d);
          float ring = smoothstep(0.05, 0.0, abs(d - 0.24));
          base *= mix(0.82, 1.18, hash21(id));
          base = mix(base, base * 0.28, groove);
          base += base * ring * 0.35;
          base *= 0.9 + 0.2 * vnoise(vObj.xz * 14.0);
        #elif PATTERN == 2
          base *= 0.86 + 0.28 * vnoise3(vObj * 26.0) ;
          base *= 0.92 + 0.16 * vnoise3(vObj * 70.0);
        #elif PATTERN == 3
          base *= 0.7 + 0.6 * fbm3(vObj * 9.0);
        #endif
        base *= uDarken;
        float ndl = dot(N, uKeyDir);
        float wrap = smoothstep(-0.35, 0.8, ndl);
        vec3 amb = mix(uGroundColor, uSkyColor, N.y * 0.5 + 0.5);
        vec3 lit = base * (amb + uKeyColor * wrap);
        // local lights (the mud's glow, the hole in the sky)
        vec3 L = uPointPos - vWorld; float dl = length(L);
        lit += base * uPointColor * (max(dot(N, L / dl), 0.0) * 0.75 + 0.25) / (1.0 + pow(dl / uPointRange, 2.0) * 4.0);
        L = uPoint2Pos - vWorld; dl = length(L);
        lit += base * uPoint2Color * (max(dot(N, L / dl), 0.0) * 0.75 + 0.25) / (1.0 + pow(dl / uPoint2Range, 2.0) * 4.0);
        // back rim: the separation light
        float fr = pow(1.0 - NdV, uRimPower);
        float rimMask = smoothstep(-0.35, 0.55, dot(N, uRimDir));
        lit += uRimColor * fr * rimMask * uRim * (0.35 + 0.65 * dot(base, vec3(0.5)) * 2.0);
        // fur sheen
        lit += base * uFuzz * pow(1.0 - NdV, 1.6) * (amb * 2.0 + uKeyColor * (0.35 + 0.65 * wrap));
        // spec (wet surfaces, eyes)
        vec3 H = normalize(uKeyDir + V);
        float sp = uSpec + uWet * 0.6;
        lit += uKeyColor * pow(max(dot(N, H), 0.0), uShine) * sp;
        lit += uEmissive;
        #if NOFOG == 0
          float dist = length(cameraPosition - vWorld);
          float fog = 1.0 - exp(-pow(uFogDensity * dist, 2.0));
          lit = mix(lit, uFogColor, fog);
        #endif
        gl_FragColor = vec4(lit, uOpacity);
      }`,
  });
  return mat;
}

// ---- soft additive glow sprite ----
let _glowTex: THREE.Texture | null = null;
export function glowTexture(): THREE.Texture {
  if (_glowTex) return _glowTex;
  const n = 128;
  const data = new Uint8Array(n * n * 4);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const dx = (x + 0.5) / n * 2 - 1, dy = (y + 0.5) / n * 2 - 1;
    const d = Math.sqrt(dx * dx + dy * dy);
    const a = Math.pow(Math.max(0, 1 - d), 2.2);
    const i = (y * n + x) * 4;
    data[i] = data[i + 1] = data[i + 2] = 255; data[i + 3] = Math.round(a * 255);
  }
  const t = new THREE.DataTexture(data, n, n, THREE.RGBAFormat);
  t.magFilter = t.minFilter = THREE.LinearFilter;
  t.needsUpdate = true;
  _glowTex = t;
  return t;
}
export function glow(color: THREE.ColorRepresentation, size: number, intensity = 1): THREE.Sprite {
  const m = new THREE.SpriteMaterial({
    map: glowTexture(), color: new THREE.Color(color).multiplyScalar(intensity),
    blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, fog: false,
  });
  const s = new THREE.Sprite(m);
  s.scale.setScalar(size);
  s.userData.baseColor = new THREE.Color(color);
  return s;
}
export function setGlow(s: THREE.Sprite, intensity: number, size?: number) {
  (s.material as THREE.SpriteMaterial).color.copy(s.userData.baseColor).multiplyScalar(intensity);
  if (size !== undefined) s.scale.setScalar(size);
  s.visible = intensity > 0.001;
}

// ---- small scene-graph helpers ----
const _geoCache = new Map<string, THREE.BufferGeometry>();
export function sphereGeo(w = 24, h = 16) {
  const k = `s${w}_${h}`;
  if (!_geoCache.has(k)) _geoCache.set(k, new THREE.SphereGeometry(1, w, h));
  return _geoCache.get(k)!;
}
export function capsuleGeo(radius: number, length: number) {
  const k = `c${radius}_${length}`;
  if (!_geoCache.has(k)) _geoCache.set(k, new THREE.CapsuleGeometry(radius, length, 8, 16));
  return _geoCache.get(k)!;
}
export function part(
  parent: THREE.Object3D, geo: THREE.BufferGeometry, mat: THREE.Material,
  pos: [number, number, number] = [0, 0, 0], scale: [number, number, number] | number = 1,
  rot: [number, number, number] = [0, 0, 0],
): THREE.Mesh {
  const m = new THREE.Mesh(geo, mat);
  m.position.set(...pos);
  if (typeof scale === "number") m.scale.setScalar(scale); else m.scale.set(...scale);
  m.rotation.set(...rot);
  parent.add(m);
  return m;
}
export function group(parent: THREE.Object3D, pos: [number, number, number] = [0, 0, 0], rot: [number, number, number] = [0, 0, 0]): THREE.Group {
  const g = new THREE.Group();
  g.position.set(...pos); g.rotation.set(...rot);
  parent.add(g);
  return g;
}
