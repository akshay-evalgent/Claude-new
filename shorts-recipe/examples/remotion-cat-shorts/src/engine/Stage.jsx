// The render engine shared by the cat shorts.
// A Remotion composition draws one React Three Fiber <Canvas>. Each output frame is rendered on demand (frameloop "never"):
//  - the shot that owns the frame is mounted (its scene is plain R3F/JSX plus imperative three.js objects),
//  - the Driver advances R3F several times inside the frame's shutter (camera, animation and post-processing run each time)
//    and averages the results into a 2D canvas: real motion blur, with more sub-frames when the camera moves fast,
//  - labels and HUDs are HTML on top (crisp text), projected from the same camera function the shot uses.
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { EffectComposer, DepthOfField, Bloom, ToneMapping, Vignette, Noise, ChromaticAberration, BrightnessContrast, HueSaturation } from '@react-three/postprocessing';
import { ToneMappingMode, BlendFunction, Effect } from 'postprocessing';
import { AbsoluteFill, useCurrentFrame, useVideoConfig, delayRender, continueRender, staticFile, getInputProps } from 'remotion';
import { useEffect, useLayoutEffect, useRef, useState, useMemo } from 'react';
import * as THREE from 'three';

export const clock = { t: 0, frame: 0, focus: 100, range: 30, bokeh: 3, look: {} };
// per-frame work inside a shot (runs once per sub-frame, before the render)
export const useTick = (fn, prio = 0) => useFrame(() => fn(clock.t), prio);

// ------------------------------------------------------------------ assets: loaded once per browser tab
const cache = new Map();
export function useAssets(key, load) {
  const [A, setA] = useState(() => cache.get(key)?.value ?? null);
  const [h] = useState(() => (A ? null : delayRender('assets ' + key, { timeoutInMilliseconds: 900000 })));
  useEffect(() => {
    if (A) return;
    let e = cache.get(key); if (!e) { e = { p: load() }; cache.set(key, e); }
    e.p.then((v) => { e.value = v; setA(v); continueRender(h); }).catch((err) => { console.error('asset load failed', err?.stack || err); throw err; });
  }, []);
  return A;
}
let fontP = null;
export function useFonts() {
  const [ok, setOk] = useState(false);
  const [h] = useState(() => delayRender('fonts'));
  useEffect(() => {
    fontP ||= Promise.all([
      new FontFace('Nunito', `url(${staticFile('fonts/Nunito-ExtraBold.ttf')})`).load(),
    ]).then((fs) => fs.forEach((f) => document.fonts.add(f)));
    fontP.then(() => { setOk(true); continueRender(h); });
  }, []);
  return ok;
}

// ------------------------------------------------------------------ camera
// a shot's cam(u, t) returns { pos, target, fov, roll, focus, range, bokeh }
const _cam = new THREE.PerspectiveCamera();
export function camAt(shot, t, aspect) {
  const c = shot.cam(t - shot.t0, t);
  _cam.aspect = aspect; _cam.fov = c.fov ?? 40; _cam.near = c.near ?? 1; _cam.far = c.far ?? 8000; _cam.updateProjectionMatrix();
  _cam.position.copy(c.pos); _cam.up.set(0, 1, 0); _cam.lookAt(c.target); if (c.roll) _cam.rotateZ(c.roll); _cam.updateMatrixWorld(true);
  return { cam: _cam, c };
}
function ShotCam({ shot }) {
  const { camera, size } = useThree();
  useFrame(() => {
    const { cam, c } = camAt(shot, clock.t, size.width / size.height);
    camera.fov = cam.fov; camera.near = cam.near; camera.far = cam.far; camera.aspect = cam.aspect; camera.updateProjectionMatrix();
    camera.position.copy(cam.position); camera.quaternion.copy(cam.quaternion); camera.updateMatrixWorld(true);
    clock.focus = c.focus ?? c.pos.distanceTo(c.target); clock.range = c.range ?? clock.focus * 0.35; clock.bokeh = c.bokeh ?? 3;
  }, -10);
  return null;
}
// how many sub-frames this frame needs: project points around the focus at both ends of the shutter and measure the drift
const _p = new THREE.Vector3();
export function samplesFor(shot, t, fps, W, H) {
  const sh = (shot.shutter ?? 0.5) / fps, aspect = W / H;
  const a = camAt(shot, Math.max(shot.t0, t - sh / 2), aspect); const ca = a.cam.clone(); const foc = a.c.focus ?? a.c.pos.distanceTo(a.c.target);
  const b = camAt(shot, Math.min(shot.t1 - 1e-4, t + sh / 2), aspect).cam;
  let px = 0;
  for (const [x, y] of [[0, 0], [-0.8, -0.8], [0.8, -0.8], [-0.8, 0.8], [0.8, 0.8]]) {
    _p.set(x, y, 0.5).unproject(ca).sub(ca.position).normalize().multiplyScalar(foc).add(ca.position);
    const pa = _p.clone().project(ca), pb = _p.clone().project(b);
    px = Math.max(px, Math.hypot((pa.x - pb.x) * W / 2, (pa.y - pb.y) * H / 2));
  }
  const need = Math.ceil(px / 7);
  return Math.max(shot.minSamples ?? 2, Math.min(shot.maxSamples ?? 7, need));
}

