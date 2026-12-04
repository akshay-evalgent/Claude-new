/* "The Duel at Mountain Lake": a fully choreographed anime fight, directed in code.
   Everything is a pure function of the fight clock T (seconds of screen time), so the sequence can be
   played, scrubbed, or rendered frame by frame to video with identical results.

   Story time s runs slower than screen time during slow motion and stops during hit-stops; characters,
   effects and the lake live on s, while camera shake, impact frames and flashes live on T.

   Techniques and characters are original: the hero's wind palm (颶風掌), the rival's violet lightning
   spear (紫電槍) and the closing single flash (一閃). */
window.createFight = function (ctx) {
  const { fx, heroRig, rivalRig, camera, post, U, groundAt } = ctx;
  const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const mix = (a, b, t) => a + (b - a) * t;
  const seg = (s, a, b) => clamp((s - a) / (b - a), 0, 1);
  const eio = (k) => k * k * (3 - 2 * k);
  const eo = (k) => 1 - Math.pow(1 - k, 3);
  const ei = (k) => k * k * k;
  function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  const vnoise1 = (x) => { const i = Math.floor(x), f = x - i, h = (n) => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); }; return mix(h(i), h(i + 1), f * f * (3 - 2 * f)) * 2 - 1; };

  /* ---------------------------------------------------------------- the arena: an axis across the lake */
  const M = { x: 8, z: -35 }, AX = { x: 0.588, z: -0.809 }, NX = { x: 0.809, z: 0.588 };
  const W = (u, v = 0, y = 0) => V(M.x + AX.x * u + NX.x * v, y, M.z + AX.z * u + NX.z * v);
  const UV = (p) => { const dx = p.x - M.x, dz = p.z - M.z; return { u: dx * AX.x + dz * AX.z, v: dx * NX.x + dz * NX.z }; };
  const faceUV = (du, dv) => Math.atan2(AX.x * du + NX.x * dv, AX.z * du + NX.z * dv);
  const FP = faceUV(1, 0), FN = faceUV(-1, 0);
  const WIND = [0.55, 0.92, 1.0], BOLT = [0.68, 0.42, 1.0], HOT = [1.0, 0.86, 0.6], WHITE = [1, 1, 1];

  /* ---------------------------------------------------------------- time: hit-stops and slow motion */
  const FREEZES = [{ s: 7.4, hold: 0.42, imp: [0, 0, 1, 1] }, { s: 10.45, hold: 0.2, imp: [1, 1] }, { s: 18.6, hold: 0.66, imp: [0, 0, 1, 1, 2, 2, 0, 0] }, { s: 23.5, hold: 0.16, imp: [1] }];
  const SLOWS = [{ a: 7.4, b: 8.2, rate: 0.35 }, { a: 18.6, b: 19.8, rate: 0.3 }];
  const END_S = 29.5;
  const knots = [{ r: 0, s: 0, rate: 1 }];
  {
    const ev = [];
    FREEZES.forEach((f) => ev.push({ s: f.s, o: 0, f })); SLOWS.forEach((x) => { ev.push({ s: x.a, o: 1, rate: x.rate }); ev.push({ s: x.b, o: 2, rate: 1 }); });
    ev.sort((a, b) => a.s - b.s || a.o - b.o);
    let r = 0, s = 0, rate = 1;
    for (const e of ev) {
      r += (e.s - s) / rate; s = e.s;
      if (e.f) { knots.push({ r, s, rate: 0 }); e.f.r = r; r += e.f.hold; knots.push({ r, s, rate }); }
      else { rate = e.rate; knots.push({ r, s, rate }); }
    }
    knots.end = r + (END_S - s) / rate;
  }
  const DURATION = knots.end;
  const remap = (T) => { let k = knots[0]; for (const n of knots) if (n.r <= T) k = n; return Math.min(END_S, k.s + (T - k.r) * k.rate); };
  const toReal = (s) => { let k = knots[0]; for (const n of knots) if (n.s <= s && n.rate > 0) k = n; return k.r + (s - k.s) / k.rate; };
  const freezeAt = (s) => FREEZES.find((f) => f.s === s);

  /* ---------------------------------------------------------------- the flurry: who strikes, with what, when */
  const MOVES = [
    [7.82, 'H', 'strikeR', 'block'], [8.03, 'R', 'strikeL', 'block'], [8.24, 'H', 'strikeL', 'strikeR', 1], [8.45, 'R', 'kickR', 'block'],
    [8.68, 'H', 'kickR', 'block'], [8.92, 'R', 'strikeR', 'strikeR', 1], [9.14, 'H', 'strikeL', 'block'], [9.34, 'R', 'strikeL', 'block'],
    [9.56, 'H', 'kickR', 'kickR', 1], [9.84, 'H', 'strikeR', 'block'], [10.08, 'R', 'strikeR', 'block'], [10.3, 'R', 'kickR', 'hit'],
  ].map(([t, who, att, def, clash]) => ({ t, who, att, def, clash: !!clash }));
  const env = (d) => d < -0.09 ? 0 : d < -0.01 ? eio(seg(d, -0.09, -0.01)) : d < 0.07 ? 1 : d < 0.17 ? 1 - eio(seg(d, 0.07, 0.17)) : 0;
  const moveAt = (s) => { let m = null; for (const x of MOVES) if (x.t - 0.09 <= s && s <= x.t + 0.2) m = x; return m; };
  function pair(s) {
    const t = s - 7.6, m = moveAt(s), e = m ? env(s - m.t) : 0;
    const cu = 0.9 * Math.sin(t * 0.9), cv = -2.0 * Math.sin(t * 1.05), th = 0.75 * Math.sin(t * 0.7);
    const du = Math.cos(th), dv = Math.sin(th), sp = mix(2.3, 1.3, eio(seg(s, 7.6, 7.78)));
    let hO = 0, rO = 0; if (m) { if (m.who === 'H') { hO = 0.2 * e; rO = -0.08 * e; } else { rO = 0.2 * e; hO = -0.08 * e; } }
    return { h: W(cu - du * (sp / 2 - hO), cv - dv * (sp / 2 - hO)), r: W(cu + du * (sp / 2 - rO), cv + dv * (sp / 2 - rO)), fh: faceUV(du, dv), fr: faceUV(-du, -dv), c: W(cu, cv), m, e };
  }
  const dashU = (s, from, to, a, b, pow = 1.5) => mix(from, to, Math.pow(seg(s, a, b), pow));

  /* ---------------------------------------------------------------- characters as functions of story time */
  const P2 = W(-9.5, 0.6), R2 = W(8, 0), HEND = W(11, -0.4), RFIN = W(8.2, 0.3), HFIN0 = W(-8, -0.5);
  const blank = () => ({ x: 0, y: 0, z: 0, face: 0, speed: 0, phase: 0, air: 0, act: null, shout: 0, vis: true, wind: 0.15, windX: 0, windZ: 0 });
  const at = (o, p) => { o.x = p.x; o.z = p.z; o.y = p.y || 0; };
  function heroAt(s, o = blank()) {
    Object.assign(o, blank()); o.face = FP;
    if (s < 6.0) { at(o, W(-13)); o.act = { a: 'idle', b: 'guard', k: eio(seg(s, 4.9, 5.4)) }; o.wind = 0.45; }
    else if (s < 7.4) { const u = dashU(s, -13, -0.55, 6.0, 7.4); at(o, W(u)); o.speed = 9; o.phase = (u + 13) / 3.3 * 6.283; o.act = { a: 'strikeR', w: seg(s, 7.2, 7.36) }; o.shout = seg(s, 7.1, 7.2); }
    else if (s < 7.6) { at(o, W(mix(-0.55, -1.15, eo(seg(s, 7.4, 7.6))))); o.act = { a: 'strikeR', b: 'guard', k: seg(s, 7.48, 7.6) }; o.shout = 1 - seg(s, 7.45, 7.6); }
    else if (s < 10.45) { const p = pair(s); at(o, p.h); o.face = p.fh; o.act = { a: 'guard', b: p.m ? (p.m.who === 'H' ? p.m.att : p.m.def) : 'guard', k: p.e }; }
    else if (s < 14.9) {
      const P1 = pair(10.45).h, k = eo(seg(s, 10.45, 11.9));
      at(o, P1.clone().lerp(P2, k)); o.y = 0.9 * Math.sin(Math.PI * seg(s, 10.5, 11.05)); o.air = seg(s, 10.5, 10.6) * (1 - seg(s, 10.95, 11.05));
      o.face = mix(pair(10.45).fh, FP, seg(s, 10.45, 10.8));
      o.act = s < 10.95 ? { a: 'hit' } : { a: 'hit', b: 'land', k: seg(s, 10.95, 11.1) };
      if (s > 12.2) o.act = { a: 'land' };
    } else if (s < 17.4) {
      at(o, P2); o.wind = 0.4 + 1.1 * seg(s, 15.4, 16.2); o.windX = 0; o.windZ = 0;
      o.act = s < 15.4 ? { a: 'land', b: 'sign', k: eio(seg(s, 14.9, 15.4)) } : { a: 'sign', b: 'chargeR', k: eio(seg(s, 15.9, 16.15)) };
      o.shout = seg(s, 16.7, 16.78) * (1 - seg(s, 17.25, 17.35));
    } else if (s < 18.6) {
      const p0 = UV(P2), u = dashU(s, p0.u, -0.75, 17.4, 18.6, 1.3), v = mix(p0.v, 0, seg(s, 17.4, 18.6));
      at(o, W(u, v)); o.speed = 9; o.phase = (u - p0.u) / 3.3 * 6.283; o.wind = 0.8;
      o.act = s < 18.45 ? { a: 'runOrb', mask: 'upper' } : { a: 'thrustR', w: seg(s, 18.45, 18.58) };
      o.shout = 1;
    } else if (s < 22.2) {
      const k = eo(seg(s, 18.75, 20.4));
      at(o, W(-0.75).lerp(HFIN0, k)); o.y = 0.6 * Math.sin(Math.PI * seg(s, 18.8, 19.5)); o.air = seg(s, 18.85, 18.95) * (1 - seg(s, 19.4, 19.5));
      o.act = s < 18.8 ? { a: 'thrustR' } : s < 19.5 ? { a: 'hit' } : s < 20.4 ? { a: 'hit', b: 'land', k: seg(s, 19.5, 19.62) } : s < 21.2 ? { a: 'land', b: 'tired', k: eio(seg(s, 20.4, 21.2)) } : { a: 'tired', b: 'slash', k: eio(seg(s, 22.0, 22.18)) };
      o.shout = s < 18.8 ? 1 : 0;
    } else if (s < 22.32) {                                                               // the flash step: gone from sight
      const k = seg(s, 22.2, 22.32); at(o, HFIN0.clone().lerp(HEND, k)); o.vis = false; o.act = { a: 'slash' };
    } else {
      at(o, HEND); o.act = { a: 'slash', b: 'idle', k: eio(seg(s, 24.2, 24.9)) };
      o.face = mix(FP, FN + 2 * Math.PI * 0 - 0.0, eio(seg(s, 25.5, 26.4)));
      o.wind = 0.3;
    }
    return o;
  }
  function rivalAt(s, o = blank()) {
    Object.assign(o, blank()); o.face = FN;
    if (s < 6.0) { at(o, W(13)); o.act = { a: 'cross', b: 'guard', k: eio(seg(s, 4.9, 5.4)) }; }
    else if (s < 7.4) { const u = dashU(s, 13, 0.55, 6.0, 7.4); at(o, W(u)); o.speed = 9; o.phase = (13 - u) / 3.3 * 6.283; o.act = { a: 'strikeR', w: seg(s, 7.2, 7.36) }; o.shout = seg(s, 7.1, 7.2); }
    else if (s < 7.6) { at(o, W(mix(0.55, 1.15, eo(seg(s, 7.4, 7.6))))); o.act = { a: 'strikeR', b: 'guard', k: seg(s, 7.48, 7.6) }; o.shout = 1 - seg(s, 7.45, 7.6); }
    else if (s < 10.45) { const p = pair(s); at(o, p.r); o.face = p.fr; o.act = { a: 'guard', b: p.m ? (p.m.who === 'R' ? p.m.att : p.m.def) : 'guard', k: p.e }; }
    else if (s < 12.2) {
      const P1 = pair(10.45).r, k = eio(seg(s, 10.6, 11.5));
      at(o, P1.clone().lerp(R2, k)); o.y = 1.4 * Math.sin(Math.PI * k); o.air = seg(s, 10.6, 10.7) * (1 - seg(s, 11.4, 11.5));
      o.face = mix(pair(10.45).fr, FN, seg(s, 10.5, 11.0));
      o.act = s < 10.6 ? { a: 'guard', b: 'kickR', k: 1 - seg(s, 10.45, 10.6) } : { a: 'guard' };
    } else if (s < 17.4) {
      at(o, R2); o.wind = 0.3 + 0.9 * seg(s, 12.8, 13.6);
      o.act = s < 12.8 ? { a: 'guard', b: 'sign', k: eio(seg(s, 12.2, 12.42)) } : { a: 'sign', b: 'chargeLow', k: eio(seg(s, 12.8, 13.0)) };
      o.shout = seg(s, 14.2, 14.28) * (1 - seg(s, 14.8, 14.9));
    } else if (s < 18.6) {
      const u = dashU(s, 8, 0.75, 17.4, 18.6, 1.3); at(o, W(u)); o.speed = 9; o.phase = (8 - u) / 3.3 * 6.283; o.wind = 0.8;
      o.act = s < 18.45 ? { a: 'runBolt', mask: 'upper' } : { a: 'thrustR', w: seg(s, 18.45, 18.58) };
      o.shout = 1;
    } else if (s < 23.5) {
      const k = eo(seg(s, 18.75, 20.4));
      at(o, W(0.75).lerp(RFIN, k)); o.y = 0.6 * Math.sin(Math.PI * seg(s, 18.8, 19.5)); o.air = seg(s, 18.85, 18.95) * (1 - seg(s, 19.4, 19.5));
      o.act = s < 18.8 ? { a: 'thrustR' } : s < 19.5 ? { a: 'hit' } : s < 20.4 ? { a: 'hit', b: 'land', k: seg(s, 19.5, 19.62) } : s < 21.2 ? { a: 'land', b: 'tired', k: eio(seg(s, 20.4, 21.2)) } : { a: 'tired', b: 'guard', k: 0.5 * eio(seg(s, 22.22, 22.4)) };
      o.shout = s < 18.8 ? 1 : 0;
    } else {
      at(o, RFIN); o.act = s < 23.9 ? { a: 'guard', b: 'hit', k: seg(s, 23.5, 23.58) } : { a: 'hit', b: 'kneel', k: eio(seg(s, 23.9, 24.45)) };
    }
    return o;
  }
  /* faces: expression presets blended over story time (the rig adds blinks, breathing and gaze) */
  const X = (a, b, k) => ({ a, b, k: eio(clamp(k, 0, 1)) });
  function flurryFace(s, who) { const m = moveAt(s), e = m ? env(s - m.t) : 0; return X('fierce', 'strain', m ? e * (m.who === who ? 1 : 0.55) : 0); }
  function heroFace(s) {
    if (s < 3.6) return 'calm';
    if (s < 6.0) return X('calm', 'fierce', seg(s, 3.7, 4.15));
    if (s < 7.4) return 'fierce';
    if (s < 10.45) return flurryFace(s, 'H');
    if (s < 11.15) return X('strain', 'pain', seg(s, 10.45, 10.52));
    if (s < 12.2) return X('pain', 'fierce', seg(s, 11.5, 12.0));
    if (s < 14.9) return 'fierce';
    if (s < 16.6) return X('closed', 'fierce', seg(s, 15.75, 15.95));
    if (s < 18.8) return 'fierce';
    if (s < 19.5) return X('fierce', 'pain', seg(s, 18.8, 18.86));
    if (s < 21.2) return X('pain', 'tired', seg(s, 19.6, 20.6));
    if (s < 22.2) return s < 21.9 ? X('tired', 'closed', seg(s, 21.25, 21.6)) : X('closed', 'fierce', seg(s, 21.9, 22.0));
    if (s < 24.6) return X('fierce', 'closed', seg(s, 22.4, 22.8));
    return X('closed', s < 26.2 ? 'calm' : 'smile', s < 26.2 ? seg(s, 24.7, 25.1) : seg(s, 26.2, 26.9));
  }
  function rivalFace(s) {
    if (s < 4.6) return 'smirk';
    if (s < 6.0) return X('smirk', 'fierce', seg(s, 5.15, 5.55));
    if (s < 7.4) return 'fierce';
    if (s < 10.45) return flurryFace(s, 'R');
    if (s < 12.2) return X('fierce', 'smirk', seg(s, 11.5, 11.9));
    if (s < 17.4) return X('smirk', 'fierce', seg(s, 12.3, 12.6));
    if (s < 18.8) return 'fierce';
    if (s < 19.5) return X('fierce', 'pain', seg(s, 18.8, 18.86));
    if (s < 21.4) return X('pain', 'tired', seg(s, 19.6, 20.6));
    if (s < 23.5) return X('tired', 'fierce', seg(s, 21.5, 22.0));
    if (s < 23.9) return X('fierce', 'shock', seg(s, 23.5, 23.56));
    if (s < 24.6) return X('shock', 'pain', seg(s, 23.9, 24.1));
    return X('pain', 'tired', seg(s, 24.7, 25.5));
  }
  const chest = (st, h = 1.15) => V(st.x, st.y + h, st.z);
  const heroChest = (s) => chest(heroAt(s));
  const rivalChest = (s) => chest(rivalAt(s));
  // hands ride on the live rigs once they are posed for the current frame
  const hHand = () => heroRig.handPos('R'), rHand = () => rivalRig.handPos('R');
  const handGuess = (st, fwd = 0.45, up = 0.95) => V(st.x + Math.sin(st.face) * fwd, st.y + up, st.z + Math.cos(st.face) * fwd);

  /* ---------------------------------------------------------------- effects timeline (built once; every effect is time-addressed) */
  const flashes = [], shakes = [], cas = [], zooms = [], shocks = [], sfx = [];
  const flash = (T, amt, decay = 0.12, col = WHITE) => flashes.push({ T, amt, decay, col });
  const shake = (T, amp, decay = 3) => shakes.push({ T, amp, decay });
  const ca = (T, amt, decay = 0.25) => cas.push({ T, amt, decay });
  const zoom = (T, amt, decay = 0.2) => zooms.push({ T, amt, decay });
  const shock = (T, pos, speed = 1.4, str = 1, life = 0.6) => shocks.push({ T, pos, speed, str, life });
  const snd = (s, type, o = {}) => sfx.push({ t: o.real ? s : toReal(s), type, ...o });

  function footsteps(stateFn, s0, s1, seed, big = false) {
    let last = null, acc = 0; const R = rng(seed);
    for (let s = s0; s <= s1; s += 1 / 120) {
      const st = stateFn(s), p = V(st.x, 0, st.z);
      if (last) acc += p.distanceTo(last);
      if (acc > 1.65) {
        acc = 0;
        const dir = last ? p.clone().sub(last).normalize().negate() : V(1, 0, 0);
        fx.ripple(s, p.x, p.z, big ? 1.2 : 0.8);
        fx.spray(s, p, { n: big ? 28 : 16, speed: [0.6, 3], up: [1.2, 3.4], size: [0.035, 0.08], dir, cone: 0.9, life: [0.5, 1.0], seed: Math.floor(R() * 1e6) });
        fx.foam(s, p, { n: 3, radius: 0.25, size: [0.15, 0.35], life: [0.8, 1.6], seed: Math.floor(R() * 1e6) });
      }
      last = p;
    }
  }
  function wake(stateFn, s0, s1, seed, n = 16) {
    const R = rng(seed); let k = 0;
    for (let s = s0; s <= s1; s += 0.035) {
      const a = stateFn(s), b = stateFn(s + 0.02), p = V(a.x, 0, a.z), dir = V(b.x - a.x, 0, b.z - a.z);
      if (dir.lengthSq() < 1e-6) continue; dir.normalize();
      fx.spray(s, p, { n, speed: [2, 6], up: [1.4, 4], dir, cone: 1.1, size: [0.04, 0.1], life: [0.6, 1.3], seed: Math.floor(R() * 1e6) });
      fx.foam(s, p, { n: 3, radius: 0.35, size: [0.2, 0.45], life: [1.4, 2.6], seed: Math.floor(R() * 1e6) });
      if (k++ % 4 === 0) fx.ripple(s, p.x, p.z, 1.0);
    }
  }
  function strikeFX(m) {
    const p = pair(m.t), c = p.h.clone().lerp(p.r, m.who === 'H' ? 0.62 : 0.38); c.y = m.att === 'kickR' ? 1.0 : 1.25;
    const col = m.who === 'H' ? WIND : BOLT, seed = Math.floor(m.t * 1000), T = toReal(m.t);
    fx.sparks(m.t, c, { n: m.clash ? 90 : 40, speed: [5, 14], col: m.clash ? HOT : col, i: 3, seed });
    fx.glowPuff(m.t, c, { size: m.clash ? 0.9 : 0.45, life: 0.16, col: m.clash ? HOT : col, i: 1.3 });
    fx.glowRing(m.t, c, { radius: m.clash ? 1.8 : 1.0, dur: 0.22, width: 0.18, col, i: 2.5, rot: [Math.PI / 2, faceUV(1, 0) + (p.fh - FP), 0] });
    fx.ripple(m.t, p.c.x, p.c.z, m.clash ? 1.6 : 0.7);
    if (m.att === 'kickR') { const st = m.who === 'H' ? p.h : p.r; fx.slash(m.t - 0.06, V(st.x, 1.0, st.z), { radius: 0.95, rot: [0.2, (m.who === 'H' ? p.fh : p.fr) - Math.PI / 2, 0.25], col: WHITE, i: 0.9, dur: 0.24, sweep: 0.5 }); }
    if (m.clash) { fx.foamRing(m.t, p.c, { radius: 3.5, dur: 0.9, width: 0.25, seed }); fx.spray(m.t, p.c, { n: 140, speed: [2, 7], up: [2, 5], seed, life: [0.6, 1.3] }); shock(T, c, 1.1, 0.6, 0.35); flash(T, 0.18, 0.06); }
    shake(T, m.clash ? 0.12 : 0.05, 9); zoom(T, m.clash ? 0.05 : 0.02, 0.12);
    snd(m.t, 'impact', { size: m.clash ? 0.9 : 0.55, seed });
    snd(m.t - 0.07, 'whoosh', { dur: 0.16, gain: 0.25 });
  }

  function build() {
    fx.clear();
    flashes.length = shakes.length = cas.length = zooms.length = shocks.length = sfx.length = 0;
    const R = rng(1203);
    snd(0, 'ambience', { dur: DURATION, gain: 0.05, real: true });
    // the standoff: wind, leaves, rings under their feet
    fx.leaves(0, END_S, W(0), { n: 220, area: 46, wind: [1.6 * NX.x + 1.2, 0.15, 1.6 * NX.z], seed: 31 });
    for (let s = 0.2; s < 6; s += 1.1) fx.ripple(s, W(-13).x, W(-13).z, 0.5);
    for (let s = 0.6; s < 6; s += 1.3) fx.ripple(s, W(13).x, W(13).z, 0.5);
    snd(4.9, 'whoosh', { dur: 0.7, gain: 0.18 });

    // the dash
    for (const [stFn, u] of [[heroAt, -13], [rivalAt, 13]]) {
      const p = W(u); fx.spray(6.0, p, { n: 70, speed: [1, 4], up: [2, 5], seed: 60 + u, life: [0.7, 1.4] }); fx.foamRing(6.0, p, { radius: 2.2, dur: 0.9, width: 0.2 }); fx.ripple(6.0, p.x, p.z, 1.4);
      footsteps(stFn, 6.0, 7.4, 70 + u);
    }
    fx.trail(6.0, 1.45, (s) => heroChest(s), { col: [0.85, 0.97, 1.0], width: 0.2, len: 0.22, i: 0.9 });
    fx.trail(6.0, 1.45, (s) => rivalChest(s), { col: [0.85, 0.75, 1.0], width: 0.2, len: 0.22, i: 0.9 });
    snd(6.0, 'splash', { size: 1.2, seed: 5 }); snd(6.05, 'whoosh', { dur: 1.3, gain: 0.45 });

    // first clash
    {
      const s = 7.4, c = W(0, 0, 1.25), g = W(0), F = freezeAt(s);
      fx.glowPuff(s, c, { size: 2.2, life: 0.3, col: [1, 0.95, 0.85], i: 1.8 });
      fx.sparks(s, c, { n: 200, speed: [8, 24], col: HOT, i: 3.5, life: [0.3, 0.8], seed: 101 });
      fx.sparks(s, c, { n: 70, speed: [6, 18], col: WIND, seed: 102 }); fx.sparks(s, c, { n: 70, speed: [6, 18], col: BOLT, seed: 103 });
      fx.dome(s, W(0, 0, 0.6), { radius: 4.5, dur: 0.5, col: [0.9, 0.95, 1], i: 1.1, seed: 1 });
      fx.glowRing(s, g, { radius: 7.5, dur: 0.5, width: 0.55, col: [0.85, 0.92, 1], i: 2.4 });
      fx.glowRing(s, c, { radius: 2.6, dur: 0.3, width: 0.3, col: WHITE, i: 3, rot: [Math.PI / 2, FP, 0] });
      fx.foamRing(s, g, { radius: 10, dur: 1.9, width: 0.45, seed: 2 }); fx.foamRing(s + 0.12, g, { radius: 5.5, dur: 1.4, width: 0.3, seed: 3 });
      fx.crown(s, g, { r0: 1.8, r1: 6.5, height: 1.5, dur: 1.4, seed: 4 });
      fx.spray(s, W(0, 0, 0.05), { n: 240, speed: [5, 14], up: [2, 6.5], radius: 1.6, size: [0.03, 0.08], life: [0.9, 1.6], seed: 105 });
      fx.mist(s + 0.05, g, { n: 16, radius: 2.2, ring: true, speed: [2.5, 6], up: [0.2, 0.8], size: [0.6, 1.2], life: [0.6, 1.0], seed: 106 });
      fx.ripple(s, g.x, g.z, 2.5);
      fx.light(s, 0.6, { pos: c, col: [1, 0.95, 0.9], i: 2, range: 6, curve: (a, u) => 1 - u });
      flash(F.r + F.hold, 0.55, 0.1); shake(F.r, 0.32, 4); ca(F.r, 0.008, 0.5); zoom(F.r, 0.09, 0.45); shock(F.r + F.hold * 0.5, c, 1.3, 1.2, 0.7);
      snd(F.r, 'impact', { size: 1.4, real: true }); snd(F.r + 0.02, 'splash', { size: 1.6, real: true, seed: 8 });
    }
    MOVES.forEach(strikeFX);

    // the kick that ends the flurry
    {
      const s = 10.45, F = freezeAt(s), c = heroChest(s);
      fx.sparks(s, c, { n: 120, speed: [6, 16], col: BOLT, i: 3.5, seed: 201 }); fx.glowPuff(s, c, { size: 2, life: 0.25, col: BOLT, i: 2.5 });
      fx.glowRing(s, c, { radius: 2.2, dur: 0.3, width: 0.25, col: BOLT, i: 3, rot: [Math.PI / 2, pair(s).fr, 0] });
      shake(F.r, 0.22, 5); zoom(F.r, 0.07, 0.3); ca(F.r, 0.006, 0.4); shock(F.r, c, 1.2, 0.8, 0.5); flash(F.r + F.hold, 0.25, 0.08, [0.9, 0.85, 1]);
      snd(F.r, 'impact', { size: 1.2, real: true }); snd(10.5, 'whoosh', { dur: 0.6, gain: 0.4 });
    }
    wake(heroAt, 11.0, 11.95, 210); fx.trail(10.5, 1.0, (s) => heroChest(s), { col: [0.9, 0.95, 1], width: 0.16, len: 0.2, i: 0.6 });
    snd(11.05, 'splash', { size: 1.4, seed: 9 }); snd(11.1, 'wind', { dur: 0.9, gain: 0.18, top: 900 });
    fx.spray(11.5, R2, { n: 140, speed: [1, 5], up: [2, 5], seed: 220 }); fx.foamRing(11.5, R2, { radius: 3, dur: 1.2, width: 0.25 }); fx.ripple(11.5, R2.x, R2.z, 1.5);
    snd(11.5, 'splash', { size: 1.0, seed: 10 });

    // the rival's violet lightning
    {
      const s0 = 12.8, s1 = 18.62, hand = rHand, guess = handGuess(rivalAt(13.5), 0.1, 0.55);
      fx.orb(s0, s1 - s0, hand, { radius: 0.22, col: BOLT, style: 'bolt', i: 1.0, growIn: 0.5, seed: 3 });
      fx.bolts(s0, s1 - s0, hand, { mode: 'crackle', count: 7, radius: 0.95, col: BOLT, width: 0.016, branch: 0.45, seed: 11, i: 1.6 });
      fx.bolts(13.2, 1.7, hand, { mode: 'arc', count: 3, radius: 3.6, width: 0.026, col: BOLT, seed: 12, i: 2.2 });
      fx.bolts(17.4, 1.2, hand, { mode: 'crackle', count: 6, radius: 1.5, col: BOLT, width: 0.02, seed: 13, branch: 0.5 });
      fx.motes(12.9, 14.6, guess, { n: 180, col: BOLT, radius: [1, 3], seed: 14 });
      fx.light(s0, s1 - s0, { pos: hand, col: BOLT, i: 1.2, range: 4, curve: (a) => Math.min(1, a * 2) * (0.75 + 0.25 * Math.sin(a * 60)) });
      for (let s = 12.9; s < 17.3; s += 0.24) fx.ripple(s, R2.x, R2.z, 1.1);
      for (let k = 0; k < 260; k++) {                                                   // droplets lifting off the water around him
        const a = R() * 6.283, rr = 0.6 + R() * 3.2, t = mix(12.9, 17.0, R());
        fx.emit({ kind: 'spray', t, pos: V(R2.x + Math.cos(a) * rr, 0.02, R2.z + Math.sin(a) * rr), vel: V(0, 0.4 + R() * 0.8, 0), life: 1.8 + R(), size: 0.03 + 0.04 * R(), drag: 0.8, g: 0.9, seed: R(), floor: -0.05, stretch: 0.02 });
      }
      const p = R2; fx.glowRing(14.2, p, { radius: 4.5, dur: 0.6, width: 0.4, col: BOLT, i: 2.5 }); fx.foamRing(14.2, p, { radius: 4.5, dur: 1.2, width: 0.3 });
      fx.spray(14.2, p, { n: 240, speed: [3, 9], up: [0.6, 2.4], seed: 230, life: [0.6, 1.2] }); fx.mist(14.2, p, { n: 24, radius: 2.5, ring: true, speed: [2, 5], size: [0.5, 1.1], seed: 231 });
      shake(toReal(14.2), 0.08, 4);
      snd(12.2, 'whoosh', { dur: 0.3, gain: 0.15 }); snd(12.8, 'crackle', { dur: 5.8, seed: 21, gain: 0.9 }); snd(12.85, 'charge', { dur: 2.0, f: 82, gain: 0.08 });
      snd(14.2, 'impact', { size: 0.7 }); snd(14.2, 'crackle', { dur: 0.7, seed: 22, rate: 120, gain: 1.4 });
    }

    // the hero's hurricane palm
    {
      const s0 = 16.0, s1 = 18.62, p = P2;
      fx.vortex(15.4, 3.25, p, { scale: 1.0, col: WIND, i: 0.95 });
      fx.orb(s0, s1 - s0, hHand, { radius: 0.28, col: WIND, style: 'wind', i: 0.9, growIn: 0.6, seed: 5 });
      fx.motes(15.9, 17.3, handGuess(heroAt(16.5), 0.55, 0.75), { n: 160, col: WIND, radius: [1, 2.6], seed: 15, spin: 9 });
      fx.light(s0, s1 - s0, { pos: hHand, col: WIND, i: 1.1, range: 4 });
      for (let s = 15.5; s < 18.4; s += 0.04) {                                          // water torn into a spiral
        for (let k = 0; k < 8; k++) {
          const a = R() * 6.283, rr = 1.0 + R() * 0.7, tang = V(-Math.sin(a), 0, Math.cos(a));
          const pos = s < 17.4 ? p : W(UV(heroAt(s)).u, UV(heroAt(s)).v);
          fx.emit({ kind: 'spray', t: s, pos: V(pos.x + Math.cos(a) * rr, 0.05, pos.z + Math.sin(a) * rr), vel: tang.multiplyScalar(4 + 3 * R()).add(V(0, 2.5 + 3 * R(), 0)), life: 0.8 + 0.6 * R(), size: 0.035 + 0.05 * R(), drag: 0.9, g: -6, seed: R(), floor: -0.05, stretch: 0.03 });
        }
      }
      for (let s = 15.5; s < 17.4; s += 0.3) fx.ripple(s, p.x, p.z, 1.0);
      fx.glowRing(16.75, p, { radius: 4.5, dur: 0.6, width: 0.4, col: WIND, i: 2.5 }); fx.foamRing(16.75, p, { radius: 4.5, dur: 1.2, width: 0.3 });
      fx.spray(16.75, p, { n: 260, speed: [3, 9], up: [0.6, 2.4], seed: 240, life: [0.6, 1.2] }); fx.mist(16.75, p, { n: 24, radius: 2.5, ring: true, speed: [2, 5], size: [0.5, 1.1], seed: 241 });
      shake(toReal(16.75), 0.08, 4);
      snd(14.95, 'whoosh', { dur: 0.4, gain: 0.15 }); snd(15.4, 'wind', { dur: 3.3, gain: 0.32, top: 1600 }); snd(15.95, 'charge', { dur: 2.6, f: 110, gain: 0.09 });
      snd(16.75, 'impact', { size: 0.7 });
    }

    // the charge across the lake
    footsteps(heroAt, 17.4, 18.6, 250, true); footsteps(rivalAt, 17.4, 18.6, 251, true);
    fx.trail(17.4, 1.22, (s) => heroChest(s), { col: WIND, width: 0.26, len: 0.3, i: 1.3 });
    fx.trail(17.4, 1.22, (s) => rivalChest(s), { col: BOLT, width: 0.26, len: 0.3, i: 1.3 });
    snd(17.4, 'whoosh', { dur: 1.2, gain: 0.5 });
    zooms.push({ T: toReal(17.4), amt: 0.035, decay: 1.6, sustain: toReal(18.6) });

    // the great clash
    {
      const s = 18.6, F = freezeAt(s), c = W(0, 0, 1.1), g = W(0);
      fx.glowPuff(s, c, { size: 5, life: 0.6, col: [1, 0.97, 0.95], i: 2.5, grow: 1.5 });
      fx.dome(s, W(0, 0, 0.3), { radius: 24, dur: 2.2, col: WIND, i: 1.4, seed: 5 });
      fx.dome(s + 0.05, W(0, 0, 0.3), { radius: 17, dur: 1.9, col: BOLT, i: 1.3, seed: 6 });
      fx.glowRing(s, g, { radius: 44, dur: 1.5, width: 1.3, col: [0.85, 0.95, 1], i: 3 });
      fx.glowRing(s + 0.12, g, { radius: 30, dur: 1.3, width: 1.0, col: BOLT, i: 3 });
      fx.glowRing(s + 0.25, g, { radius: 20, dur: 1.1, width: 0.8, col: WHITE, i: 2.5 });
      fx.glowRing(s, c, { radius: 6, dur: 0.5, width: 0.6, col: WHITE, i: 3, rot: [Math.PI / 2, FP, 0] });
      fx.foamRing(s, g, { radius: 32, dur: 3.8, width: 1.0, seed: 7 }); fx.foamRing(s + 0.3, g, { radius: 18, dur: 3.0, width: 0.6, seed: 8 });
      fx.crown(s + 0.02, g, { r0: 2.5, r1: 17, height: 4.2, dur: 2.6, flare: 0.5, seed: 9 });
      fx.crown(s + 0.15, g, { r0: 1.5, r1: 8, height: 3.0, dur: 2.0, seed: 10 });
      fx.spray(s, W(0, 0, 0.1), { n: 1800, speed: [6, 26], up: [4, 15], radius: 2.0, life: [1.4, 3.0], size: [0.05, 0.13], seed: 301 });
      fx.sparks(s, c, { n: 520, speed: [10, 34], col: HOT, i: 4, life: [0.4, 1.2], seed: 302 });
      fx.sparks(s, c, { n: 260, speed: [8, 28], col: WIND, i: 3.5, life: [0.4, 1.0], seed: 303 });
      fx.sparks(s, c, { n: 260, speed: [8, 28], col: BOLT, i: 3.5, life: [0.4, 1.0], seed: 304 });
      fx.bolts(s, 1.5, c, { mode: 'arc', count: 9, radius: 16, width: 0.045, rough: 0.3, col: BOLT, i: 3, branch: 0.6, seed: 31 });
      fx.bolts(s, 1.0, c, { mode: 'crackle', count: 8, radius: 3.2, width: 0.03, col: [0.8, 0.85, 1], i: 3, seed: 32 });
      fx.mist(s + 0.2, g, { n: 60, radius: 4, ring: true, speed: [4, 10], up: [0.1, 0.6], size: [0.9, 1.9], life: [1.4, 2.6], grow: 0.5, seed: 305 });
      fx.mist(19.4, W(0, 0, -0.3), { n: 34, radius: 13, speed: [0.2, 0.6], up: [0, 0.05], size: [0.45, 0.9], life: [2.5, 4.2], grow: 0.25, seed: 306 });
      for (let k = 0; k < 600; k++) { const a = R() * 6.283, rr = 16 * Math.sqrt(R()); fx.emit({ kind: 'spray', t: mix(19.3, 21.8, R()), pos: W(Math.cos(a) * rr, Math.sin(a) * rr, 4 + 6 * R()), vel: V(0, -2 - 3 * R(), 0), life: 2.2, size: 0.04 + 0.05 * R(), drag: 0, g: -9.8, seed: R(), floor: -0.05, stretch: 0.025 }); }
      fx.ripple(s, g.x, g.z, 3); fx.ripple(s + 0.3, g.x, g.z, 2.5);
      fx.light(s, 1.4, { pos: c, col: [1, 0.97, 0.95], i: 1.8, range: 9, curve: (a, u) => 1 - Math.sqrt(u) });
      wake(heroAt, 19.5, 20.4, 310, 12); wake(rivalAt, 19.5, 20.4, 311, 12);
      const T0 = F.r;
      flash(T0 + F.hold, 1.0, 0.35); shake(T0, 0.9, 1.6); ca(T0, 0.016, 1.2); zoom(T0, 0.14, 0.9);
      shock(T0 + F.hold * 0.4, c, 1.0, 1.6, 0.9); shock(T0 + F.hold, c, 0.7, 1.2, 1.2);
      snd(T0, 'boom', { real: true }); snd(T0, 'crackle', { dur: 1.6, seed: 33, rate: 90, gain: 1.2, real: true }); snd(T0 + 0.3, 'splash', { size: 2.2, seed: 12, real: true });
    }
    snd(19.6, 'splash', { size: 1.1, seed: 13 }); snd(19.65, 'splash', { size: 1.0, seed: 14 }); snd(20.3, 'wind', { dur: 2.4, gain: 0.1, top: 650 });

    // the single flash
    {
      const a = HFIN0, b = HEND;
      fx.spray(22.2, a, { n: 160, speed: [3, 9], up: [1, 4], dir: V(AX.x, 0, AX.z), cone: 0.7, seed: 401 }); fx.foamRing(22.2, a, { radius: 2.5, dur: 1.0, width: 0.25 }); fx.ripple(22.2, a.x, a.z, 1.5);
      fx.trail(22.2, 0.7, (s) => heroChest(s, 0.95), { col: WIND, width: 0.3, len: 0.12, i: 2.4 });
      for (let k = 0; k <= 14; k++) { const p = a.clone().lerp(b, k / 14); fx.spray(22.2 + 0.12 * k / 14, p, { n: 10, speed: [1, 3], up: [1, 3], seed: 410 + k, life: [0.5, 1] }); }
      fx.slash(22.26, W(8.2, 0.3, 1.1), { radius: 1.0, rot: [0.2, FP - Math.PI / 2, -0.5], dur: 0.3, i: 0.7, col: WIND });
      fx.spray(22.32, b, { n: 120, speed: [1, 5], up: [1, 4], seed: 402 }); fx.ripple(22.32, b.x, b.z, 1.4);
      zooms.push({ T: toReal(22.2), amt: 0.05, decay: 0.15 });
      snd(22.18, 'slash', {}); snd(22.2, 'whoosh', { dur: 0.25, gain: 0.5 }); snd(22.62, 'sting', { dur: 2.2 });
    }
    {
      const s = 23.5, F = freezeAt(s), c = W(8.2, 0.3, 1.1);
      fx.slash(s, c, { radius: 1.5, rot: [0.25, FP - Math.PI / 2, -0.6], dur: 0.6, i: 2.2, col: WIND, sweep: 0.22 });
      fx.slash(s + 0.05, c, { radius: 1.25, rot: [-0.2, FP - Math.PI / 2, 0.7], dur: 0.55, i: 1.6, col: WHITE, sweep: 0.22 });
      fx.sparks(s, c, { n: 220, speed: [6, 18], col: WIND, i: 3.5, seed: 501 }); fx.glowPuff(s, c, { size: 2.5, life: 0.3, col: WIND, i: 3 });
      fx.spray(s, RFIN, { n: 220, speed: [3, 10], up: [2, 6], seed: 502 });
      fx.foamRing(s, RFIN, { radius: 6, dur: 1.6, width: 0.35 }); fx.glowRing(s, RFIN, { radius: 5, dur: 0.5, width: 0.4, col: WIND, i: 2.5 }); fx.ripple(s, RFIN.x, RFIN.z, 2.5);
      fx.light(s, 0.5, { pos: c, col: WIND, i: 1.8, range: 5, curve: (a, u) => 1 - u });
      flash(F.r + F.hold, 0.4, 0.1); shake(F.r, 0.25, 5); ca(F.r, 0.007, 0.4); shock(F.r, c, 1.2, 0.9, 0.5);
      snd(F.r, 'impact', { size: 1.1, real: true }); snd(F.r, 'slash', { real: true }); snd(23.6, 'splash', { size: 1.2, seed: 15 });
    }
    snd(24.3, 'splash', { size: 0.6, seed: 16 });
    sfx.sort((a, b) => a.t - b.t);
  }

  /* ---------------------------------------------------------------- shots: the camera director */
  const tmp = V(), fwd = V();
  const sideOf = (face) => V(Math.cos(face), 0, -Math.sin(face));
  const ahead = (face) => V(Math.sin(face), 0, Math.cos(face));
  const hs = blank(), rs = blank();
  const SHOTS = [
    [0.0, 3.2, 'Standoff', (s, k) => ({ p: W(mix(-3, 1, eio(k)), mix(-22, -19.5, eio(k)), mix(1.2, 2.4, eio(k))), l: W(mix(-1, 0, k), 0, 1.3), fov: 42 })],
    [3.2, 4.6, 'His eyes', (s, k) => { const h = heroRig.headPos(); const f = ahead(hs.face); return { p: h.clone().addScaledVector(f, mix(0.62, 0.5, k)).addScaledVector(sideOf(hs.face), 0.1).add(V(0, 0.01, 0)), l: h.clone().add(V(0, -0.01, 0)), fov: 30, dof: [0.55, 0.3, 7] }; }],
    [4.6, 6.0, 'The rival', (s, k) => { const c = rivalChest(s); const f = ahead(rs.face); return { p: c.clone().addScaledVector(f, mix(2.4, 2.1, k)).addScaledVector(sideOf(rs.face), 0.7).add(V(0, -0.55, 0)), l: c.clone().add(V(0, 0.15, 0)), fov: 40, dof: [2.3, 1.5, 4] }; }],
    [6.0, 6.75, 'Dash', (s) => { const u = UV(hs).u; return { p: W(u + 1.0, -6.5, 1.0), l: W(u + 2.6, 0, 1.0), fov: 50, lines: [0.85, 1] }; }],
    [6.75, 7.25, 'Dash', (s) => { const u = UV(rs).u; return { p: W(u - 1.0, -6.5, 1.0), l: W(u - 2.6, 0, 1.0), fov: 50, lines: [0.85, 1] }; }],
    [7.25, 7.4001, 'Contact', (s) => ({ p: W(-1.7, -2.5, 0.7), l: W(0, 0, 1.2), fov: 38, lines: [0.6, 0, W(0, 0, 1.25)] })],
    [7.4001, 8.2, 'Shockwave', (s, k) => ({ p: W(-9, -12, mix(4.6, 5.4, k)), l: W(0, 0, 0.8), fov: 40 })],
    [8.2, 9.4, 'Flurry', (s) => { const c = pair(s).c, a = 1.2 + (s - 8.2) * 1.4; return { p: V(c.x + Math.cos(a) * 3.6, 1.3, c.z + Math.sin(a) * 3.6), l: V(c.x, 1.1, c.z), fov: 44, lines: [0.22, 0, V(c.x, 1.1, c.z)] }; }],
    [9.4, 10.45, 'Flurry', (s) => { const c = pair(s).c, a = 4.6 - (s - 9.4) * 1.8; return { p: V(c.x + Math.cos(a) * 2.8, 0.8, c.z + Math.sin(a) * 2.8), l: V(c.x, 1.15, c.z), fov: 46, lines: [0.28, 0, V(c.x, 1.1, c.z)] }; }],
    [10.45, 11.15, 'Knocked back', (s) => { const u = UV(hs).u; return { p: W(u - 3.4, -1.5, 1.0), l: heroChest(s, 0.95), fov: 44, lines: [0.35, 0, heroChest(s, 0.95)] }; }],
    [11.15, 12.2, 'Skid', (s) => ({ p: W(-6.4, 1.9, 0.45), l: heroChest(s, 0.55), fov: 46 })],
    [12.2, 13.4, 'Lightning', (s, k) => ({ p: W(mix(4.0, 5.0, k), mix(-3.5, -3.0, k), mix(0.6, 0.7, k)), l: W(8, 0, 1.25), fov: 44 })],
    [13.4, 14.2, 'Lightning', (s, k) => { const h = rHand(); return { p: h.clone().addScaledVector(ahead(rs.face), 1.25).addScaledVector(sideOf(rs.face), -0.7).add(V(0, 0.35, 0)), l: h.clone().add(V(0, 0.25, 0)), fov: 38, dof: [1.45, 0.7, 7], lines: [0.25, 0, h] }; }],
    [14.2, 14.9, 'Lightning', (s) => { const h = rivalRig.headPos(); return { p: h.clone().addScaledVector(ahead(rs.face), 0.85).add(V(0, -0.3, 0)), l: h.clone().add(V(0, 0.02, 0)), fov: 34, dof: [0.9, 0.5, 6], lines: [0.4, 0, h] }; }],
    [14.9, 15.9, 'Hurricane', (s, k) => { const c = V(P2.x, 0.9, P2.z), a = hs.face + mix(0.5, 1.35, eio(k)); return { p: V(c.x + Math.sin(a) * 3.0, 0.9, c.z + Math.cos(a) * 3.0), l: c, fov: 44 }; }],
    [15.9, 16.7, 'Hurricane', (s) => { const h = hHand(); return { p: h.clone().addScaledVector(sideOf(hs.face), -1.3).addScaledVector(ahead(hs.face), 0.9).add(V(0, 0.3, 0)), l: h.clone().add(V(0, 0.15, 0)), fov: 38, dof: [1.6, 0.8, 7], lines: [0.25, 0, h] }; }],
    [16.7, 17.4, 'Hurricane', (s) => { const h = heroRig.headPos(); return { p: h.clone().addScaledVector(ahead(hs.face), 0.8).add(V(0, -0.22, 0)), l: h, fov: 34, dof: [0.85, 0.5, 6], lines: [0.45, 0, h] }; }],
    [17.4, 18.0, 'Charge', (s) => { const c = heroChest(s, 1.0); return { p: c.clone().addScaledVector(ahead(hs.face), 3.2).addScaledVector(sideOf(hs.face), 0.5), l: c, fov: 52, lines: [0.9, 0, c] }; }],
    [18.0, 18.6, 'Charge', (s) => { const c = rivalChest(s, 1.0); return { p: c.clone().addScaledVector(ahead(rs.face), 3.2).addScaledVector(sideOf(rs.face), -0.5), l: c, fov: 52, lines: [0.9, 0, c] }; }],
    [18.6, 18.6001, 'Collision', (s) => ({ p: W(0.2, -2.6, 1.0), l: W(0, 0, 1.1), fov: 40, lines: [1, 0, W(0, 0, 1.1)] })],
    [18.6001, 20.6, 'Collision', (s, k) => ({ p: W(-25, -31, mix(12, 13.5, k)), l: W(0, 0, 1.0), fov: 44, rays: [W(0, 0, 1.5), 0.6 * (1 - k)] })],
    [20.6, 22.0, 'Mist', (s, k) => ({ p: W(mix(2.5, 3.0, k), -2.2, 0.8), l: W(8.2, 0.3, 1.2), fov: 38, rays: ['sun', 0.5] })],
    [22.0, 22.6, 'Flash step', (s) => ({ p: W(3.0, 2.6, 1.35), l: W(8.2, 0.3, 1.25), fov: 40 })],
    [22.6, 23.5, 'Back to back', (s) => ({ p: W(9.6, -8.5, 1.2), l: W(9.6, -0.2, 1.0), fov: 36 })],
    [23.5, 24.6, 'Cut', (s, k) => { const h = rivalRig.headPos(); return { p: h.clone().addScaledVector(ahead(rs.face), mix(0.62, 0.72, k)).addScaledVector(sideOf(rs.face), 0.2).add(V(0, -0.03, 0)), l: h.clone().add(V(0, -0.02, 0)), fov: 32, dof: [0.66, 0.3, 7] }; }],
    [24.6, 25.2, 'Settled', (s, k) => { const h = heroRig.headPos(); return { p: h.clone().addScaledVector(ahead(hs.face), 0.7).addScaledVector(sideOf(hs.face), -0.25).add(V(0, -0.02, 0)), l: h.clone().add(V(0, -0.02, 0)), fov: 32, dof: [0.72, 0.35, 7] }; }],
    [25.2, END_S + 1, 'Settled', (s, k) => { const e = eio(seg(s, 25.2, 29.5)); return { p: W(mix(15, 21, e), mix(-3, -16, e), mix(1.4, 10, e)), l: W(mix(10, 9, e), 0, mix(1.0, 0.6, e)), fov: mix(42, 48, e), rays: ['sun', 0.35 * e] }; }],
  ].map(([s0, s1, name, fn]) => ({ s0, s1, name, fn }));
  const CALLOUTS = [
    { s0: 0.5, s1: 2.9, jp: '山湖の決闘', en: 'The Duel at Mountain Lake', kind: 'title' },
    { s0: 14.0, s1: 14.88, jp: '紫電槍', en: 'Shiden-sō · Violet Lightning Spear', kind: 'bolt' },
    { s0: 16.6, s1: 17.38, jp: '颶風掌', en: 'Gufū-shō · Hurricane Palm', kind: 'wind' },
    { s0: 22.62, s1: 23.48, jp: '一閃', en: 'Issen · A Single Flash', kind: 'flash' },
    { s0: 26.0, s1: END_S + 1, jp: '決着', en: 'Settled', kind: 'end' },
  ];

  /* ---------------------------------------------------------------- evaluate one frame */
  const project = (p) => { tmp.copy(p).project(camera); return { x: tmp.x * 0.5 + 0.5, y: tmp.y * 0.5 + 0.5, front: tmp.z < 1 }; };
  const decaySum = (list, T) => list.reduce((a, x) => (T >= x.T ? a + x.amt * (x.sustain && T < x.sustain ? 1 : Math.exp(-(T - (x.sustain && T >= x.sustain ? x.sustain : x.T)) / x.decay)) : a), 0);
  let lastT = -1, lastS = 0;
  function evaluate(T, dtReal = 1 / 30) {
    T = clamp(T, 0, DURATION);
    const s = remap(T);                                                                  // full-rate motion: smooth, with smear frames on the fast limbs
    const jumped = Math.abs(T - lastT) > 0.25 || T < lastT, dS = clamp(s - lastS, 0, 1 / 15); lastT = T; lastS = s;
    heroAt(s, hs); rivalAt(s, rs);
    for (const [st, other, rig, out, faceFn] of [[hs, rs, heroRig, ctx.hero, heroFace], [rs, hs, rivalRig, ctx.rival, rivalFace]]) {
      Object.assign(out, { x: st.x, y: st.y, z: st.z, facing: st.face, speed: st.speed, phase: st.phase, air: st.air, act: st.act, shout: st.shout, wind: st.wind, windX: st.windX, windZ: st.windZ,
        expr: faceFn(s), look: { x: other.x, y: other.y + 1.56, z: other.z } });
      rig.setVisible(st.vis);
      if (jumped) rig.reset(out, s); else rig.update(out, dS, s);                         // story time drives cloth and springs, so hit-stops hold them still
    }
    U.uChar.value.set(hs.x, hs.z, 0, Math.max(hs.y, 0));
    // camera
    const shot = SHOTS.find((x) => s >= x.s0 && s < x.s1) || SHOTS[SHOTS.length - 1];
    const c = shot.fn(s, seg(s, shot.s0, shot.s1));
    let amp = 0; for (const x of shakes) if (T >= x.T) amp += x.amp * Math.exp(-(T - x.T) * x.decay);
    const sx = vnoise1(T * 31) * amp, sy = vnoise1(T * 37 + 9) * amp, sr = vnoise1(T * 23 + 4) * amp * 0.08;
    const ground = Math.max(groundAt(c.p.x, c.p.z), 0) + 0.25;
    camera.position.set(c.p.x, Math.max(c.p.y, ground), c.p.z);
    camera.up.set(0, 1, 0); camera.lookAt(c.l);
    camera.translateX(sx * 0.35); camera.translateY(sy * 0.35); camera.rotateZ(sr + (c.roll || 0));
    if (camera.fov !== c.fov) { camera.fov = c.fov; camera.updateProjectionMatrix(); }
    camera.updateMatrixWorld();
    // post
    const P = post;
    P.uLetter.value = eio(seg(T, 0, 0.8));
    let imp = 0, mode = 0;
    for (const f of FREEZES) { const k = Math.floor((T - f.r) * 24); if (k >= 0 && k < f.imp.length) { imp = 1; mode = f.imp[k]; } }
    P.uImpact.value = imp; P.uImpactMode.value = mode;
    const focus = c.lines && c.lines[2] ? project(c.lines[2]) : { x: 0.5, y: 0.5 };
    P.uFocus.value.set(focus.x, focus.y);
    P.uSpeed.value = c.lines ? c.lines[0] : 0; P.uSpeedMode.value = c.lines ? c.lines[1] : 0;
    if (c.lines && c.lines[1] === 1) { const a = project(W(0, 0, 1)), b = project(W(1, 0, 1)); P.uSpeedDir.value.set(b.x - a.x, b.y - a.y).normalize(); }
    if (imp) { P.uSpeed.value = Math.max(P.uSpeed.value, 0.9); P.uSpeedMode.value = 0; }
    const fl = flashes.filter((x) => T >= x.T).map((x) => ({ a: x.amt * Math.exp(-(T - x.T) / x.decay), c: x.col })).sort((a, b) => b.a - a.a)[0];
    P.uFlash.value.set(fl ? fl.c[0] : 1, fl ? fl.c[1] : 1, fl ? fl.c[2] : 1, fl ? fl.a : 0);
    P.uCA.value = decaySum(cas, T) + 0.0015;
    P.uZoom.value = imp ? 0 : Math.min(decaySum(zooms, T), 0.2);
    let si = 0;
    for (const x of shocks) {
      const age = T - x.T; if (age < 0 || age > x.life || si > 2) continue;
      const pp = project(x.pos); if (!pp.front) continue;
      P.uShock.value[si++].set(pp.x, pp.y, age * x.speed, x.str * (1 - age / x.life));
    }
    for (; si < 3; si++) P.uShock.value[si].w = 0;
    if (c.dof) P.uDof.value.set(c.dof[0], c.dof[1], c.dof[2]); else P.uDof.value.z = 0;
    if (c.rays && c.rays[1] > 0.01) {
      const src = c.rays[0] === 'sun' ? camera.position.clone().addScaledVector(U.uSunDir.value, 500) : c.rays[0], pp = project(src);
      P.uRays.value.set(pp.x, pp.y, pp.front ? c.rays[1] : 0); P.uRayCol.value.set(1, 0.97, 0.9);
    } else P.uRays.value.z = 0;
    P.uImpactDepth.value = camera.position.distanceTo(V(hs.x, 1, hs.z)) + 6;
    // the world dims while power gathers
    const dim = 1 - 0.38 * eio(seg(s, 12.7, 13.6)) * (1 - eio(seg(s, 18.6, 19.6)));
    ctx.grade({ sun: dim, sky: mix(1, 0.72, 1 - dim), sat: mix(1, 0.88, (1 - dim) / 0.38), contrast: mix(1, 1.08, (1 - dim) / 0.38) });
    // callouts
    const cl = CALLOUTS.find((x) => s >= x.s0 && s < x.s1);
    ctx.callout(cl ? { ...cl, k: seg(s, cl.s0, cl.s1), age: s - cl.s0, left: cl.s1 - s } : null);
    return { s, shot: shot.name };
  }

  return { DURATION, END_S, build, evaluate, remap, sfx, shots: SHOTS.map((x) => ({ name: x.name, T: toReal(x.s0) })), freezes: FREEZES };
};
