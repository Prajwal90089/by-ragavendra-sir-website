"""Final edit in Blender's Video Sequence Editor: the composed frames + music -> MP4 (H.264 / AAC).
Run after opening.py, lotus3d.py, compose.py and music.py:   python3 edit.py [--lang en]
Writes render/shivamogga_master.mp4 (Kannada) or render/shivamogga_master_en.mp4 (English), high quality.
make_share.sh then makes the smaller copies and the zip files for sharing."""
import os, sys, bpy

V = os.path.dirname(os.path.abspath(__file__)) + "/"
sys.path.insert(0, V); import beats
NF = round(beats.END * 30 * beats.SLOW)     # 15862 frames (8:49), as compose.TOTAL
EN = "--lang" in sys.argv and sys.argv[sys.argv.index("--lang") + 1] == "en"
FR = V + ("frames_en/" if EN else "frames/")
files = sorted(f for f in os.listdir(FR) if f.endswith(".jpg"))
import sys
TEST = "--test" in sys.argv
if TEST: files = files[:NF]
else: assert len(files) == NF, f"expected {NF} frames, found {len(files)}"

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100
sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, NF
ed = sc.sequence_editor_create()

img = ed.strips.new_image("film", FR + files[0], 1, 1 if not TEST else 1, fit_method="ORIGINAL")
for f in files[1:]: img.elements.append(f)
img.colorspace_settings.name = "sRGB"
snd = ed.strips.new_sound("score", V + "music.wav", 2, 1)

if hasattr(sc.render.image_settings, "media_type"): sc.render.image_settings.media_type = "VIDEO"
sc.render.image_settings.file_format = "FFMPEG"
ff = sc.render.ffmpeg
ff.format = "MPEG4"; ff.codec = "H264"
ff.constant_rate_factor = "PERC_LOSSLESS"; ff.ffmpeg_preset = "GOOD"
ff.gopsize = 30
ff.audio_codec = "AAC"; ff.audio_bitrate = 256; ff.audio_channels = "STEREO"; ff.audio_mixrate = 44100
sc.view_settings.view_transform = "Standard"
sc.render.filepath = V + ("render/shivamogga_master_en.mp4" if EN else "render/shivamogga_master.mp4")
if TEST: sc.frame_start, sc.frame_end = 600, 690; sc.render.filepath = V + "render/edit_test.mp4"
bpy.ops.render.render(animation=True)
print("done", sc.render.filepath)
