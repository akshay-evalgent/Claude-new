#!/usr/bin/env bash
# Vertical re-cut of an episode from an edit list:  ./short.sh ep02-gta ../episodes/ep02-gta/short.json
set -euo pipefail
EP=${1:?episode}; EDL=${2:?edl json}
cd "$(dirname "$0")"
NAME=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1])).get('name','short'))" "$EDL")
OUT=out/${EP}_${NAME}
mkdir -p "$OUT"
node render.cjs "$EP" --edl "$EDL" --workers "${WORKERS:-3}"
python3 short_audio.py "out/$EP/cues.json" "$OUT/edl_map.json" "$OUT/mix.wav"
ffmpeg -y -loglevel error -f concat -safe 0 -i "$OUT/segments.txt" -c copy "$OUT/video.mp4"
STATS=$(ffmpeg -hide_banner -nostats -i "$OUT/mix.wav" -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
read -r II TP LRA TH OFF <<<"$(echo "$STATS" | python3 -c "import json,sys;d=json.load(sys.stdin);print(d['input_i'],d['input_tp'],d['input_lra'],d['input_thresh'],d['target_offset'])")"
ffmpeg -y -loglevel error -i "$OUT/video.mp4" -i "$OUT/mix.wav" \
  -af "loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=$II:measured_TP=$TP:measured_LRA=$LRA:measured_thresh=$TH:offset=$OFF:linear=true,aresample=192000,alimiter=limit=0.72:attack=1:release=60:level=false,aresample=48000" \
  -c:v copy -c:a aac -b:a 256k -ar 48000 -shortest -movflags +faststart "$OUT/${EP}_${NAME}.mp4"
ffmpeg -hide_banner -nostats -i "$OUT/${EP}_${NAME}.mp4" -af ebur128=peak=true:framelog=quiet -f null - 2>&1 | grep -E "^\s+(I|Peak):" || true
echo "done: $OUT/${EP}_${NAME}.mp4"
