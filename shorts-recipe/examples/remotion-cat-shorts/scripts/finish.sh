#!/usr/bin/env bash
# finish.sh <xt|yc|rd|af> <framesDir> <workDir> <voDir> <soundsDir> : mix, master and encode a rendered short into its example folder
#   mix: music + real sound effects + voice (audio/mix_xmas.py), then a two-pass loudnorm to about -11 LUFS, then a limiter at 4x
#   oversampling (-4 dB, 1.2 dB pushed into it), so sharp clicks (crumpling foil) can't overshoot past 0 dB once encoded to AAC
#   video: the captioned short (captions.ass with the share prompt burned in) and a clean copy, exactly N frames each
set -euo pipefail
KEY=$1; FR=$2; W=$3; VO=$4; SND=$5; P="$(cd "$(dirname "$0")/.." && pwd)"
case $KEY in xt) N=968; SLUG=why-cats-attack-christmas-trees ;; yc) N=1035; SLUG=the-yule-cat ;;
  rd) N=1090; SLUG=why-reindeer-eyes-turn-blue ;; af) N=970; SLUG=why-cats-hate-aluminium-foil ;; *) echo "unknown key $KEY" >&2; exit 1 ;; esac
E="$P/../$SLUG"; mkdir -p "$W/stems" "$W/fonts" "$E/output"; DUR=$(python3 -c "print(round($N/30, 6))")
python3 "$P/audio/mix_xmas.py" "$VO/vo.wav" "$SND" "$VO/words.json" "$W/mix_raw.wav" "$W/stems" "$KEY"
M=$(ffmpeg -nostdin -hide_banner -i "$W/mix_raw.wav" -af "volume=7dB,alimiter=limit=0.85:attack=3:release=60:level=false,loudnorm=I=-11:TP=-1.0:LRA=6:print_format=json" -f null - 2>&1 | python3 -c "
import sys, json
s=sys.stdin.read(); j=json.loads(s[s.rindex('{'):s.rindex('}')+1]); print(j['input_i'], j['input_tp'], j['input_lra'], j['input_thresh'])")
set -- $M
ffmpeg -nostdin -v error -y -i "$W/mix_raw.wav" -af "volume=7dB,alimiter=limit=0.85:attack=3:release=60:level=false,loudnorm=I=-11:TP=-1.0:LRA=6:linear=true:measured_I=$1:measured_TP=$2:measured_LRA=$3:measured_thresh=$4,volume=0.7dB,aresample=192000,alimiter=limit=0.63:attack=0.5:release=40:level=false,aresample=48000" -ar 48000 -c:a pcm_s24le "$E/output/mix_master.wav"
cp "$P/public/fonts/Nunito-ExtraBold.ttf" "$W/fonts/"
ffmpeg -nostdin -v error -y -framerate 30 -i "$FR/f_%05d.jpg" -i "$E/output/mix_master.wav" -vf "ass=$E/captions.ass:fontsdir=$W/fonts,format=yuv420p" -c:v libx264 -preset slow -crf 20 -profile:v high -c:a aac -b:a 192k -af "apad=whole_dur=$DUR" -frames:v $N -t $DUR -movflags +faststart "$E/output/$SLUG.mp4"
ffmpeg -nostdin -v error -y -framerate 30 -i "$FR/f_%05d.jpg" -i "$E/output/mix_master.wav" -vf "format=yuv420p" -c:v libx264 -preset slow -crf 20 -profile:v high -c:a aac -b:a 192k -af "apad=whole_dur=$DUR" -frames:v $N -t $DUR -movflags +faststart "$E/output/$SLUG-no-captions.mp4"
ffmpeg -nostdin -hide_banner -i "$E/output/$SLUG.mp4" -af ebur128=peak=true -f null - 2>&1 | grep -E 'I:|Peak:' | tail -2
ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames,width,height -of csv=p=0 "$E/output/$SLUG.mp4"
echo "done: $E/output/$SLUG.mp4"
