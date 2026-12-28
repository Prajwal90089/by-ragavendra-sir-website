# Shivamogga film: development and the work of Shri B. Y. Raghavendra

A 5 min 20 s film (1920×1080, 30 fps) in two versions, **Kannada** and **English**. The storyboard, Kannada text and the source of every figure are in `storyboard.md`; the English text is in `film_en.py`.

**The finished films:** `shivamogga-film-kannada.zip` and `shivamogga-film-english.zip` (one MP4 in each; one zip per language keeps each file under GitHub's 100 MB limit).
Every figure comes from the website's reports.

## How it is made

| Step | Script | What it does |
|---|---|---|
| 1 | `opening.py` | **Blender (Cycles)** renders the 3D opening: the word ಶಿವಮೊಗ್ಗ in gold-edged 3D letters with Jog Falls inside, then a fly-through into the falls (frames 0–539). |
| 2 | `lotus3d.py` | **Blender (Cycles)** renders the 3D saffron lotus: it blooms open, then turns in a seamless loop, lit by area lights with a shadow-catcher floor so its soft shadow falls on the film (165 frames, transparent PNG). |
| 3 | `compose.py` | Builds every other frame: photos with slow zoom, roll and parallax; 3D photo cards that fly in with lighting and a glint; giant words placed *behind* the person or animal in a photo (cut-outs in `img/mattes/`, made with rembg) with the subject's shadow on the letters; a colour aura around the 3D title; transitions (3D cube turn, stretch, whip, iris, zoom blur, strips, light burn, wipe, slide); glass fact panels; 3D-flipping chapter numbers. `FILM_LANG=en` renders the English version to `frames_en/`. |
| 4 | `music.py` | Synthesises the original modern score, three tracks: *Dawn* (cinematic piano, wide synth pads, building beat) for the opening and his journey; *Resolve* (taiko-style drums, strings, choir and brass pads) for the RSS section and the closing; *Rise* (106.67 bpm electronic groove with a bansuri hook, each chapter exactly 10 bars) for the eight development chapters. Royalty-free because it is newly made. |
| 5 | `edit.py` | **Blender Video Sequence Editor**: joins the frames and the music, encodes the master MP4 (`--lang en` for the English one). |
| 6 | `make_share.sh` | Two-pass H.264 copies under 100 MB, zipped: `shivamogga-film-kannada.zip`, `shivamogga-film-english.zip`. |

Requirements: `pip install bpy uharfbuzz fonttools numpy pillow scipy opencv-python-headless` (Python 3.13 for `bpy`), ffmpeg and zip. `rembg` only if the cut-outs in `img/mattes/` are to be remade.

```bash
python3 opening.py --samples 8 && python3 lotus3d.py && python3 compose.py && FILM_LANG=en python3 compose.py && python3 music.py && python3 edit.py && python3 edit.py --lang en && sh make_share.sh
```

- `img/`: the photos used. They come from the website's photo library, the photos sent for the film, and frames of the Pragati Patra episodes. Photos are only scaled, moved, framed and faded; faces and content are never altered.
- `img/mattes/`: cut-out masks of the person or animal in five photos, used only to place words behind them; the photos themselves are unchanged.
- `fonts/`: Noto Serif Kannada, Noto Sans Kannada, Noto Serif and Noto Sans (SIL Open Font License).
- `render/`, `frames/` and `frames_en/` are build output and are not committed.
