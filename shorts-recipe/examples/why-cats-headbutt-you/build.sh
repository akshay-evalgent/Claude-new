#!/usr/bin/env bash
# Rebuild this short from source (see ../remotion-cat-shorts/build_short.sh for what each step does).
exec "$(cd "$(dirname "$0")" && pwd)/../remotion-cat-shorts/build_short.sh" hb
