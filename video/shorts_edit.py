"""Joins each chapter short's frames with its score into an MP4 for the shorts/ folder.

  python3 shorts_edit.py kn|en [K,K,...]        (no K: all nine)

Frames come from render/shorts/<lang>/: intro/ (the same in every short), chK/ (the chapter with its two joins) and
outro/ (the montage and the thanks after the join), as shorts.py writes them; the sound is render/shorts/score_K.wav
from shorts_music.py. Two-pass H.264 (x264 "slow", 2000 kbit/s, as the film's share copies but with more room,
since a short is under two minutes) with 160 kbit/s AAC, 1920x1080 at 30 fps. Output:
shorts/<kannada|english>/NN-<chapter>.mp4."""
import os, sys, json, re, shutil, subprocess
V = os.path.dirname(os.path.abspath(__file__)) + "/"
LANG = sys.argv[1]; assert LANG in ("kn", "en")
os.environ["FILM_LANG"] = LANG
sys.path.insert(0, V)
import shorts as SH, facts

KS = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else list(range(1, 10))
R = V + "render/shorts/%s/" % LANG
OUTD = V + "shorts/%s/" % ("kannada" if LANG == "kn" else "english")
os.makedirs(OUTD, exist_ok=True)


def slug(k): return re.sub("[^a-z0-9]+", "-", facts.CHAPTERS[k][0][1].lower()).strip("-")


for K in KS:
    k = K - 1; n = SH.nframes(k); c = SH.closing_frame(k)
    seq = R + "seq%d/" % K
    shutil.rmtree(seq, ignore_errors=True); os.makedirs(seq)
    for f in range(n):           # every frame of the short, from the part that holds it
        if f < SH.SHARED_IN: src = R + "intro/%05d.jpg" % f
        elif f < c + SH.SHARED_OUT: src = R + "ch%d/%05d.jpg" % (K, f)
        else: src = R + "outro/%05d.jpg" % (f - c)
        if not os.path.exists(src): sys.exit("missing frame " + src)
        os.symlink(src, seq + "%05d.jpg" % f)
    wav = V + "render/shorts/score_%d.wav" % K
    meta = json.load(open(V + "render/shorts/score_%d.json" % K)); assert meta["frames"] == n, (meta["frames"], n)
    out = R + "%02d-%s.mp4" % (K, slug(k)); log = R + "x264_%d" % K
    X = ["-c:v", "libx264", "-preset", "slow", "-b:v", "2000k", "-x264-params", "aq-mode=3", "-pix_fmt", "yuv420p"]
    IN = ["-framerate", "30", "-i", seq + "%05d.jpg"]
    subprocess.run(["ffmpeg", "-y", "-v", "error"] + IN + X + ["-pass", "1", "-passlogfile", log, "-an", "-f", "mp4", "/dev/null"], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error"] + IN + ["-i", wav, "-map", "0:v", "-map", "1:a"] + X +
                   ["-pass", "2", "-passlogfile", log, "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], check=True)
    shutil.copy(out, OUTD + os.path.basename(out))
    shutil.rmtree(seq)
    print(K, LANG, n, "frames ->", OUTD + os.path.basename(out), os.path.getsize(out), "bytes", flush=True)
