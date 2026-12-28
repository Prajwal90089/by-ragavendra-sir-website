#!/bin/sh
# Two-pass H.264 copy of the Blender master, small enough for GitHub (< 100 MB) and WhatsApp/YouTube upload.
set -e
cd "$(dirname "$0")"
IN=render/shivamogga_master.mp4
OUT=shivamogga-development-raghavendra.mp4
ffmpeg -y -v error -i $IN -c:v libx264 -preset slow -b:v 2150k -pass 1 -passlogfile render/x264 -an -f mp4 /dev/null
ffmpeg -y -v error -i $IN -c:v libx264 -preset slow -b:v 2150k -pass 2 -passlogfile render/x264 -pix_fmt yuv420p -movflags +faststart -c:a aac -b:a 160k $OUT
ls -la $OUT
