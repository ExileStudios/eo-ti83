"""Format harness DUMP lines (cur_map .. ents) into map + entity positions."""
import sys

t = "?"
for line in sys.stdin:
    if line.startswith("t="):
        t = line.split()[0]
    elif "mem" in line:
        b = [int(x, 16) for x in line.split()[1:]]
        e = b[88:]
        print(t, "map", b[0], " ".join("(%d,%d d%d s%d)" % tuple(e[i * 16:i * 16 + 4]) for i in range(4)))
