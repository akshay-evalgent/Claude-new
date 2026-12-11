#!/usr/bin/env bash
# Rebuild one of the Remotion shorts. usage: build_short.sh <dn|fx|bx|tg|hb|pp|ic|hi|mg|xt|yc|rd|af>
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
  ic) COMP=Ice;     N=1048; SLUG=why-ice-is-slippery;                    FIRST="Everything you were taught about why ice is slippery is probably wrong." ;;
  hi) COMP=Hibernate; N=987; SLUG=what-if-humans-could-hibernate;        FIRST="What if you could sleep from November to April without eating a single bite?" ;;
  mg) COMP=Mind;    N=1014; SLUG=play-video-games-with-your-mind;        FIRST="No controller." ;;
  xt) COMP=Tree;    N=968;  SLUG=why-cats-attack-christmas-trees;        FIRST="Your cat isn't trying to ruin Christmas." ;;
  yc) COMP=Yule;    N=1035; SLUG=the-yule-cat;                           FIRST="In Iceland, there's a giant cat," ;;
  rd) COMP=Reindeer; N=1090; SLUG=why-reindeer-eyes-turn-blue;           FIRST="Santa's reindeer have blue eyes," ;;
  af) COMP=Foil;    N=970;  SLUG=why-cats-hate-aluminium-foil;           FIRST="Most cats freak out over foil," ;;
  *) echo "unknown key: $KEY" >&2; exit 1 ;;
esac
SPEED=0.9; case $KEY in tg|hb) SPEED=0.85 ;; esac
S="$P/../$SLUG"; WORK="${WORK:-$S/build}"; mkdir -p "$WORK/sounds" "$WORK/fonts" "$WORK/stems"
DUR=$(python3 -c "print(round($N/30, 6))")

# 0. Real sound effects: Freesound previews (CC0, plus two CC BY 4.0 MRI recordings and two CC BY 4.0 YLE reindeer
#    recordings), a BigSoundBank room tone,
#    and a Yellowstone grizzly recording from the U.S. National Park Service (public domain)
[ -s "$WORK/sounds/2387.wav" ] || curl -sSL -o "$WORK/sounds/2387.wav" "https://bigsoundbank.com/UPLOAD/bwf-en/2387.wav"
for p in 719/719637_15601358 719/719636_15601358 855/855844_5287430 352/352719_6513636 257/257713_4028838 391/391448_7280678 \
         627/627793_1038119 157/157778_739478 626/626659_10360787 112/112846_1965075 801/801960_5287430 502/502051_8644110 271/271010_2276808 \
         439/439280_954919 429/429129_4437257 261/261473_3474310 471/471903_3248005 848/848385_9619518 \
         334/334215_4290188 459/459447_5324256 465/465450_4596196 742/742620_13724895 466/466211_9855691 440/440866_1751509 22/22973_57789 418/418160_8165240 \
         844/844503_5287430 461/461180_9676429 467/467080_9801024 213/213347_2737063 764/764684_16538157 257/257349_1951924 511/511967_8472935 \
         843/843098_17358115 850/850104_18444603 668/668825_14585550 843/843665_12419669 637/637486_612689 855/855106_71257 832/832062_14023482 423/423512_8326967 200/200336_3159560 \
         659/659927_13767047 436/436528_8938826 364/364712_2531187 496/496131_10765102 525/525268_2456299 \
         563/563745_4980667 488/488508_9195864 420/420392_8376753 675/675895_2524442 168/168712_853134 737/737896_13973196 593/593623_12589944 \
         262/262635_3175560 546/546871_4803028 818/818918_15684938 260/260707_4539217 779/779044_10900574 \
         432/432997_897016 457/457767_9570326 393/393843_3082984 580/580931_10842165 616/616836_97550 243/243638_3557295 417/417532_2530593 \
         524/524286_3248005 131/131302_2394357 \
         740/740413_14631530 535/535545_9771749 390/390450_6931751 502/502653_7729311 347/347174_6324381 427/427455_7137780 708/708208_14710317 \
         442/442835_1042209 336/336851_3581276 336/336852_3581276 688/688301_14970017 682/682128_10938187 \
         210/210886_3844637 673/673770_14700104 863/863322_262 538/538891_50975 498/498845_10807806 850/850103_18444603 850/850110_18444603 \
         412/412017_3652520 345/345983_4205952 71/71273_71257 532/532191_9735871 366/366159_6725579 117/117136_732072 448/448196_1420533 \
         543/543385_9067890 437/437971_2524442 505/505487_9681424 242/242867_950925 219/219499_4056007 463/463789_7805928 121/121762_919749 \
         250/250314_4415905 398/398430_3862281 264/264205_4521595 334/334694_4415905 835/835787_18186550 146/146963_2580450 205/205165_2328350; do
  id=$(basename "$p" | cut -d_ -f1)
  [ -s "$WORK/sounds/fs$id.wav" ] || { curl -sSL -o "$WORK/sounds/fs$id.mp3" "https://cdn.freesound.org/previews/$p-hq.mp3" && ffmpeg -nostdin -v error -y -i "$WORK/sounds/fs$id.mp3" -ac 2 -ar 48000 "$WORK/sounds/fs$id.wav"; }
done
[ -s "$WORK/sounds/nps_griz_voc.wav" ] || { curl -sSL -o "$WORK/sounds/nps_griz_voc.mp3" "https://www.nps.gov/nps-audiovideo/legacy/mp3/imr/avElement/yell-YELLGrizzlyBearVocalizations20160520Android1.mp3" && ffmpeg -nostdin -v error -y -i "$WORK/sounds/nps_griz_voc.mp3" -ac 2 -ar 48000 "$WORK/sounds/nps_griz_voc.wav"; }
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

# 2. Frames: Remotion renders the composition (R3F + drei + postprocessing) with software WebGL. Software WebGL draws on one core
#    per browser, so WORKERS browsers (default 4, one per core) each render their own range of frames. About 1-1.5 hours on
#    4 cores. Resumable: frames that exist are skipped.
(cd "$P" && npm ci --silent)
W=${WORKERS:-4}; STEP=$(( (N + W - 1) / W ))
for k in $(seq 0 $((W - 1))); do A0=$((k * STEP)); B0=$(( (k + 1) * STEP - 1 )); [ $B0 -ge $N ] && B0=$((N - 1))
  (cd "$P" && node scripts/render.mjs "$COMP" "$WORK/frames" 20 1 $A0 $B0) & sleep 20; done; wait

# 3. Music (16 bars) + real sound effects + voice, mastered to about -11.5 LUFS (no fade at the end: the loop)
MIX=mix_cats3.py; case $KEY in ic|hi|mg) MIX=mix_n3.py ;; xt|yc|rd|af) MIX=mix_xmas.py ;; esac
python3 "$P/audio/$MIX" "$WORK/vo.wav" "$WORK/sounds" "$S/words.json" "$WORK/mix_raw.wav" "$WORK/stems" "$KEY"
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
