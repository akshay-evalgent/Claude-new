import * as THREE from "three";
import { Engine, ShotCtx } from "./engine";
import { Globe } from "./globe";
import { StillStage, defaultLook, noParticles, move, lerpMove, applyMove, Move } from "./stillstage";
import { DIRECTION } from "./direction";
import { SHOTS, shot, cs, ce, DURATION, pic, lightning } from "../cut";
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

  const globe = new Globe(assets.earth);
  const stage = new StillStage();
  const blank = new THREE.Scene();
  const S = (id: string) => shot(id);

  // 2 ── GLOBE: the story's reach.
  eng.shots.push({ ...S("globe"), scene: () => globe.scene, update: ({ t, lt, dur, cam, post }: ShotCtx) => {
    globe.update(t, cam);
    post.fade = Math.max(1 - ss(lt, 0, 0.5), ss(lt, dur - 0.35, dur));
    post.flash = ss(lt, dur - 0.3, dur) * 0.0;
    post.bloom = 0.4; post.bloomThreshold = 0.85; post.vignette = 0.5; post.filmic = 1; post.exposure = 1.1; post.aberration = 0.001;
  } });

  // 3 ── the photoreal keyframes, each staged in depth
  for (const s of SHOTS.filter((x) => x.kind === "still")) {
    const d = DIRECTION[s.id];
    const tex = assets.stills.get(pic(s));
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
      // lightning: the whole frame goes cold and bright for a beat
      const L = lightning(t);
      if (L > 0) { post.exposure *= 1 + 1.6 * L; post.flash += 0.12 * L; post.tint = [1 - 0.12 * Math.min(L, 1), 1 - 0.04 * Math.min(L, 1), 1 + 0.1 * Math.min(L, 1)]; }
      d.post?.(post, u, lt, dur);
    } });
  }

  eng.shots.sort((a, b) => a.start - b.start);
  return eng;
}
