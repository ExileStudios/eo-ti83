#!/bin/sh
# Run a key script and print map + entity positions each second. Usage: trace.sh SCRIPT OUT.rgb
cd "$(dirname "$0")/.." || exit 1
MSYS_NO_PATHCONV=1 docker run --rm --cpus 1 -e DUMP=43772,152 -v "$(pwd -W 2>/dev/null || pwd):/w" ti83-tools:latest \
  /w/build/harness /w/build/stub83p.rom "/w/$1" "/w/$2" 30 2>&1 | python tools/trace_fmt.py
