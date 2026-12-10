"""Map a harness PC-sample histogram onto engine labels.  python profile.py PROFILE.txt build/EOTI.lab"""
import bisect
import sys


def main():
    prof = [tuple(map(int, l.split())) for l in open(sys.argv[1])]
    labs = []
    for l in open(sys.argv[2]):
        name, _, val = l.strip().partition(" = ")
        if val.startswith("$"):
            a = int(val[1:], 16)
            if 0x9D95 <= a < 0xB000 and not name.startswith("_") and "." not in name:
                labs.append((a, name))
    labs.sort()
    addrs = [a for a, _ in labs]
    tot = sum(c for _, c in prof)
    by = {}
    for a, c in prof:
        if 0x9D95 <= a < 0xB000:
            i = bisect.bisect_right(addrs, a) - 1
            key = labs[i][1] if i >= 0 else "?"
        elif a < 0x4000:
            key = "rom page0"
        else:
            key = "other %04X" % (a & 0xF000)
        by[key] = by.get(key, 0) + c
    for k, c in sorted(by.items(), key=lambda kv: -kv[1])[:30]:
        print("%6.2f%%  %s" % (100.0 * c / tot, k))


if __name__ == "__main__":
    main()
