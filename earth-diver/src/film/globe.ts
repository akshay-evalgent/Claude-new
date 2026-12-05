import * as THREE from "three";
import { NOISE_GLSL, glow, setGlow } from "./rig";
import { cs, ce, shot } from "../cut";
import { kf, smooth, smoother, ss, sat, easeOut } from "./math";

/** Where the story is told. lat/lon in degrees. */
export const SITES = [
  { id: "siberia", label: "SIBERIA", sub: "Buryat", lat: 53, lon: 107, cue: "map1" },
  { id: "india", label: "INDIA", sub: "Birhor", lat: 23.5, lon: 85.5, cue: "map2" },
  { id: "romania", label: "ROMANIA", sub: "Carpathians", lat: 46, lon: 25, cue: "map3" },
  { id: "america", label: "NORTH AMERICA", sub: "Haudenosaunee · Anishinaabe · Cherokee", lat: 43, lon: -78, cue: "map4" },
];
/** matches THREE.SphereGeometry's UV layout, so textures line up */
export function llToVec(lat: number, lon: number, r = 1, out = new THREE.Vector3()) {
  const phi = ((lon + 180) / 360) * Math.PI * 2, theta = ((90 - lat) / 180) * Math.PI;
  return out.set(-Math.cos(phi) * Math.sin(theta) * r, Math.cos(theta) * r, Math.sin(phi) * Math.sin(theta) * r);
}
/** when each beacon lights: just as the place is named */
export const siteOn = (i: number) => ce(SITES[i].cue) - 0.5;

/** The globe camera as a pure function of time, shared by the 3D shot and the HTML labels. */
export function globeView(t: number) {
  const g = shot("globe");
  const a = g.start, s1 = siteOn(0), s2 = siteOn(1), s3 = siteOn(2), s4 = siteOn(3), p = cs("map5"), e = g.end;
  const lat = kf(t, [[a, 62], [s1 - 0.1, 50], [s2 - 0.05, 27], [s3 - 0.05, 44], [s4 - 0.05, 42], [p + 0.3, 40], [e, 28]], smoother);
  const lon = kf(t, [[a, 150], [s1 - 0.1, 104], [s2 - 0.05, 88], [s3 - 0.05, 30], [s4 - 0.05, -84], [p + 0.3, -100], [e, -150]], smoother);
  const dist = kf(t, [[a, 5.2], [s1 - 0.1, 2.9], [s2 - 0.05, 2.75], [s3 - 0.05, 2.75], [s4 - 0.05, 3.0], [p + 0.2, 3.3], [e, 7.4]], smoother);
  const pos = llToVec(lat, lon, dist);
  // look slightly above centre so the globe sits low in the vertical frame, leaving sky for the title-safe area
  const target = new THREE.Vector3(0, kf(t, [[a, 0.3], [s1, 0.12], [p, 0.1], [e, 0.25]], smooth), 0);
  return { pos, target, fov: 30 };
}

