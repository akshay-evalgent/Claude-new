import * as THREE from "three";
import { Engine, ShotCtx } from "./engine";
import { LightRig, glow, setGlow } from "./rig";
import { Sky, Water } from "./ocean";
import { Globe } from "./globe";
import { Deep } from "./deep";
import { StillStage, defaultLook, noParticles, move, lerpMove, applyMove, Move } from "./stillstage";
import { DIRECTION } from "./direction";
import { SHOTS, shot, cs, ce, DURATION } from "../cut";
import { aim, v3, ss, sat, smooth, smoother, easeOut, easeIn, easeInOut, drift, mix, kf } from "./math";

export type Assets = {
  stills: Map<string, { img: THREE.Texture; aux: THREE.Texture }>;
  earth: { day: THREE.Texture; night: THREE.Texture; water: THREE.Texture; topo: THREE.Texture };
  /** shots that have a motion clip → frame count; the driver keeps clipFrame on the frame being rendered */
  clips: Record<string, number>;
  clipFrame: { id: string; k: number; img: THREE.Texture; aux: THREE.Texture } | null;
};

export function buildFilm(gl: THREE.WebGLRenderer, w: number, h: number, assets: Assets): Engine {
  const eng = new Engine(gl, w, h);

  // ── the procedural ocean: used wherever the script calls for nothing but water ──
  const sea = new THREE.Scene();
  const rig = new LightRig();
  const sky = new Sky();
  const water = new Water(rig, sky);
  const under = glow(0xffb35a, 6, 0); under.position.set(0, -0.4, 0);
  (under.material as THREE.SpriteMaterial).depthTest = false;
  sea.add(sky.mesh, water.mesh, under);
  const night = (t: number) => {
    rig.u.uTime.value = t; sky.u.uTime.value = t;
    sky.u.uZenith.value.set(0x010206); sky.u.uHorizon.value.set(0x07111f); sky.u.uSkyCurve.value = 0.5;
    sky.u.uMoonDir.value.set(-0.04, 0.17, -1).normalize(); sky.u.uMoonColor.value.setRGB(0.36, 0.42, 0.52); sky.u.uMoonSize.value = 0.0001;
    sky.u.uSunColor.value.setRGB(0, 0, 0); sky.u.uStars.value = 1; sky.u.uClouds.value = 0.25;
    water.u.uDeep.value.set(0x00020a); water.u.uScatter.value.set(0x04202a); water.u.uSwell.value = 1; water.u.uChop.value = 1;
    water.u.uGlitter.value = 0.7; water.u.uWaterFog.value = 0.009; water.u.uShoreR.value = 0;
    water.setRipples([]); rig.u.uPointColor.value.setRGB(0, 0, 0); setGlow(under, 0);
  };

  const globe = new Globe(assets.earth);
  const deep = new Deep();
  const stage = new StillStage();
  const blank = new THREE.Scene();
  const S = (id: string) => shot(id);

  // 1 ── HOOK: black, endless water. Fade up, creep forward, sink toward the surface.
  if (!assets.stills.has("hook")) eng.shots.push({ ...S("hook"), scene: () => sea, update: ({ t, lt, dur, u, cam, post }: ShotCtx) => {
    night(t);
    const y = mix(3.2, 0.75, smoother(u * 0.9));
    const pos = v3(drift(t * 0.15, 1) * 0.4, y, 30 - lt * 1.3), tgt = v3(0, y * 0.25 + mix(0.2, 1.2, ss(lt, dur - 1.6, dur)) + ss(lt, dur - 0.9, dur) * 14, pos.z - 16);
    aim(cam, pos, tgt, 34, drift(t * 0.2, 2) * 0.01);
    post.fade = Math.max(1 - ss(lt, 0.2, 2.2), ss(lt, dur - 0.3, dur) * 0.9);
    post.vignette = 0.7; post.bloom = 0.3; post.exposure = 1.0; post.grain = 0.06;
  } });

  // 2 ── GLOBE: the story's reach.
  eng.shots.push({ ...S("globe"), scene: () => globe.scene, update: ({ t, lt, dur, cam, post }: ShotCtx) => {
    globe.update(t, cam);
    post.fade = Math.max(1 - ss(lt, 0, 0.5), ss(lt, dur - 0.35, dur));
    post.flash = ss(lt, dur - 0.3, dur) * 0.0;
    post.bloom = 0.4; post.bloomThreshold = 0.85; post.vignette = 0.5; post.filmic = 1; post.exposure = 1.1; post.aberration = 0.001;
  } });

  // 3 ── the photoreal keyframes, each staged in depth
  for (const s of SHOTS.filter((x) => x.kind === "still" || assets.stills.has(x.id))) {
    const d = DIRECTION[s.id];
    const tex = assets.stills.get(s.id);
    if (!tex || !d) { eng.shots.push({ ...s, scene: () => blank, update: ({ post }) => { post.fade = 1; } }); continue; }
    const A = move(d.a), B = move(d.b);
    eng.shots.push({ ...s, scene: () => stage.scene, update: ({ t, lt, dur, u, cam, post }: ShotCtx) => {
      const e = d.ease === "in" ? easeIn(u) * 0.6 + u * 0.4 : d.ease === "io" ? easeInOut(u) : d.ease === "lin" ? u : easeOut(u) * 0.7 + u * 0.3;
      const m: Move = lerpMove(A, B, e);
      const hnd = (d.hand ?? 0.15) * 0.02;
      m.x += drift(t * 0.9, 11) * hnd; m.y += drift(t * 0.9, 12) * hnd * 0.8;
      m.pan += drift(t * 0.7, 13) * hnd * 0.25; m.tilt += drift(t * 0.7, 14) * hnd * 0.25; m.roll += drift(t * 0.5, 15) * hnd * 0.2;
      applyMove(cam, m);
      const look = { ...defaultLook(), ...d.look, ...(d.live ? d.live(u, lt, dur) : {}) };
      look.breath *= Math.sin(lt * (d.breathRate ?? 2.1) + s.start);            // amplitude in, signed swell out
      if (d.blinks) look.blink = Math.max(look.blink, ...d.blinks.map((tb) => { const x = (lt - tb) / 0.11; return x < -1 || x > 1.6 ? 0 : x < 0 ? smooth(x + 1) : 1 - smooth(x / 1.6); }));
      // a motion clip replaces the still: the footage brings its own water, breath and blinks; depth is per frame
      const cf = assets.clipFrame && assets.clipFrame.id === s.id ? assets.clipFrame : null;
      if (cf) {
        look.water = 0; look.sparkle = 0; look.skyDrift = 0; look.bob = 0; look.breath = 0; look.blink = 0; look.wobble *= 0.35;
        look.near = 1 / mix(1 / look.far, 1 / look.near, 0.7);
      }
      stage.apply(cf ? cf.img : tex.img, cf ? cf.aux : tex.aux, look, { ...noParticles(), ...d.air }, t, h);
      post.filmic = 0; post.bloom = 0.32; post.bloomThreshold = 0.82; post.vignette = 0.5; post.saturation = 1.0; post.contrast = 1.03;
      post.grain = 0.05; post.aberration = 0.0014;
      post.exposure = 1 + 0.12 * Math.exp(-lt * 9);      // a breath of exposure on each cut
      d.post?.(post, u, lt, dur);
    } });
  }

  // 4 ── THE HELD SILENCE: flat black water. Nothing. Then, from far below, the faintest warmth.
  if (!assets.stills.has("silence")) eng.shots.push({ ...S("silence"), scene: () => sea, update: ({ t, lt, dur, u, cam, post }: ShotCtx) => {
    night(t);
    water.u.uSwell.value = 0.35; water.u.uChop.value = 0.45; water.u.uGlitter.value = 0.5;
    aim(cam, v3(0, mix(1.5, 1.1, u), 12 - u * 1.2), v3(0, 0.2, -8), 32, 0);
    water.setRipples([[0, 4.5, t - 3.6 - lt, 0.6]]);
    setGlow(under, 0);
    post.fade = Math.max(1 - ss(lt, 0, 0.5), 0) * 0.85 + ss(lt, dur - 0.25, dur) * 0.6;
    post.exposure = 0.8; post.vignette = 0.9; post.saturation = 0.75; post.bloom = 0.25; post.grain = 0.07;
  } });

  // 5 ── ALL THE WAY DOWN: dawn water, then under, then down until the light is gone.
  const e2 = S("end_descent"), ec = S("end_card");
  const dive = 1.25;
  const descent = (c: ShotCtx, lt: number, total: number) => {
    const { t, cam, post } = c;
    if (lt < dive) {
      night(t);
      sky.u.uZenith.value.set(0x16294a); sky.u.uHorizon.value.set(0x8a5a30); sky.u.uSkyCurve.value = 0.6; sky.u.uStars.value = 0.05;
      sky.u.uSunDir.value.set(0, 0.07, -1).normalize(); sky.u.uSunColor.value.setRGB(0.42, 0.24, 0.1); sky.u.uMoonColor.value.setRGB(0, 0, 0);
      sky.u.uClouds.value = 0.5; sky.u.uCloudColor.value.setRGB(0.35, 0.18, 0.12);
      water.u.uDeep.value.set(0x041420); water.u.uScatter.value.set(0x1b5a66); water.u.uGlitter.value = 1.0; water.u.uWaterFog.value = 0.012;
      const y = mix(1.5, 0.12, easeIn(lt / dive));
      aim(cam, v3(0, y, 6), v3(0, y * 0.6 + 0.4, -10), 36, 0);
      post.fade = Math.max(1 - ss(lt, 0, 0.3), 0); post.bloom = 0.35; post.exposure = 0.9; post.vignette = 0.5;
      post.flash = ss(lt, dive - 0.12, dive) * 0.18;
      return sea;
    }
    const k = (lt - dive) / (total - dive);
    deep.u.uTime.value = t; deep.u.uDepth.value = sat(k * 0.95); deep.u.uRays.value = 1; deep.u.uWarm.value = 1 - sat(k * 2.2);
    const y = -0.5 - easeInOut(k) * 26;
    aim(cam, v3(0, y, 0), v3(drift(t * 0.2, 5) * 0.6, y + mix(3.0, -6, smooth(k * 1.3)), -6), 44, drift(t * 0.25, 6) * 0.03);
    post.wobble = 1 - k; post.vignette = 0.6 + 0.5 * k; post.bloom = 0.5; post.exposure = 1.0; post.flash = Math.max(0, 0.18 - (lt - dive) * 1.2);
    post.fade = ss(lt, total - 1.6, total - 0.2);
    return deep.scene;
  };
  let endScene: THREE.Scene = sea;
  const total = ec.start + 1.0 - e2.start;
  eng.shots.push({ ...e2, scene: () => endScene, update: (c: ShotCtx) => { endScene = descent(c, c.lt, total); } });
  eng.shots.push({ ...ec, end: DURATION + 1, scene: () => endScene, update: (c: ShotCtx) => {
    const lt = c.t - e2.start;
    if (lt < total) endScene = descent(c, lt, total); else { endScene = blank; c.post.fade = 1; }
  } });

  eng.shots.sort((a, b) => a.start - b.start);
  return eng;
}
