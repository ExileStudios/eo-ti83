#!/bin/sh
# Assemble inside the toolchain container (spasm-ng). Usage: tools/asm.sh <src.z80> <out> (paths relative to asm/)
cd "$(dirname "$0")/.." || exit 1
MSYS_NO_PATHCONV=1 docker run --rm --cpus 1 -v "$(pwd -W 2>/dev/null || pwd):/w" -w /w/asm ti83-tools:latest \
  spasm -I /usr/local/share/spasm-inc "$@" 2>&1 | sed 's/\x1b\[[0-9;]*m//g'