export class Globe {
  scene = new THREE.Scene();
  u: Record<string, { value: any }>;
  beacons: { glow: THREE.Sprite; rings: THREE.Mesh[]; beam: THREE.Mesh; pos: THREE.Vector3 }[] = [];
  arcs: THREE.Mesh[] = [];
  stars: THREE.Points;
  constructor(tex: { day: THREE.Texture; night: THREE.Texture; water: THREE.Texture; topo: THREE.Texture }) {
    const sitesV = SITES.map((s) => llToVec(s.lat, s.lon));
    this.u = {
      tDay: { value: tex.day }, tNight: { value: tex.night }, tWater: { value: tex.water }, tTopo: { value: tex.topo },
      uSun: { value: new THREE.Vector3(1, 0.3, 0.5).normalize() }, uTime: { value: 0 },
      uSites: { value: sitesV }, uOn: { value: [0, 0, 0, 0] },
    };
    const earth = new THREE.Mesh(new THREE.SphereGeometry(1, 128, 96), new THREE.ShaderMaterial({
      uniforms: this.u,
      vertexShader: /* glsl */ `varying vec2 vUv; varying vec3 vN; varying vec3 vW;
        void main(){ vUv = uv; vN = normalize(mat3(modelMatrix) * normal); vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: /* glsl */ `
        uniform sampler2D tDay, tNight, tWater, tTopo; uniform vec3 uSun; uniform float uTime; uniform vec3 uSites[4]; uniform float uOn[4];
        varying vec2 vUv; varying vec3 vN; varying vec3 vW;
        ${NOISE_GLSL}
        void main(){
          vec3 N = normalize(vN); vec3 V = normalize(cameraPosition - vW);
          // relief from the elevation map
          vec2 px = vec2(1.0 / 2048.0, 1.0 / 1024.0);
          float hx = texture2D(tTopo, vUv + vec2(px.x, 0.0)).r - texture2D(tTopo, vUv - vec2(px.x, 0.0)).r;
          float hy = texture2D(tTopo, vUv + vec2(0.0, px.y)).r - texture2D(tTopo, vUv - vec2(0.0, px.y)).r;
          vec3 T = normalize(cross(vec3(0.0, 1.0, 0.0), N)); vec3 B = cross(N, T);
          vec3 Nb = normalize(N - (T * hx + B * hy) * 2.2);
          float ndl = dot(Nb, uSun); float ndlS = dot(N, uSun);
          vec3 day = texture2D(tDay, vUv).rgb; vec3 night = texture2D(tNight, vUv).rgb; float water = texture2D(tWater, vUv).r;
          float dayAmt = smoothstep(-0.12, 0.32, ndlS);
          vec3 c = day * (max(ndl, 0.0) * 1.35 + 0.035) * dayAmt + day * 0.02;
          // ocean glint
          vec3 H = normalize(uSun + V);
          // (a tight hot spot and a faint skirt: one broad lobe reads as a white blob on the open Pacific)
          float gl = max(dot(N, H), 0.0);
          c += vec3(1.0, 0.93, 0.82) * (pow(gl, 700.0) * 0.3 + pow(gl, 60.0) * 0.04) * water * dayAmt;
          // cloud deck
          vec3 q = N * 3.2 + vec3(uTime * 0.012, 0.0, uTime * 0.006);
          float cl = smoothstep(0.66, 0.92, fbm3(q) * 0.9 + fbm3(q * 3.1) * 0.35);
          c = mix(c, vec3(1.0) * (max(ndlS, 0.0) * 1.1 + 0.03), cl * 0.42);
          // the night side is alive with light
          c += night * vec3(1.0, 0.78, 0.5) * smoothstep(0.12, -0.2, ndlS) * 1.5 * (1.0 - cl * 0.7);
          // where the story is told, the ground itself glows
          for (int i = 0; i < 4; i++) {
            float d = acos(clamp(dot(N, uSites[i]), -1.0, 1.0));
            c += vec3(1.0, 0.62, 0.2) * exp(-d * d / 0.0035) * uOn[i] * 0.55 * (1.0 - water * 0.6);
          }
          // air
          float fr = pow(1.0 - max(dot(N, V), 0.0), 2.6);
          c += vec3(0.25, 0.52, 1.0) * fr * (0.12 + 0.88 * smoothstep(-0.3, 0.5, ndlS)) * 0.9;
          gl_FragColor = vec4(c, 1.0);
        }`,
    }));
    this.scene.add(earth);
    const atmo = new THREE.Mesh(new THREE.SphereGeometry(1.06, 96, 64), new THREE.ShaderMaterial({
      uniforms: this.u, side: THREE.BackSide, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false,
      vertexShader: /* glsl */ `varying vec3 vN; varying vec3 vW; void main(){ vN = normalize(mat3(modelMatrix) * normal); vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: /* glsl */ `uniform vec3 uSun; varying vec3 vN; varying vec3 vW;
        void main(){ vec3 V = normalize(cameraPosition - vW); float f = pow(max(dot(-normalize(vN), V), 0.0), 3.0);
          float lit = 0.15 + 0.85 * smoothstep(-0.5, 0.6, dot(normalize(vW), uSun));
          gl_FragColor = vec4(vec3(0.22, 0.5, 1.0) * f * lit * 1.5, 1.0); }`,
    }));
    this.scene.add(atmo);
    // star field
    const n = 2600, pos = new Float32Array(n * 3), sd = new Float32Array(n);
    let s = 99; const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
    for (let i = 0; i < n; i++) {
      const z = rnd() * 2 - 1, a = rnd() * Math.PI * 2, r = Math.sqrt(1 - z * z);
      pos.set([r * Math.cos(a) * 400, z * 400, r * Math.sin(a) * 400], i * 3); sd[i] = rnd();
    }
    const sg = new THREE.BufferGeometry(); sg.setAttribute("position", new THREE.BufferAttribute(pos, 3)); sg.setAttribute("aS", new THREE.BufferAttribute(sd, 1));
    this.stars = new THREE.Points(sg, new THREE.ShaderMaterial({
      uniforms: { uTime: this.u.uTime }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: /* glsl */ `attribute float aS; uniform float uTime; varying float vA;
        void main(){ vA = (0.25 + 0.75 * aS * aS) * (0.75 + 0.25 * sin(uTime * (1.0 + aS * 4.0) + aS * 50.0)); gl_PointSize = 1.5 + aS * aS * 3.5; gl_Position = projectionMatrix * viewMatrix * vec4(position + cameraPosition, 1.0); }`,
      fragmentShader: /* glsl */ `varying float vA; void main(){ float d = length(gl_PointCoord - 0.5); gl_FragColor = vec4(vec3(0.85, 0.92, 1.0) * smoothstep(0.5, 0.0, d) * vA, 1.0); }`,
    }));
    this.stars.frustumCulled = false;
    this.scene.add(this.stars);
    // beacons
    const ringGeo = new THREE.RingGeometry(0.92, 1.0, 64);
    const beamGeo = new THREE.CylinderGeometry(0.0035, 0.0008, 1, 8, 1, true); beamGeo.translate(0, 0.5, 0);
    for (const v of sitesV) {
      const g = glow(0xffb35a, 0.3, 0); g.position.copy(v).multiplyScalar(1.012);
      const rings = [0, 1].map(() => {
        const m = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({ color: 0xffc27a, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
        m.position.copy(v).multiplyScalar(1.006); m.lookAt(v.clone().multiplyScalar(2)); this.scene.add(m); return m;
      });
      const beam = new THREE.Mesh(beamGeo, new THREE.MeshBasicMaterial({ color: 0xffd9a0, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
      beam.position.copy(v); beam.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), v.clone().normalize());
      this.scene.add(g, beam);
      this.beacons.push({ glow: g, rings, beam, pos: v });
    }
    // threads of migration out of North Asia
    const paths: [number, number][][] = [
      [[53, 107], [40, 97], [23.5, 85.5]],
      [[53, 107], [55, 70], [50, 45], [46, 25]],
      [[53, 107], [62, 140], [66, 172], [64, -160], [56, -125], [48, -98], [43, -78]],
    ];
    for (const path of paths) {
      const pts: THREE.Vector3[] = [];
      const ctrl = path.map(([la, lo]) => llToVec(la, lo));
      const curve = new THREE.CatmullRomCurve3(ctrl, false, "centripetal");
      for (let i = 0; i <= 120; i++) {
        const k = i / 120;
        pts.push(curve.getPoint(k).normalize().multiplyScalar(1.012 + Math.sin(Math.PI * k) * 0.035 * Math.min(1, path.length / 3)));
      }
      const tube = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 240, 0.0042, 6, false), new THREE.ShaderMaterial({
        uniforms: { uP: { value: 0 }, uTime: this.u.uTime }, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false,
        vertexShader: /* glsl */ `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
        fragmentShader: /* glsl */ `uniform float uP, uTime; varying vec2 vUv;
          void main(){ if (vUv.x > uP) discard;
            float head = smoothstep(0.08, 0.0, uP - vUv.x) * step(uP, 0.999);
            float run = 0.5 + 0.5 * sin(vUv.x * 60.0 - uTime * 5.0);
            gl_FragColor = vec4(vec3(1.0, 0.72, 0.36) * (0.5 + 0.35 * run + head * 2.5), 1.0); }`,
      }));
      this.arcs.push(tube); this.scene.add(tube);
    }
  }
  update(t: number, cam: THREE.PerspectiveCamera) {
    const v = globeView(t);
    cam.position.copy(v.pos); cam.up.set(0, 1, 0); cam.lookAt(v.target); cam.fov = v.fov; cam.near = 0.05; cam.far = 2000;
    cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
    this.u.uTime.value = t;
    // the sun rides off the camera's shoulder, so the terminator is always in frame
    const right = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), v.pos).normalize();
    this.u.uSun.value.copy(v.pos).normalize().multiplyScalar(0.42).addScaledVector(right, -0.85).add(new THREE.Vector3(0, 0.3, 0)).normalize();
    this.beacons.forEach((b, i) => {
      const age = t - siteOn(i);
      const on = sat(age / 0.35);
      // a site only glows while the camera is over it
      const facing = ss(b.pos.clone().normalize().dot(cam.position.clone().normalize()), 0.55, 0.85);
      this.u.uOn.value[i] = facing * on * (0.75 + 0.25 * Math.sin(t * 3 + i));
      setGlow(b.glow, facing * on * (0.55 + 1.3 * Math.exp(-Math.max(0, age) * 3)), 0.1 + 0.14 * Math.exp(-Math.max(0, age) * 2.5));
      b.rings.forEach((r, k) => {
        const a = age - k * 0.45; const cyc = a > 0 ? (a % 2.2) / 2.2 : -1;
        r.visible = cyc >= 0;
        if (cyc >= 0) { r.scale.setScalar(0.01 + easeOut(cyc) * 0.1); (r.material as THREE.MeshBasicMaterial).opacity = (1 - cyc) * 0.9; }
      });
      b.beam.visible = on > 0 && facing > 0; b.beam.scale.set(1, 0.22 * easeOut(sat(age / 0.5)), 1);
      (b.beam.material as THREE.MeshBasicMaterial).opacity = 0.9 * on;
    });
    // the threads draw after Siberia lights: India, Romania, then across Beringia into the Americas
    (this.arcs[0].material as THREE.ShaderMaterial).uniforms.uP.value = ss(t, siteOn(0) + 0.2, siteOn(1));
    (this.arcs[1].material as THREE.ShaderMaterial).uniforms.uP.value = ss(t, siteOn(0) + 0.4, siteOn(2));
    (this.arcs[2].material as THREE.ShaderMaterial).uniforms.uP.value = smooth(sat((t - (siteOn(2) + 0.1)) / (siteOn(3) + 0.15 - siteOn(2))));
  }
}
