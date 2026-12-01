#!/bin/sh
# usage: push.sh OUTDIR A B [A B ...]  -> one Kaggle CPU kernel per frame range
OUT=$1; shift
while [ $# -ge 2 ]; do
  d=$OUT/b2cpu-$1; mkdir -p $d
  sed "s/^A, B = 0, 0/A, B = $1, $2/" "$(dirname $0)/run.py" > $d/run.py
  cat > $d/kernel-metadata.json <<J
{"id": "akkikmr/shorts-b2cpu-$1", "title": "shorts-b2cpu-$1", "code_file": "run.py", "language": "python",
 "kernel_type": "script", "is_private": true, "enable_gpu": false, "enable_internet": true,
 "dataset_sources": ["akkikmr/shorts-ballast2-src"], "competition_sources": [], "kernel_sources": []}
J
  kaggle kernels push -p $d 2>&1 | tail -1
  shift 2
done
