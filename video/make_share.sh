#!/bin/sh
# Two-pass H.264 copies of the Blender masters (Kannada and English) for the repository's video folder, as plain MP4s.
# GitHub refuses any file over 100 MiB, so each copy is as good as fits under that: 8:44 at 1380 kbit/s of video
# (x264 "slower") with 160 kbit/s of AAC sound taken straight from music.wav is about 101 MB (96 MiB).
#   sh make_share.sh [kn|en]   (no argument: both)
set -e
cd "$(dirname "$0")"
one() {
  if [ "$1" = en ]; then IN=render/shivamogga_master_en.mp4; NAME=shivamogga-development-raghavendra-english
  else IN=render/shivamogga_master.mp4; NAME=shivamogga-development-raghavendra-kannada; fi
  X="-c:v libx264 -preset slower -b:v 1380k -x264-params aq-mode=3 -pix_fmt yuv420p"
  ffmpeg -y -v error -i $IN $X -pass 1 -passlogfile render/x264_$1 -an -f mp4 /dev/null
  ffmpeg -y -v error -i $IN -i music.wav -map 0:v -map 1:a $X -pass 2 -passlogfile render/x264_$1 -c:a aac -b:a 160k -shortest -movflags +faststart render/$NAME.mp4
  S=$(stat -c %s render/$NAME.mp4)
  if [ "$S" -ge 104857600 ]; then echo "render/$NAME.mp4 is $S bytes, over GitHub's 100 MiB limit"; exit 1; fi
  cp render/$NAME.mp4 $NAME.mp4
  ls -la $NAME.mp4
}
if [ -n "$1" ]; then one "$1"; else one kn; one en; fi
