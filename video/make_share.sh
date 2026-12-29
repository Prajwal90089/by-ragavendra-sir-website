#!/bin/sh
# Two-pass H.264 copies of the Blender masters (Kannada and English), each zipped for the repository.
# Each zip stays under GitHub's 100 MB file limit: 8:49 at 1300 + 128 kbit/s is about 94 MB.      sh make_share.sh [kn|en]   (no argument: both)
set -e
cd "$(dirname "$0")"
one() {
  if [ "$1" = en ]; then IN=render/shivamogga_master_en.mp4; NAME=shivamogga-development-raghavendra-english; ZIP=shivamogga-film-english.zip
  else IN=render/shivamogga_master.mp4; NAME=shivamogga-development-raghavendra-kannada; ZIP=shivamogga-film-kannada.zip; fi
  ffmpeg -y -v error -i $IN -c:v libx264 -preset slow -b:v 1300k -pass 1 -passlogfile render/x264_$1 -an -f mp4 /dev/null
  ffmpeg -y -v error -i $IN -c:v libx264 -preset slow -b:v 1300k -pass 2 -passlogfile render/x264_$1 -pix_fmt yuv420p -movflags +faststart -c:a aac -b:a 128k render/$NAME.mp4
  rm -f $ZIP; (cd render && zip -q -0 ../$ZIP $NAME.mp4)   # stored: an MP4 is already compressed
  ls -la render/$NAME.mp4 $ZIP
}
if [ -n "$1" ]; then one "$1"; else one kn; one en; fi
