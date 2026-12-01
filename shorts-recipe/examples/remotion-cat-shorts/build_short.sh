#!/usr/bin/env bash
# Rebuild one of the Remotion cat shorts. usage: build_short.sh <dn|fx|bx|tg|hb|pp>
# Needs: node 20+, python3, ffmpeg, curl, a chrome-headless-shell binary in $CHROME,
# pip packages: kokoro-onnx soundfile scipy numpy.
set -euo pipefail
KEY=$1; P="$(cd "$(dirname "$0")" && pwd)"
case $KEY in
  dn) COMP=Donut;   N=893;  SLUG=why-cats-sleep-curled-up-like-a-donut; FIRST="Your cat isn't just sleeping in a donut." ;;
  fx) COMP=Flehmen; N=962;  SLUG=why-cats-make-that-face-at-your-shoes;  FIRST="That face your cat makes after smelling your shoes" ;;
  bx) COMP=Boxes;   N=1012; SLUG=why-cats-sit-in-boxes;                  FIRST="Cats love boxes so much" ;;
  tg) COMP=Tongue;  N=995;  SLUG=why-a-cats-tongue-feels-like-sandpaper; FIRST="Your cat's tongue is covered in tiny hooks." ;;
  hb) COMP=Headbutt; N=936; SLUG=why-cats-headbutt-you;                  FIRST="When your cat headbutts you, it's not just being cute." ;;
  pp) COMP=Pupils;  N=1057; SLUG=why-cats-pupils-are-slits;              FIRST="Your cat's pupils can do something yours can't." ;;
esac
SPEED=0.9; case $KEY in tg|hb) SPEED=0.85 ;; esac
S="$P/../$SLUG"; WORK="${WORK:-$S/build}"; mkdir -p "$WORK/sounds" "$WORK/fonts" "$WORK/stems"
DUR=$(python3 -c "print(round($N/30, 6))")

# 0. Real sound effects (all CC0): Freesound previews and a BigSoundBank room tone
[ -s "$WORK/sounds/2387.wav" ] || curl -sSL -o "$WORK/sounds/2387.wav" "https://bigsoundbank.com/UPLOAD/bwf-en/2387.wav"
for p in 719/719637_15601358 719/719636_15601358 855/855844_5287430 352/352719_6513636 257/257713_4028838 391/391448_7280678 \
         627/627793_1038119 157/157778_739478 626/626659_10360787 112/112846_1965075 801/801960_5287430 502/502051_8644110 271/271010_2276808 \
         439/439280_954919 429/429129_4437257 261/261473_3474310 471/471903_3248005 848/848385_9619518 \
         334/334215_4290188 459/459447_5324256 465/465450_4596196 742/742620_13724895 466/466211_9855691 440/440866_1751509 22/22973_57789 418/418160_8165240 \
         844/844503_5287430 461/461180_9676429 467/467080_9801024 213/213347_2737063 764/764684_16538157 257/257349_1951924 511/511967_8472935 \
         843/843098_17358115 850/850104_18444603 668/668825_14585550 843/843665_12419669 637/637486_612689 855/855106_71257 832/832062_14023482 423/423512_8326967 200/200336_3159560 \
         659/659927_13767047 436/436528_8938826 364/364712_2531187 496/496131_10765102 525/525268_2456299; do
  id=$(basename "$p" | cut -d_ -f1)
  [ -s "$WORK/sounds/fs$id.wav" ] || { curl -sSL -o "$WORK/sounds/fs$id.mp3" "https://cdn.freesound.org/previews/$p-hq.mp3" && ffmpeg -nostdin -v error -y -i "$WORK/sounds/fs$id.mp3" -ac 2 -ar 48000 "$WORK/sounds/fs$id.wav"; }
done
# 0b. Visual assets (Poly Haven, ambientCG, Smithsonian 3D, Sketchfab models via Objaverse) into public/
python3 "$P/scripts/fetch_assets.py"

