# Shivamogga film: development and the work of Shri B. Y. Raghavendra

A 6 min 56 s film (1920×1080, 30 fps) in two versions, **Kannada** and **English**. The storyboard, Kannada text and the source of every figure are in `storyboard.md`; the English text is in `film_en.py`.

**The finished films:** `shivamogga-film-kannada.zip` and `shivamogga-film-english.zip` (one MP4 in each; one zip per language keeps each file under GitHub's 100 MB limit).
Every figure comes from the website's reports.

## How it is made

| Step | Script | What it does |
|---|---|---|
| 1 | `opening.py` | **Blender (Cycles)** renders the 3D opening: the word ಶಿವಮೊಗ್ಗ in gold-edged 3D letters with Jog Falls inside, then a fly-through into the falls (540 frames). |
| 2 | `lotus3d.py` | **Blender (Cycles + Freestyle)** renders the 3D lotus as a pencil sketch: real 3D petals drawn with wobbling pencil strokes and coloured-pencil hatching (saffron petals, green leaves); the strokes draw themselves on while it blooms, then it turns in a seamless loop (165 frames, transparent PNG). |
| 3 | `map3d.py` | **Blender (Cycles)** renders the 3D map of the Shivamogga Lok Sabha constituency from the website's own map (`index.html`, section #explore): the eight assembly segments rise one by one, light up in turn, then the seven in Shivamogga district and Byndoor in Udupi district; it also writes where each label goes, so one render serves both languages (360 frames). |
| 4 | `compose.py` | Builds every frame of the film, playing its timeline 1.25 times slower (`SLOW` in `beats.py`; the Blender sequences above are shown with in-between frames blended from their neighbours): photos with slow zoom, roll and parallax; framed photo prints that turn gently into place in 3D with lighting and a glint; giant words placed *behind* the person or animal in a photo (cut-outs in `img/mattes/`, made with rembg) with the subject's shadow on the letters; a colour aura around the 3D title; his official introduction (his portrait as a framed print on a dark stage over the out-of-focus constituency map: a gold border draws round it and the photo fades up; his name rises akshara by akshara beside the 3D lotus, with a saffron rule; then the print turns over in 3D to the Lok Sabha photo while his details build); calm transitions with no zoom (dissolve, a slide with a gold seam, a diagonal wipe, a 3D page turn, a lotus opening with a gold rim, an iris, a slit of light, a dip through warm light); titles that build akshara by akshara, each rising softly into place, with a soft light passing through; light rays behind the chapter lotus; counters that roll up and settle with a soft glow; glass fact panels; 3D-flipping chapter numbers; the map labels and titles; ನಮ್ಮ ‘ರಾಗಣ್ಣ’ in Kannada in both films, landing one akshara per piano note while the crowd behind him pulls back and comes in again. `FILM_LANG=en` renders the English version to `frames_en/`. |
| 5 | `music.py` | Synthesises the original score, modern and driving, in three moods, played 1.25 times slower than the tempo map so that it moves with the picture: *Pulse* (hybrid cinematic at about 104 bpm: a ticking build and braams that drop on Jog Falls, spiccato strings, punchy drums, tabla and dhol, piano and bansuri hooks; a 120 bpm pulse over the map with a taiko hit as each segment lights up) for the opening, his introduction and his journey; *March* (96 bpm: snare cadence, bass drum, brass, choir, bansuri) for the RSS section and the closing; *Drive* (102 bpm dance-pop: four-on-the-floor, pumping bass and chords, plucks, dhol, a bansuri or synth hook; each chapter 12 bars, with a crash on every photo cut) for the eight development chapters. Royalty-free because it is newly made. |
| | `beats.py` | The tempo map shared by `music.py` and `compose.py`: every section has its own tempo, so cuts, titles and hits fall on the beat. `SLOW` (1.25) plays the whole film, picture and music, that much slower than this timeline. |
| 6 | `edit.py` | **Blender Video Sequence Editor**: joins the frames and the music, encodes the master MP4 (`--lang en` for the English one). |
| 7 | `make_share.sh` | Two-pass H.264 copies under 100 MB, zipped: `shivamogga-film-kannada.zip`, `shivamogga-film-english.zip`. |

Requirements: `pip install bpy uharfbuzz fonttools numpy pillow scipy opencv-python-headless` (Python 3.13 for `bpy`), ffmpeg and zip. `rembg` only if the cut-outs in `img/mattes/` are to be remade.

```bash
python3 opening.py --samples 8 && python3 lotus3d.py && python3 map3d.py && python3 compose.py && FILM_LANG=en python3 compose.py && python3 music.py && python3 edit.py && python3 edit.py --lang en && sh make_share.sh
```

- `img/`: the photos used. They come from the website's photo library, the photos sent for the film, the Drive folder, and frames of the Pragati Patra episodes. Photos are only scaled, moved, framed, dimmed and faded; faces and content are never altered. Three were cropped at an edge: the Kuppalli photo (a printed watermark; the photographer is credited on screen), the Sir M. Visvesvaraya portrait (a printed caption with a wrong birth year) and the Kumsi station photo (a phone-camera mark). The railway yard photo sent for the film is small (800×448), so it was enlarged two times with the EDSR super-resolution network in OpenCV (`img/trains.jpg`, 1600×896); its content is unchanged. The Malgudi Museum photo (`img/museum.jpg`) is the original file from the Drive folder "Malgudi".
- `img/mattes/`: cut-out masks of the person or animal in six photos, used only to place words behind them or to move the background behind the person; the photos themselves are unchanged.
- `fonts/`: Noto Serif Kannada, Noto Sans Kannada, Noto Serif and Noto Sans (SIL Open Font License).
- `render/`, `frames/` and `frames_en/` are build output and are not committed.
