# Shivamogga film: development and the work of Shri B. Y. Raghavendra

A 5 min 20 s film (1920×1080, 30 fps). The storyboard, Kannada text and the source of every figure are in `storyboard.md`.
Every figure comes from the website's reports.

## How it is made

| Step | Script | What it does |
|---|---|---|
| 1 | `opening.py` | **Blender (Cycles)** renders the 3D opening: the word ಶಿವಮೊಗ್ಗ in gold-edged 3D letters with Jog Falls inside, then a fly-through into the falls (frames 0–539). |
| 2 | `compose.py` | Builds every other frame: photos with slow zoom/parallax, framed photo collages, Kannada titles and fact counters, chapter animations, the drawn lotus, light effects. |
| 3 | `music.py` | Synthesises the original score (raga Mohana: tanpura, bansuri-style flute, veena-style plucks, mridanga-style rhythm, bells). Royalty-free because it is newly made. |
| 4 | `edit.py` | **Blender Video Sequence Editor**: joins the frames and the music, encodes the master MP4. |
| 5 | `make_share.sh` | Two-pass H.264 copy under 100 MB: `shivamogga-development-raghavendra.mp4`. |

Requirements: `pip install bpy uharfbuzz fonttools numpy pillow scipy` (Python 3.13 for `bpy`), and ffmpeg.

```bash
python3 opening.py --samples 8 && python3 compose.py && python3 music.py && python3 edit.py && ./make_share.sh
```

- `img/`: the photos used. They come from the website's photo library, the photos sent for the film, and frames of the Pragati Patra episodes. Photos are only scaled, moved, framed and faded; faces and content are never altered.
- `fonts/`: Noto Serif Kannada and Noto Sans Kannada (SIL Open Font License).
- `render/` and `frames/` are build output and are not committed.
