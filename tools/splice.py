"""Replace the lines between two marker lines (exclusive of the end marker) of a file with another file's text.

    python splice.py TARGET START_MARKER END_MARKER REPLACEMENT_FILE
"""
import sys


def main():
    target, start, end, repl = sys.argv[1:5]
    lines = open(target).read().split("\n")
    i = next(k for k, l in enumerate(lines) if l.startswith(start))
    j = next(k for k, l in enumerate(lines) if k > i and l.startswith(end))
    new = open(repl).read().rstrip("\n").split("\n")
    lines[i:j] = new
    open(target, "w").write("\n".join(lines))
    print("replaced lines", i + 1, "to", j, "with", len(new))


if __name__ == "__main__":
    main()