# 1. Voiceover: Kokoro TTS (am_fenrir, speed 0.9) reads the script on into its own first words; cut at exactly N frames,
#    just before the repeated opening, so the last word flows into the first when the video loops.
if [ ! -f "$WORK/vo.wav" ]; then
  [ -f "$WORK/kokoro-v1.0.onnx" ] || curl -sSL -o "$WORK/kokoro-v1.0.onnx" https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
  [ -f "$WORK/voices-v1.0.bin" ] || curl -sSL -o "$WORK/voices-v1.0.bin" https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
  python3 - "$S/script.txt" "$WORK" "$FIRST" "$DUR" "$SPEED" <<'PY'
import sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
text = open(sys.argv[1]).read().strip() + " " + sys.argv[3]
w = sys.argv[2]; k = Kokoro(f"{w}/kokoro-v1.0.onnx", f"{w}/voices-v1.0.bin")
a, sr = k.create(text, voice="am_fenrir", speed=float(sys.argv[5]), lang="en-us")
idx = np.where(np.abs(a) > 0.01 * np.abs(a).max())[0]; a = a[max(idx[0] - int(0.03 * sr), 0):]
a = a[:int(float(sys.argv[4]) * sr)].copy(); f = int(0.006 * sr); a[-f:] *= np.linspace(1, 0, f)
sf.write(f"{w}/vo.wav", a.astype(np.float32), sr)
PY
fi

# 2. Frames: Remotion renders the composition (R3F + drei + postprocessing) with software WebGL, 3 tabs at once.
#    About 3 hours on 4 CPU cores. Resumable: chunks whose frames exist are skipped.
(cd "$P" && npm ci --silent)
(cd "$P" && node scripts/render.mjs "$COMP" "$WORK/frames" 60 3)

# 3. Music (16 bars) + real sound effects + voice, mastered to about -11.5 LUFS (no fade at the end: the loop)
python3 "$P/audio/mix_cats3.py" "$WORK/vo.wav" "$WORK/sounds" "$S/words.json" "$WORK/mix_raw.wav" "$WORK/stems" "$KEY"
M=$(ffmpeg -nostdin -hide_banner -i "$WORK/mix_raw.wav" -af "volume=7dB,alimiter=limit=0.85:attack=3:release=60:level=false,loudnorm=I=-11:TP=-1.0:LRA=6:print_format=json" -f null - 2>&1 | python3 -c "
import sys, json
s=sys.stdin.read(); j=json.loads(s[s.rindex('{'):s.rindex('}')+1]); print(j['input_i'], j['input_tp'], j['input_lra'], j['input_thresh'])")
set -- $M
ffmpeg -nostdin -v error -y -i "$WORK/mix_raw.wav" -af "volume=7dB,alimiter=limit=0.85:attack=3:release=60:level=false,loudnorm=I=-11:TP=-1.0:LRA=6:linear=true:measured_I=$1:measured_TP=$2:measured_LRA=$3:measured_thresh=$4,volume=-0.5dB" -ar 48000 -c:a pcm_s24le "$WORK/mix_master.wav"

# 4. Encode: captions + share prompt burned in, and a clean version (exactly N frames)
cp "$P/public/fonts/Nunito-ExtraBold.ttf" "$WORK/fonts/" 2>/dev/null || true
ffmpeg -nostdin -y -framerate 30 -i "$WORK/frames/f_%05d.jpg" -i "$WORK/mix_master.wav" -vf "ass=$S/captions.ass:fontsdir=$WORK/fonts,format=yuv420p" -c:v libx264 -preset slow -crf 20 -profile:v high -c:a aac -b:a 192k -af "apad=whole_dur=$DUR" -frames:v $N -t $DUR -movflags +faststart "$WORK/$SLUG.mp4"
ffmpeg -nostdin -y -framerate 30 -i "$WORK/frames/f_%05d.jpg" -i "$WORK/mix_master.wav" -vf "format=yuv420p" -c:v libx264 -preset slow -crf 20 -profile:v high -c:a aac -b:a 192k -af "apad=whole_dur=$DUR" -frames:v $N -t $DUR -movflags +faststart "$WORK/$SLUG-no-captions.mp4"
echo "done: $WORK/$SLUG.mp4"