// ------------------------------------------------------------------ the Driver: render N sub-frames and average them
function Driver({ frame, fps, n, shutter, acc, onDone, post }) {
  const { advance, gl } = useThree();
  useEffect(() => {
    let tries = 0, dead = false;
    // the post-processing composer is built in an effect and attached on the next React pass: wait for it before drawing
    const ready = () => !post || (clock.composer && clock.composer.passes.length > 1);
    const run = () => {
      if (dead) return;
      if (!ready() && tries++ < 300) { requestAnimationFrame(run); return; }
      const ctx = acc.current.getContext('2d');
      const t0 = frame / fps, sh = shutter / fps;
      for (let k = 0; k < n; k++) {
        clock.t = n > 1 ? t0 + (k / (n - 1) - 0.5) * sh : t0; clock.frame = frame;
        advance(performance.now());
        ctx.globalAlpha = 1 / (k + 1); ctx.drawImage(gl.domElement, 0, 0);
      }
      ctx.globalAlpha = 1; clock.t = t0;
      if (tries > 0) console.log('INFO waited', tries, 'passes for the composer at frame', frame);
      onDone();
    };
    run();
    return () => { dead = true; };
  }, [frame]);
  return null;
}
function SizeFix({ w, h }) {
  const { gl, setSize, setDpr } = useThree();
  useLayoutEffect(() => { setDpr(1); setSize(w, h); }, [w, h]);
  return null;
}
// post: depth of field (focus from the shot's camera), bloom, ACES tone mapping, vignette, grain
// exposure as an effect (the renderer runs without tone mapping, so its own exposure setting does nothing)
class ExposureEffect extends Effect {
  constructor() { super('Exposure', 'uniform float k; void mainImage(const in vec4 inputColor, const in vec2 uv, out vec4 outputColor) { outputColor = vec4(inputColor.rgb * k, inputColor.a); }', { uniforms: new Map([['k', new THREE.Uniform(1)]]) }); }
}
function Post({ look }) {
  const ex = useMemo(() => new ExposureEffect(), []); ex.uniforms.get('k').value = look.exposure ?? 1;
  const dof = useRef();
  const comp = useRef();
  // look.farDof: blur only what lies beyond the focus. The near-field pass of this DoF effect leaves black holes under the
  // software GL renderer when something sits in front of the focus, so for shots with a foreground it is switched off.
  useFrame(() => { clock.composer = comp.current; const e = dof.current; if (!e) return;
    if (look.farDof && !e.userData?.far) { e.userData = { far: true }; e.setFragmentShader(e.fragmentShader.replace('result=mix(result,colorNear,cocNearFar.x);', '')
      // where every far-field weight is zero the bokeh pass divides 0 by 0; that NaN turns the pixel (and its blur) black
      .replace('vec4 result=inputColor', 'if(any(isnan(colorFar))||any(isinf(colorFar))||!(colorFar.r>=0.0&&colorFar.g>=0.0&&colorFar.b>=0.0&&colorFar.a>=0.0)){colorFar=vec4(0.0);}vec4 result=inputColor'));  }
    e.cocMaterial.focusDistance = clock.focus; e.cocMaterial.focusRange = clock.range; e.bokehScale = clock.bokeh; }, 0);
  useEffect(() => { const id = setInterval(() => { clock.composer = comp.current; }, 16); return () => { clearInterval(id); clock.composer = null; }; }, []);
  const only = getInputProps().fx; const on = (k) => !only || only.includes(k);
  return (
    <EffectComposer ref={comp} multisampling={look.msaa ?? 4} enableNormalPass={false}>
      {(look.exposure ?? 1) !== 1 ? <primitive object={ex} /> : <></>}
      {on('dof') ? <DepthOfField ref={dof} focusDistance={100} focusRange={30} bokehScale={3} resolutionScale={0.75} /> : <></>}
      {on('bloom') ? <Bloom intensity={look.bloom ?? 0.35} luminanceThreshold={look.bloomThreshold ?? 0.9} luminanceSmoothing={0.2} mipmapBlur /> : <></>}
      {on('ca') ? <ChromaticAberration offset={new THREE.Vector2(0.0006, 0.0004)} radialModulation modulationOffset={0.3} /> : <></>}
      {on('tone') ? <ToneMapping mode={ToneMappingMode.ACES_FILMIC} /> : <></>}
      {on('hue') ? <HueSaturation saturation={look.sat ?? 0.04} /> : <></>}
      {on('bc') ? <BrightnessContrast contrast={look.contrast ?? 0.06} /> : <></>}
      {on('vig') ? <Vignette offset={0.32} darkness={look.vignette ?? 0.42} /> : <></>}
      {/* soft-light grain takes a square root of the colour: where contrast has pushed a dark channel below zero that is NaN and the
          pixel turns black (dark blue denim). Overlay grain has no square root; the newer shorts (farDof) use it. */}
      {on('noise') ? <Noise premultiply blendFunction={look.farDof ? BlendFunction.OVERLAY : BlendFunction.SOFT_LIGHT} opacity={look.grain ?? 0.22} /> : <></>}
    </EffectComposer>
  );
}

