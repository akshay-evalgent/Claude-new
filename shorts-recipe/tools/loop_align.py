"""loop_align.py <full.wav> <script.txt> <n_first_words> <outdir> [prompt_start prompt_end "prompt line 1\\Nline 2"]
Times each script word with faster-whisper, finds where the voice starts repeating the opening (the loop point), cuts vo.wav there
and writes words.json, captions.ass (1-3 word chunks + the share prompt) and captions.srt into outdir. Prints N (frames at 30 fps)."""
import sys, json, re, difflib, numpy as np, soundfile as sf
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from captions import chunk, ts, ASS_HEADER, load_audio
from faster_whisper import WhisperModel
wav, script, nfirst, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
toks = open(script).read().split()
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower().replace('’', "'"))
m = WhisperModel('small.en', device='cpu', compute_type='int8')
segs, _ = m.transcribe(load_audio(wav), word_timestamps=True)
ww = [{'w': w.word.strip(), 's': w.start, 'e': w.end} for s in segs for w in s.words]
# align script tokens (+ the repeated opening) to whisper words
full = toks + toks[:nfirst]
sm = difflib.SequenceMatcher(a=[norm(t) for t in full], b=[norm(w['w']) for w in ww], autojunk=False)
tim = [None] * len(full)
for a0, b0, n in sm.get_matching_blocks():
    for k in range(n): tim[a0 + k] = (ww[b0 + k]['s'], ww[b0 + k]['e'])
# fill gaps by interpolation
known = [i for i, x in enumerate(tim) if x]
for i in range(len(full)):
    if tim[i] is None:
        lo = max([j for j in known if j < i], default=None); hi = min([j for j in known if j > i], default=None)
        s = tim[lo][1] if lo is not None else 0; e = tim[hi][0] if hi is not None else s + 0.3
        k0 = i - (lo if lo is not None else -1); kn = (hi if hi is not None else len(full)) - (lo if lo is not None else -1)
        tim[i] = (s + (e - s) * (k0 - 1) / kn, s + (e - s) * k0 / kn)
miss = len(full) - len(known)
loop_t = tim[len(toks)][0] - 0.04          # just before the repeated first word
N = int(np.floor(loop_t * 30)); dur = N / 30
a, sr = sf.read(wav); a = a[:int(dur * sr)].copy(); f = int(0.006 * sr); a[-f:] *= np.linspace(1, 0, f)
sf.write(f'{out}/vo.wav', a.astype(np.float32), sr)
words = [{'i': i, 'w': toks[i], 's': round(tim[i][0], 2), 'e': round(min(tim[i][1], dur), 2)} for i in range(len(toks))]
json.dump(words, open(f'{out}/words.json', 'w'))
ch = chunk([dict(w) for w in words], 3); lines = []; srt = []
for i, c in enumerate(ch):
    s = c[0]['s']; e = ch[i + 1][0]['s'] if i + 1 < len(ch) else dur
    txt = ' '.join(w['w'] for w in c).rstrip('.,;:')
    lines.append(f'Dialogue: 0,{ts(s)},{ts(e)},Short,,0,0,0,,{txt}')
    st = lambda t: f'{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d},{int(round((t % 1) * 1000)) % 1000:03d}'
    srt.append(f'{i + 1}\n{st(s)} --> {st(e)}\n{txt}\n')
hdr = ASS_HEADER.format(font='Nunito ExtraBold', size=74, margin_v=384).rstrip('\n').replace('\n\n[Events]', '\nStyle: Prompt,Nunito ExtraBold,56,&H00FFFFFF,&H00FFFFFF,&H50000000,&H8C000000,-1,0,0,0,100,100,0,0,1,2.0,3,8,90,90,600,1\n\n[Events]') + '\n'
if len(sys.argv) > 7:
    lines.append(f'Dialogue: 1,{ts(float(sys.argv[5]))},{ts(float(sys.argv[6]))},Prompt,,0,0,0,,{{\\fad(300,250)}}{sys.argv[7]}')
open(f'{out}/captions.ass', 'w').write(hdr + '\n'.join(lines) + '\n'); open(f'{out}/captions.srt', 'w').write('\n'.join(srt))
print(f'N={N} dur={dur:.3f} unmatched={miss} whisper_words={len(ww)}')
for w in words: print(f"{w['s']:6.2f} {w['w']}", end=' |')
print()
