"""voice.py <script.txt> <first words> <out.wav> : Kokoro am_fenrir at 0.9, script read on into its own opening words (for the loop)."""
import sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
import os
W = os.environ.get('KOKORO_DIR', '.')   # kokoro-v1.0.onnx and voices-v1.0.bin (github.com/thewh1teagle/kokoro-onnx releases)
text = open(sys.argv[1]).read().strip() + " " + sys.argv[2]
k = Kokoro(f"{W}/kokoro-v1.0.onnx", f"{W}/voices-v1.0.bin")
a, sr = k.create(text, voice="am_fenrir", speed=0.9, lang="en-us")
idx = np.where(np.abs(a) > 0.01 * np.abs(a).max())[0]; a = a[max(idx[0] - int(0.03 * sr), 0):]
sf.write(sys.argv[3], a.astype(np.float32), sr); print(sys.argv[3], len(a) / sr, 's')
