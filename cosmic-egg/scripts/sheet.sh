#!/bin/bash
# usage: scripts/sheet.sh out.jpg cols file1 file2 ...   (tiles frames into a labelled contact sheet)
out=$1; cols=$2; shift 2
args=(); n=0; f=""
for x in "$@"; do args+=(-i "$x"); name=$(basename "$x" .jpg)
  f+="[$n:v]scale=384:-1,drawtext=text='$name':x=8:y=8:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.6[v$n];"; n=$((n+1)); done
rows=$(( (n + cols - 1) / cols )); lay=""
for ((i=0;i<n;i++)); do lay+="$(( (i % cols) * 384 ))_$(( (i / cols) * 672 ))|"; done
ins=""; for ((i=0;i<n;i++)); do ins+="[v$i]"; done
ffmpeg -loglevel error -y "${args[@]}" -filter_complex "${f}${ins}xstack=inputs=$n:layout=${lay%|}:fill=black" -q:v 3 "$out"
