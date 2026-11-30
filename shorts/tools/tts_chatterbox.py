# Expressive voiceover with Chatterbox (MIT, Resemble AI). Each line is rendered separately and cached.
# Voice timbre comes from a short reference clip (we use Kokoro-generated reference voices, Apache-2.0).
# Usage: python tts_chatterbox.py <script.json> <out_dir> <refs_dir> [line_ids...]
import json, os, sys, time, torch, torchaudio as ta
torch.set_num_threads(4)
from chatterbox.tts import ChatterboxTTS
script, out, refs = sys.argv[1], sys.argv[2], sys.argv[3]
only = set(sys.argv[4:])
S = json.load(open(script)); os.makedirs(os.path.join(out, "lines"), exist_ok=True)
# voice casting: speaker -> (reference clip, exaggeration, cfg_weight)
CAST = S.get("chatterbox_cast") or {"N": [S.get("chatterbox_ref", "ref_am_michael.wav"), 0.55, 0.45]}
lines = [(sp, txt) for sp, txt in S["lines"]] if "cast" in S else [("N", l["text"]) for l in S["lines"]]
m = ChatterboxTTS.from_pretrained(device="cpu")
for i, (sp, txt) in enumerate(lines):
    fn = os.path.join(out, "lines", f"{i:02d}.wav")
    if (only and str(i) not in only) or (not only and os.path.exists(fn)): continue
    ref, ex, cfg = CAST[sp]
    t = time.time(); torch.manual_seed(1000 + i + 17 * len(only))
    wav = m.generate(txt, audio_prompt_path=os.path.join(refs, ref), exaggeration=ex, cfg_weight=cfg)
    ta.save(fn, wav, m.sr); print(f"line {i} [{sp}] {wav.shape[-1]/m.sr:.2f}s in {time.time()-t:.0f}s :: {txt[:50]}", flush=True)
