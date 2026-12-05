import * as THREE from "three";
import { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
import { RenderPass } from "three/examples/jsm/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";
import { ShaderPass } from "three/examples/jsm/postprocessing/ShaderPass.js";

/** Per-frame look controls a shot can set. Reset to defaults before every shot update. */
export type Post = {
  fade: number;        // 0 = picture, 1 = black
  flash: number;       // additive white
  exposure: number;
  bloom: number; bloomRadius: number; bloomThreshold: number;
  vignette: number;
  grain: number;
  aberration: number;  // lens fringing, grows toward the corners
  wobble: number;      // underwater refraction
  saturation: number;
  contrast: number;
  tint: [number, number, number];
  blur: number;        // radial edge softness (cheap "shallow focus")
  filmic: number;      // 1 = ACES tone curve (CG shots); 0 = leave photographic frames as they were graded
};
export const defaultPost = (): Post => ({
  fade: 0, flash: 0, exposure: 1, bloom: 0.55, bloomRadius: 0.75, bloomThreshold: 0.72,
  vignette: 0.55, grain: 0.045, aberration: 0.0018, wobble: 0, saturation: 1.05, contrast: 1.04,
  tint: [1, 1, 1], blur: 0, filmic: 1,
});

export type ShotCtx = { t: number; lt: number; dur: number; u: number; cam: THREE.PerspectiveCamera; post: Post };
export type Shot = { id: string; start: number; end: number; scene: () => THREE.Scene; update: (c: ShotCtx) => void };

const GradeShader = {
  uniforms: {
    tDiffuse: { value: null }, uTime: { value: 0 }, uFade: { value: 0 }, uFlash: { value: 0 }, uExposure: { value: 1 },
    uVignette: { value: 0.5 }, uGrain: { value: 0.04 }, uAberration: { value: 0.002 }, uWobble: { value: 0 },
    uSaturation: { value: 1 }, uContrast: { value: 1 }, uTint: { value: new THREE.Vector3(1, 1, 1) }, uBlur: { value: 0 },
    uAspect: { value: 9 / 16 }, uFilmic: { value: 1 },
  },
  vertexShader: /* glsl */ `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse; uniform float uTime, uFade, uFlash, uExposure, uVignette, uGrain, uAberration, uWobble, uSaturation, uContrast, uBlur, uAspect, uFilmic;
    uniform vec3 uTint; varying vec2 vUv;
    float h21(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p+45.32); return fract(p.x*p.y); }
    vec3 aces(vec3 x){ return clamp((x*(2.51*x+0.03))/(x*(2.43*x+0.59)+0.14), 0.0, 1.0); }
    vec3 samp(vec2 uv){
      vec2 c = uv - 0.5; float r2 = dot(c, c);
      vec2 o = c * r2 * uAberration * 14.0;
      return vec3(texture2D(tDiffuse, uv + o).r, texture2D(tDiffuse, uv).g, texture2D(tDiffuse, uv - o).b);
    }
    void main(){
      vec2 uv = vUv;
      if (uWobble > 0.0) {
        uv.x += sin(uv.y * 22.0 + uTime * 1.7) * 0.0022 * uWobble;
        uv.y += sin(uv.x * 17.0 + uTime * 1.3) * 0.0022 * uWobble;
      }
      vec3 c = samp(uv);
      if (uBlur > 0.0) {
        vec2 cc = uv - 0.5; float e = smoothstep(0.12, 0.7, length(cc * vec2(1.0, 1.0 / uAspect) * 0.62)) * uBlur;
        vec3 acc = c; float n = 1.0;
        for (int i = 0; i < 8; i++) {
          float a = float(i) * 0.785398 + 0.4;
          acc += samp(uv + vec2(cos(a), sin(a) * uAspect) * 0.006 * e); n += 1.0;
        }
        c = acc / n;
      }
      c *= uExposure * uTint;
      vec2 v = (vUv - 0.5) * vec2(1.0, 0.8);
      c *= 1.0 - uVignette * smoothstep(0.18, 0.78, length(v));
      c = mix(clamp(c, 0.0, 1.0), aces(c), uFilmic);
      float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
      c = mix(vec3(l), c, uSaturation);
      c = (c - 0.5) * uContrast + 0.5;
      c = pow(max(c, 0.0), vec3(1.0 / 2.2));
      float g = h21(vUv * vec2(1080.0, 1920.0) + fract(uTime * 7.31) * 100.0) - 0.5;
      c += g * uGrain * (1.0 - 0.6 * l);
      c = mix(c, vec3(0.0), uFade);
      c += uFlash;
      gl_FragColor = vec4(clamp(c, 0.0, 1.0), 1.0);
    }`,
};

export class Engine {
  gl: THREE.WebGLRenderer;
  composer: EffectComposer;
  renderPass: RenderPass;
  bloom: UnrealBloomPass;
  grade: ShaderPass;
  cam: THREE.PerspectiveCamera;
  shots: Shot[] = [];
  post: Post = defaultPost();

  constructor(gl: THREE.WebGLRenderer, public width: number, public height: number) {
    this.gl = gl;
    gl.toneMapping = THREE.NoToneMapping;
    gl.outputColorSpace = THREE.LinearSRGBColorSpace; // the grade pass does the display transform
    gl.setClearColor(0x000000, 1);
    const rt = new THREE.WebGLRenderTarget(width, height, { type: THREE.HalfFloatType, samples: 4 });
    this.composer = new EffectComposer(gl, rt);
    this.composer.setSize(width, height);
    this.cam = new THREE.PerspectiveCamera(40, width / height, 0.05, 2000);
    this.renderPass = new RenderPass(new THREE.Scene(), this.cam);
    this.bloom = new UnrealBloomPass(new THREE.Vector2(width / 2, height / 2), 0.6, 0.7, 0.8);
    this.grade = new ShaderPass(GradeShader);
    this.grade.uniforms.uAspect.value = width / height;
    this.composer.addPass(this.renderPass);
    this.composer.addPass(this.bloom);
    this.composer.addPass(this.grade);
  }

  shotAt(t: number): Shot {
    for (const s of this.shots) if (t >= s.start && t < s.end) return s;
    return this.shots[this.shots.length - 1];
  }

  render(t: number) {
    const shot = this.shotAt(t);
    const post = (this.post = defaultPost());
    const lt = t - shot.start, dur = shot.end - shot.start;
    shot.update({ t, lt, dur, u: lt / dur, cam: this.cam, post });
    this.renderPass.scene = shot.scene();
    this.bloom.strength = post.bloom; this.bloom.radius = post.bloomRadius; this.bloom.threshold = post.bloomThreshold;
    const g = this.grade.uniforms;
    g.uTime.value = t; g.uFade.value = post.fade; g.uFlash.value = post.flash; g.uExposure.value = post.exposure;
    g.uVignette.value = post.vignette; g.uGrain.value = post.grain; g.uAberration.value = post.aberration;
    g.uWobble.value = post.wobble; g.uSaturation.value = post.saturation; g.uContrast.value = post.contrast;
    g.uTint.value.set(...post.tint); g.uBlur.value = post.blur; g.uFilmic.value = post.filmic;
    this.composer.render();
  }
}
