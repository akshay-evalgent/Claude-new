"""Audio for a vertical re-cut (EDL short).

Voice + SFX are rebuilt for the whole episode, then cut to the EDL's source ranges (short fades at
every cut). Music is laid fresh and continuous across the short using the EDL's music cues, then
ducked under dialogue, so cuts never chop a melody.

Usage: python3 short_audio.py out/<ep>/cues.json out/<ep>_short/edl_map.json out/<ep>_short/mix.wav
"""
import json
import os
import sys

import numpy as np

import audio as A

SR = A.SR


def main(cues_path, map_path, out_path):
    C = json.load(open(cues_path))
    M = json.load(open(map_path))
    ep = os.path.basename(os.path.dirname(os.path.abspath(cues_path)))
    vodir = os.path.join(A.HERE, '..', 'episodes', ep, 'vo')
    n = int((C['duration'] + 1) * SR)
    voice, sfx = np.zeros(n), np.zeros(n)
    for line in C['lines']:
        p = os.path.join(vodir, line['vo']) if line.get('vo') else None
        if p and os.path.exists(p):
            A.add(voice, A.load_wav(p) * 0.85, line['t0'])
    for e in C['sfx']:
        x = A.real_sfx(e['name'])
        if x is None:
            fn = A.SFX.get(e['name'])
            if not fn:
                continue
            x = fn()
        A.add(sfx, x * e['vol'], e['t'])

    dur = M['duration']
    N = int(dur * SR) + SR
    v_out, s_out = np.zeros(N), np.zeros(N)
    fade = int(0.012 * SR)
    for sg in M['segments']:
        a, b, o = int(sg['srcStart'] * SR), int(sg['srcEnd'] * SR), int(sg['outStart'] * SR)
        for src, dst in ((voice, v_out), (sfx, s_out)):
            seg = src[a:b].copy()
            if len(seg) > 2 * fade:
                seg[:fade] *= np.linspace(0, 1, fade)
                seg[-fade:] *= np.linspace(1, 0, fade)
            dst[o:o + len(seg)] += seg[: max(0, min(len(seg), N - o))]

    # continuous music bed from the EDL cues
    music = np.zeros(N)
    cues = [(sg['outStart'], sg['music']) for sg in M['segments'] if sg.get('music')]
    for i, (t, cue) in enumerate(cues):
        if cue == 'stop':
            continue
        end = cues[i + 1][0] if i + 1 < len(cues) else dur
        seg = A.music_cue(cue, end - t + 0.4, A.hseed(cue) + i)
        f = np.ones(len(seg))
        nf = min(len(seg), int(0.35 * SR))
        f[-nf:] = np.linspace(1, 0, nf)
        f[: int(0.04 * SR)] = np.linspace(0, 1, int(0.04 * SR))
        A.add(music, seg * f, t)

    env = np.convolve(np.abs(v_out), np.ones(int(0.15 * SR)) / int(0.15 * SR), mode='same')
    duck = 1 - 0.55 * np.clip(env / 0.08, 0, 1)
    mix = v_out + s_out * 0.8 + music * 0.3 * duck
    mix = np.tanh(mix * 1.1) / 1.1
    mix = mix[: int(dur * SR)]
    st = np.stack([mix + music[: len(mix)] * 0.03, mix - music[: len(mix)] * 0.03], axis=1)
    st = st / max(1e-9, np.max(np.abs(st))) * 0.89
    import wave
    with wave.open(out_path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype('<i2').tobytes())
    print('wrote', out_path, f'{dur:.2f}s')


if __name__ == '__main__':
    main(*sys.argv[1:4])
