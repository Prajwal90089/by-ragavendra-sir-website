# Shivamogga film: development and the work of Shri B. Y. Raghavendra

A 5 min 33 s film (1920×1080, 30 fps) in two versions, **Kannada** and **English**. The storyboard, Kannada text and the source of every figure are in `storyboard.md`; the English text is in `film_en.py`.

**The finished films:** `shivamogga-film-kannada.zip` and `shivamogga-film-english.zip` (one MP4 in each; one zip per language keeps each file under GitHub's 100 MB limit).
Every figure comes from the website's reports.

## How it is made

| Step | Script | What it does |
|---|---|---|
| 1 | `opening.py` | **Blender (Cycles)** renders the 3D opening: the word ಶಿವಮೊಗ್ಗ in gold-edged 3D letters with Jog Falls inside, then a fly-through into the falls (frames 0–539). |
| 2 | `lotus3d.py` | **Blender (Cycles + Freestyle)** renders the 3D lotus as a pencil sketch: real 3D petals drawn with wobbling pencil strokes and coloured-pencil hatching (saffron petals, green leaves); the strokes draw themselves on while it blooms, then it turns in a seamless loop (165 frames, transparent PNG). |
| 3 | `map3d.py` | **Blender (Cycles)** renders the 3D map of the Shivamogga Lok Sabha constituency from the website's own map (`index.html`, section #explore): the eight assembly segments rise one by one, light up in turn, then the seven in Shivamogga district and Byndoor in Udupi district; it also writes where each label goes, so one render serves both languages (360 frames). |
| 4 | `compose.py` | Builds every other frame: photos with slow zoom, roll and parallax; 3D photo cards that fly in with lighting and a glint; giant words placed *behind* the person or animal in a photo (cut-outs in `img/mattes/`, made with rembg) with the subject's shadow on the letters; a colour aura around the 3D title; transitions (3D cube turn, stretch, whip, iris, zoom blur, strips, light burn, wipe, slide); glass fact panels; 3D-flipping chapter numbers; the map labels and titles; ನಮ್ಮ ‘ರಾಗಣ್ಣ’ in Kannada in both films, landing one akshara per piano note while the crowd behind him pulls back and comes in again. `FILM_LANG=en` renders the English version to `frames_en/`. |
| 5 | `music.py` | Synthesises the original modern score, three tracks: *Dawn* (cinematic piano, wide synth pads, building beat) for the opening and his journey, with a taiko hit as each assembly segment lights up on the map; *Resolve* (taiko-style drums, strings, choir and brass pads) for the RSS section and the closing; *Rise* (106.67 bpm electronic groove with a bansuri hook, each chapter exactly 10 bars) for the eight development chapters. Royalty-free because it is newly made. |
| 6 | `edit.py` | **Blender Video Sequence Editor**: joins the frames and the music, encodes the master MP4 (`--lang en` for the English one). |
| 7 | `make_share.sh` | Two-pass H.264 copies under 100 MB, zipped: `shivamogga-film-kannada.zip`, `shivamogga-film-english.zip`. |

Requirements: `pip install bpy uharfbuzz fonttools numpy pillow scipy opencv-python-headless` (Python 3.13 for `bpy`), ffmpeg and zip. `rembg` only if the cut-outs in `img/mattes/` are to be remade.

```bash
python3 opening.py --samples 8 && python3 lotus3d.py && python3 map3d.py && python3 compose.py && FILM_LANG=en python3 compose.py && python3 music.py && python3 edit.py && python3 edit.py --lang en && sh make_share.sh
```

- `img/`: the photos used. They come from the website's photo library, the photos sent for the film, the Drive folder, and frames of the Pragati Patra episodes. Photos are only scaled, moved, framed, dimmed and faded; faces and content are never altered. Three were cropped at an edge: the Kuppalli photo (a printed watermark; the photographer is credited on screen), the Sir M. Visvesvaraya portrait (a printed caption with a wrong birth year) and the Kumsi station photo (a phone-camera mark).
- `img/mattes/`: cut-out masks of the person or animal in six photos, used only to place words behind them or to move the background behind the person; the photos themselves are unchanged.
- `fonts/`: Noto Serif Kannada, Noto Sans Kannada, Noto Serif and Noto Sans (SIL Open Font License).
- `render/`, `frames/` and `frames_en/` are build output and are not committed.
