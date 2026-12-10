#!/bin/sh
# Build the capture harness against TilEm 2.0's emulation core (inside the ti83-tools container).
set -e
SRC=/src/tilem-src/emu
mkdir -p /tmp/b
cd /tmp/b
gcc -O2 -w -DPACKAGE_VERSION=\"2.0\" -I"$SRC" -c "$SRC"/*.c "$SRC"/x*/*.c
gcc -O2 -Wall -I"$SRC" -o /w/build/harness /w/emu/harness.c /w/emu/support.c ./*.o -lm
echo built
