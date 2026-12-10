"""Print 'START COUNT' frame indices of a 96x64 .rgb capture: from the first lit frame to the last change."""
import sys

FB = 96 * 64 * 3
data = open(sys.argv[1], "rb").read()
n = len(data) // FB
frames = [data[i * FB:(i + 1) * FB] for i in range(n)]
blank = frames[0]
start = next(i for i in range(n) if frames[i] != blank)
end = max(i for i in range(1, n) if frames[i] != frames[i - 1])
tail = int(sys.argv[2]) if len(sys.argv) > 2 else 15   # frames kept after the last change
print(start, min(n, end + tail) - start)
