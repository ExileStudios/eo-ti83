#!/bin/sh
# Run the headless TilEm-core harness on the stub ROM with a key script. Usage: capture.sh SCRIPT OUT.rgb [FPS]
cd "$(dirname "$0")/.." || exit 1
MSYS_NO_PATHCONV=1 docker run --rm --cpus 1 -v "$(pwd -W 2>/dev/null || pwd):/w" ti83-tools:latest \
  /w/build/harness /w/build/stub83p.rom "/w/$1" "/w/$2" "${3:-30}"
