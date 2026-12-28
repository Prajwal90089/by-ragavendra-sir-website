"""Preview: python3 preview.py out.jpg 12,45.5,130  -> contact sheet of frames at those timeline times (seconds)."""
import sys, time; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compose as C
from PIL import Image, ImageDraw
ts=[float(x) for x in sys.argv[2].split(",")]
s=Image.new("RGB",(1920,1080*((len(ts)+1)//2)//2)); d=ImageDraw.Draw(s)
for i,t in enumerate(ts):
    t0=time.time(); im=C.render(round(t*C.FPS*C.SLOW)); print(t, round(time.time()-t0,2))
    s.paste(im.resize((960,540)),((i%2)*960,(i//2)*540)); d.text(((i%2)*960+8,(i//2)*540+8),str(t),fill="red")
s.save(sys.argv[1],quality=82)
