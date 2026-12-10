#!/bin/sh
# Capture scripts/demo.txt and encode video/eoti_demo.mp4 (1280x720 H.264, LCD at 8x nearest-neighbour).
cd "$(dirname "$0")/.." || exit 1
mkdir -p video work
sh tools/capture.sh scripts/demo.txt work/demo.rgb 30 || exit 1
python tools/bezel.py work/bezel.png || exit 1
set -- $(python tools/trim.py work/demo.rgb 12)
START=$1; COUNT=$2
echo "frames $START +$COUNT"
MSYS_NO_PATHCONV=1 docker run --rm --cpus 2 -v "$(pwd -W 2>/dev/null || pwd):/w" ti83-tools:latest \
  ffmpeg -y -loglevel error -f rawvideo -pixel_format rgb24 -video_size 96x64 -framerate 30 -i /w/work/demo.rgb \
  -i /w/work/bezel.png -filter_complex \
  "[0:v]trim=start_frame=$START:end_frame=$((START + COUNT)),setpts=PTS-STARTPTS,scale=768:512:flags=neighbor,pad=1280:720:256:70:black[lcd];[lcd][1:v]overlay=0:0,format=yuv420p" \
  -c:v libx264 -preset slow -crf 16 -tune animation -movflags +faststart /w/video/eoti_demo.mp4 || exit 1
ls -l video/eoti_demo.mp4