// ------------------------------------------------------------------ a short
// shots: [{ id, t0, t1, Scene, cam, shutter?, minSamples?, maxSamples?, Overlay?, exposure? }]
export function makeShort({ key, shots, load, look = {}, Overlay }) {
  return function Short() {
    const frame = useCurrentFrame(); const { fps, width, height } = useVideoConfig();
    const A = useAssets(key, load); const fontsOk = useFonts();
    const acc = useRef(null); const hold = useRef(null);
    const t = frame / fps;
    const shot = shots.find((s) => t >= s.t0 && t < s.t1) ?? shots[shots.length - 1];
    useLayoutEffect(() => { hold.current = delayRender('frame ' + frame, { timeoutInMilliseconds: 900000 }); }, [frame]);
    const done = () => { if (hold.current !== null) { const h = hold.current; hold.current = null; continueRender(h); } };
    const n = useMemo(() => samplesFor(shot, t, fps, width, height), [frame]);
    const exposure = shot.exposure ?? look.exposure ?? 1;
    return (
      <AbsoluteFill style={{ background: '#000' }}>
        {A && fontsOk && (
          <Canvas frameloop="never" dpr={1} shadows="percentage" style={{ position: 'absolute', width, height }}
            gl={{ antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance', toneMapping: THREE.NoToneMapping, toneMappingExposure: exposure }}
            camera={{ fov: 40, near: 1, far: 8000 }}>
            <SizeFix w={width} h={height} />
            <shot.Scene key={shot.id} A={A} shot={shot} />
            <ShotCam shot={shot} />
            {!getInputProps().noPost && <Post look={{ ...look, ...(shot.look || {}), exposure: shot.exposure ?? look.exposure }} />}
            <Driver frame={frame} fps={fps} n={n} shutter={shot.shutter ?? 0.5} acc={acc} onDone={done} post={!getInputProps().noPost} />
          </Canvas>
        )}
        <canvas ref={acc} width={width} height={height} style={{ position: 'absolute', left: 0, top: 0, width, height }} />
        {A && fontsOk && shot.Overlay && <shot.Overlay u={t - shot.t0} t={t} shot={shot} A={A} />}
        {A && fontsOk && Overlay && <Overlay t={t} frame={frame} shot={shot} />}
      </AbsoluteFill>
    );
  };
}
