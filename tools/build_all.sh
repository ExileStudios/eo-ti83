#!/bin/sh
# Assemble EOTI.8xp, the stub loader, and the capture ROM. Pass "data" to regenerate data.inc first.
set -e
cd "$(dirname "$0")"
if [ "$1" = "data" ]; then
  cmd //c "start /low /b /wait python build_data.py"
fi
sh asm.sh eoti.z80 ../build/EOTI.8xp | grep -v "^Pass\|^Assembly"
sh asm.sh loader.z80 ../build/loader.bin | grep -v "^Pass\|^Assembly" || true
sh asm.sh page0.z80 ../build/page0.bin | grep -v "^Pass\|^Assembly" || true
cmd //c "start /low /b /wait python build_rom.py"
