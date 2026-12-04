/* Procedural sound design: every sound is synthesized with Web Audio from noise and oscillators.
   The same event list drives live playback and an offline render (for the MP4's audio track),
   and all randomness is seeded so both sound identical.
   Event: { t: seconds on the fight clock, type, dur?, size?, gain?, seed? } */
window.createSFX = function () {
  function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  const noiseCache = new WeakMap();
  function noise(ac) {
    if (noiseCache.has(ac)) return noiseCache.get(ac);
    const n = ac.sampleRate * 2, b = ac.createBuffer(1, n, ac.sampleRate), d = b.getChannelData(0), R = rng(99);
    for (let i = 0; i < n; i++) d[i] = R() * 2 - 1;
    noiseCache.set(ac, b); return b;
  }

  function schedule(ac, out, events, from = 0) {
    const nb = noise(ac), now = ac.currentTime + 0.03, base = now - from;
    const src = (t, dur, off = 0) => { const s = ac.createBufferSource(); s.buffer = nb; s.loop = true; s.start(t, off % 1.9); s.stop(t + dur + 0.05); return s; };
    const gain = (v = 0) => { const g = ac.createGain(); g.gain.value = v; return g; };
    const filt = (type, f, Q = 0.7) => { const b = ac.createBiquadFilter(); b.type = type; b.frequency.value = f; b.Q.value = Q; return b; };
    const env = (g, t, a, peak, d) => { g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(peak, t + a); g.gain.exponentialRampToValueAtTime(0.0001, t + a + d); };
    const chain = (...nodes) => { for (let i = 0; i < nodes.length - 1; i++) nodes[i].connect(nodes[i + 1]); return nodes[nodes.length - 1]; };
    const osc = (type, f, t, dur) => { const o = ac.createOscillator(); o.type = type; o.frequency.setValueAtTime(f, t); o.start(t); o.stop(t + dur + 0.05); return o; };
    const shaper = (k) => { const w = ac.createWaveShaper(), c = new Float32Array(1024); for (let i = 0; i < 1024; i++) { const x = i / 512 - 1; c[i] = Math.tanh(x * k); } w.curve = c; return w; };

    const R = {
      ambience(t, e) {
        const g = gain(); g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(e.gain || 0.05, t + 1.5); g.gain.setValueAtTime(e.gain || 0.05, t + e.dur - 1.5); g.gain.linearRampToValueAtTime(0.0001, t + e.dur);
        chain(src(t, e.dur, 0.3), filt('lowpass', 520), g, out);
        const g2 = gain(0.012), lfo = osc('sine', 0.13, t, e.dur), lg = gain(500); chain(lfo, lg); const bp = filt('bandpass', 1100, 2); lg.connect(bp.frequency);
        chain(src(t, e.dur, 0.9), bp, g2, out);
      },
      whoosh(t, e) {
        const d = e.dur || 0.5, bp = filt('bandpass', 300, 1.4), g = gain();
        bp.frequency.setValueAtTime(260, t); bp.frequency.exponentialRampToValueAtTime(2600, t + d * 0.45); bp.frequency.exponentialRampToValueAtTime(420, t + d);
        g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(e.gain || 0.5, t + d * 0.45); g.gain.exponentialRampToValueAtTime(0.0001, t + d);
        chain(src(t, d, t * 3.1), bp, g, out);
      },
      impact(t, e) {
        const k = e.size || 1;
        const o = osc('sine', 150, t, 0.6 * k), og = gain(); o.frequency.exponentialRampToValueAtTime(38, t + 0.28 * k); env(og, t, 0.002, 0.9 * Math.min(k, 1.4), 0.45 * k); chain(o, og, out);
        const ng = gain(); env(ng, t, 0.001, 0.55 * k, 0.16 * k); chain(src(t, 0.4 * k, t * 5.7), filt('highpass', 700), ng, out);
        const cg = gain(); env(cg, t, 0.001, 0.35, 0.05); chain(src(t, 0.1, t * 2.3), filt('bandpass', 3200, 1.5), cg, out);
      },
      boom(t, e) {
        const o = osc('sine', 72, t, 3), og = gain(); o.frequency.exponentialRampToValueAtTime(22, t + 2.4); env(og, t, 0.004, 1.2, 2.6); chain(o, og, out);
        const ng = gain(); env(ng, t, 0.01, 0.9, 3.6); chain(src(t, 4, 0.7), filt('lowpass', 380), ng, out);
        const cg = gain(); env(cg, t, 0.001, 0.7, 0.5); chain(src(t, 0.8, 1.3), filt('highpass', 400), shaper(4), cg, out);
        const hg = gain(); env(hg, t + 0.05, 0.3, 0.18, 2.2); chain(src(t, 3, 0.2), filt('bandpass', 1800, 0.6), hg, out);   // hiss of falling water
      },
      crackle(t, e) {
        const Rr = rng(e.seed || 7), n = Math.floor(e.dur * (e.rate || 42));
        for (let i = 0; i < n; i++) {
          const tt = t + Rr() * e.dur, g = gain(); env(g, tt, 0.001, (0.05 + 0.25 * Rr()) * (e.gain || 1), 0.015 + 0.05 * Rr());
          chain(src(tt, 0.1, Rr() * 1.8), filt('highpass', 1800 + 3000 * Rr()), g, out);
        }
        const buzz = osc('sawtooth', 96, t, e.dur), bg = gain(), trem = osc('sine', 23, t, e.dur), tg = gain(0.03);
        bg.gain.setValueAtTime(0.0001, t); bg.gain.linearRampToValueAtTime(0.06 * (e.gain || 1), t + 0.3); bg.gain.setValueAtTime(0.06 * (e.gain || 1), t + e.dur - 0.2); bg.gain.linearRampToValueAtTime(0.0001, t + e.dur);
        chain(trem, tg); tg.connect(bg.gain); chain(buzz, filt('bandpass', 900, 3), bg, out);
      },
      wind(t, e) {
        const bp = filt('bandpass', 380, 0.8), g = gain();
        bp.frequency.setValueAtTime(380, t); bp.frequency.exponentialRampToValueAtTime(e.top || 1400, t + e.dur * 0.85);
        g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(e.gain || 0.35, t + e.dur * 0.75); g.gain.setValueAtTime(e.gain || 0.35, t + e.dur * 0.92); g.gain.linearRampToValueAtTime(0.0001, t + e.dur);
        chain(src(t, e.dur, t * 1.7), bp, g, out);
        const w = osc('sine', 600, t, e.dur), wg = gain(); w.frequency.exponentialRampToValueAtTime(1500, t + e.dur); wg.gain.setValueAtTime(0.0001, t); wg.gain.linearRampToValueAtTime(0.02, t + e.dur * 0.8); wg.gain.linearRampToValueAtTime(0.0001, t + e.dur); chain(w, wg, out);
      },
      charge(t, e) {
        const lp = filt('lowpass', 250, 4), g = gain();
        lp.frequency.setValueAtTime(250, t); lp.frequency.exponentialRampToValueAtTime(3200, t + e.dur);
        g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(e.gain || 0.12, t + e.dur * 0.9); g.gain.linearRampToValueAtTime(0.0001, t + e.dur);
        for (const f of [e.f || 110, (e.f || 110) * 1.012, (e.f || 110) * 1.5]) { const o = osc('sawtooth', f, t, e.dur); o.frequency.exponentialRampToValueAtTime(f * 2, t + e.dur); chain(o, lp); }
        chain(lp, g, out);
      },
      splash(t, e) {
        const k = e.size || 1, g = gain(); env(g, t, 0.004, 0.45 * k, 0.32 * k); chain(src(t, 0.6 * k, t * 4.1), filt('bandpass', 1300, 0.6), g, out);
        const Rr = rng(e.seed || 3);
        for (let i = 0; i < 5 * k; i++) { const tt = t + 0.05 + Rr() * 0.4 * k, o = osc('sine', 1300 + Rr() * 1600, tt, 0.06), og = gain(); o.frequency.exponentialRampToValueAtTime(700, tt + 0.05); env(og, tt, 0.001, 0.05, 0.05); chain(o, og, out); }
      },
      slash(t, e) {
        const g = gain(); env(g, t, 0.002, 0.5, 0.14); chain(src(t, 0.25, t * 6.3), filt('highpass', 3200), g, out);
        const o = osc('sine', 2900, t, 1.0), og = gain(); o.frequency.exponentialRampToValueAtTime(1900, t + 0.8); env(og, t, 0.002, 0.12, 0.8); chain(o, og, out);
      },
      sting(t, e) {
        for (const [f, a] of [[660, 0.09], [990, 0.06], [1320, 0.035]]) { const o = osc('sine', f, t, e.dur || 2.4), og = gain(); env(og, t, 0.02, a, (e.dur || 2.4) - 0.05); chain(o, og, out); }
      },
    };
    for (const ev of events) {
      let t = base + ev.t, e = ev;
      if (ev.dur && ev.t < from) { const left = ev.dur - (from - ev.t); if (left < 0.1) continue; t = now; e = { ...ev, dur: left }; }
      else if (t < now - 0.02) continue;
      R[e.type] && R[e.type](Math.max(t, now), e);
    }
  }

  // master bus: glue compressor into a fast brickwall limiter, so impacts hit hard without clipping
  function bus(ctx) {
    const comp = ctx.createDynamicsCompressor(); comp.threshold.value = -14; comp.ratio.value = 4;
    const lim = ctx.createDynamicsCompressor(); lim.threshold.value = -4; lim.knee.value = 0; lim.ratio.value = 20; lim.attack.value = 0.001; lim.release.value = 0.12;
    const g = ctx.createGain(); g.gain.value = 0.62; g.connect(comp); comp.connect(lim); lim.connect(ctx.destination);
    return g;
  }
  let ac = null, session = null;
  return {
    play(events, from) {
      try {
        if (!ac) ac = new (window.AudioContext || window.webkitAudioContext)();
        if (ac.state === 'suspended') ac.resume();
        this.stop();
        session = bus(ac);
        schedule(ac, session, events, from);
      } catch (err) { /* sound is optional */ }
    },
    stop() { if (session) { try { session.disconnect(); } catch (err) { /* already gone */ } session = null; } },
    // offline render to a 16-bit stereo WAV, returned as base64
    async renderWav(events, duration, rate = 44100) {
      const off = new OfflineAudioContext(2, Math.ceil(duration * rate), rate);
      schedule(off, bus(off), events, 0);
      const buf = await off.startRendering(), n = buf.length, L = buf.getChannelData(0), Rc = buf.getChannelData(1);
      const out = new DataView(new ArrayBuffer(44 + n * 4)); let o = 0;
      const str = (s) => { for (const ch of s) out.setUint8(o++, ch.charCodeAt(0)); };
      str('RIFF'); out.setUint32(o, 36 + n * 4, true); o += 4; str('WAVEfmt '); out.setUint32(o, 16, true); o += 4;
      out.setUint16(o, 1, true); o += 2; out.setUint16(o, 2, true); o += 2; out.setUint32(o, rate, true); o += 4; out.setUint32(o, rate * 4, true); o += 4;
      out.setUint16(o, 4, true); o += 2; out.setUint16(o, 16, true); o += 2; str('data'); out.setUint32(o, n * 4, true); o += 4;
      for (let i = 0; i < n; i++) { out.setInt16(o, Math.max(-1, Math.min(1, L[i])) * 32767, true); o += 2; out.setInt16(o, Math.max(-1, Math.min(1, Rc[i])) * 32767, true); o += 2; }
      const bytes = new Uint8Array(out.buffer); let bin = '';
      for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
      return btoa(bin);
    },
  };
};
