import * as THREE from "three";

/**
 * The last image: the night sky, and then the sky as the inside of a shell. Stars and the Milky Way on a dome,
 * with a network of hairline cracks that light up across it, spreading out from overhead.
 */
export class Shell {
  scene = new THREE.Scene();
  u = { uTime: { value: 0 }, uCrack: { value: 0 }, uShell: { value: 0 }, uDim: { value: 1 } };
  constructor() {
    const dome = new THREE.Mesh(new THREE.SphereGeometry(500, 64, 48), new THREE.ShaderMaterial({
      uniforms: this.u, side: THREE.BackSide, depthWrite: false,
      vertexShader: /* glsl */ `varying vec3 vD; void main(){ vD = position; gl_Position = (projectionMatrix * viewMatrix * vec4(position + cameraPosition, 1.0)).xyww; }`,
      fragmentShader: /* glsl */ `
        uniform float uTime, uCrack, uShell, uDim; varying vec3 vD;
        float h13(vec3 p){ p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
        vec3 h33(vec3 p){ p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy + p.yxx) * p.zyx); }
        float vn(vec3 p){ vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
          return mix(mix(mix(h13(i), h13(i + vec3(1,0,0)), f.x), mix(h13(i + vec3(0,1,0)), h13(i + vec3(1,1,0)), f.x), f.y),
                     mix(mix(h13(i + vec3(0,0,1)), h13(i + vec3(1,0,1)), f.x), mix(h13(i + vec3(0,1,1)), h13(i + vec3(1,1,1)), f.x), f.y), f.z); }
        float fbm(vec3 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 5; i++){ s += a * vn(p); p = p * 2.02 + 7.1; a *= 0.5; } return s; }
        // distance to the nearest cell wall of a 3D Voronoi pattern: the crack network
        float edge(vec3 p){ vec3 i = floor(p), f = fract(p); float d1 = 8.0, d2 = 8.0;
          for (int z = -1; z <= 1; z++) for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
            vec3 g = vec3(float(x), float(y), float(z)); vec3 r = g + h33(i + g) - f; float d = dot(r, r);
            if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d; }
          return sqrt(d2) - sqrt(d1); }
        float stars(vec3 d, float sc, float th){ vec3 p = d * sc; vec3 i = floor(p); float h = h13(i);
          if (h < th) return 0.0; vec3 c = i + 0.5 + (h33(i) - 0.5) * 0.7; float r = length(p - c);
          float tw = 0.7 + 0.3 * sin(uTime * (1.5 + h * 5.0) + h * 40.0);
          return smoothstep(0.32, 0.0, r) * (h - th) / (1.0 - th) * tw; }
        void main(){
          vec3 d = normalize(vD);
          vec3 c = mix(vec3(0.004, 0.006, 0.016), vec3(0.012, 0.02, 0.045), smoothstep(-0.2, 0.6, d.y));
          // the Milky Way, a lumpy band across the dome
          vec3 n = normalize(vec3(0.55, 0.35, 0.76));
          float band = exp(-pow(dot(d, n) / 0.13, 2.0));
          float dust = fbm(d * 6.0), lanes = smoothstep(0.45, 0.7, fbm(d * 11.0 + 3.0));
          c += vec3(0.11, 0.10, 0.14) * band * smoothstep(0.35, 0.8, dust) * (1.0 - lanes * 0.8) * 0.9;
          c += vec3(0.85, 0.9, 1.0) * (stars(d, 160.0, 0.988) * 2.2 + stars(d, 320.0, 0.975) * 1.2 + stars(d, 640.0, 0.95) * (0.3 + band) * 0.8);
          // the shell: a faint warm speckle, then cracks of light spreading out from overhead
          float speck = fbm(d * 40.0);
          c += vec3(0.025, 0.018, 0.01) * uShell * smoothstep(0.55, 0.8, speck);
          // fracture lines radiating from the zenith, each wandering as it runs, with fine branches beside them
          float ang = acos(clamp(d.y, -1.0, 1.0)), phi = atan(d.z, d.x);
          float lines = 0.0, near = 0.0;
          for (int i = 0; i < 7; i++) {
            float fi = float(i);
            float len = (0.9 + 1.3 * h13(vec3(fi, 3.0, 7.0))) * uCrack;
            float ph = fi * 0.8976 + (h13(vec3(fi, 1.0, 2.0)) - 0.5) * 0.7 + (fbm(vec3(ang * 3.0, fi * 3.1, 0.5)) - 0.5) * 1.1;
            float dist = abs(atan(sin(phi - ph), cos(phi - ph))) * sin(ang);
            float on = smoothstep(len, len - 0.25, ang) * smoothstep(0.0, 0.05, ang);
            lines += smoothstep(0.0035, 0.0, dist) * on * (0.6 + 0.4 * fbm(d * 30.0 + fi));
            near = max(near, smoothstep(0.09, 0.0, dist) * on);
          }
          float e2 = edge(d * 16.0 + 5.3);
          float branch = smoothstep(0.012, 0.0, e2) * near * 0.45;
          float halo = near * near * 0.05;
          c += vec3(1.0, 0.72, 0.36) * (min(lines, 1.2) * 0.75 + branch + halo) * uShell;
          gl_FragColor = vec4(c * uDim, 1.0);
        }`,
    }));
    dome.frustumCulled = false;
    this.scene.add(dome);
  }
}
