# Opening: 3D letters "ಶಿವಮೊಗ್ಗ" with Jog Falls inside, camera pushes in, the falls open up to fill the screen.
import os, sys, math, bpy, bmesh
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from mathutils import Vector

V = os.path.dirname(os.path.abspath(__file__)) + "/"
FONT = V + "fonts/NotoSerifKannada-ExtraBold.ttf"
TEXT = "ಶಿವಮೊಗ್ಗ"
FPS, FRAMES = 30, 540          # 18 s
OUT = V + "render/opening/"
import os
SAMPLES = int(sys.argv[sys.argv.index("--samples")+1]) if "--samples" in sys.argv else 32

# ---------- shape the word with HarfBuzz and collect glyph outlines ----------
blob = hb.Blob.from_file_path(FONT); face = hb.Face(blob); font = hb.Font(face)
buf = hb.Buffer(); buf.add_str(TEXT); buf.guess_segment_properties()
hb.shape(font, buf, {"kern": True, "liga": True})
tt = TTFont(FONT); gs = tt.getGlyphSet(); order = tt.getGlyphOrder(); upm = tt["head"].unitsPerEm

class SamplePen(BasePen):
    def __init__(self, gs, dx, dy, s):
        super().__init__(gs); self.c = []; self.cur = None; self.dx, self.dy, self.s = dx, dy, s
    def P(self, p): return ((p[0] + self.dx) * self.s, (p[1] + self.dy) * self.s)
    def _moveTo(self, p): self.cur = [self.P(p)]; self.c.append(self.cur); self.last = p
    def _lineTo(self, p): self.cur.append(self.P(p)); self.last = p
    def _curveToOne(self, p1, p2, p3):
        p0 = self.last
        for i in range(1, 9):
            t = i / 8; u = 1 - t
            x = u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0]
            y = u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1]
            self.cur.append(self.P((x, y)))
        self.last = p3
    def _qCurveToOne(self, p1, p2):
        p0 = self.last
        for i in range(1, 7):
            t = i / 6; u = 1 - t
            self.cur.append(self.P((u*u*p0[0] + 2*u*t*p1[0] + t*t*p2[0], u*u*p0[1] + 2*u*t*p1[1] + t*t*p2[1])))
        self.last = p2
    def _closePath(self): pass
    def _endPath(self): pass

S = 1.0 / upm
contours, x = [], 0
for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
    pen = SamplePen(gs, x + pos.x_offset, pos.y_offset, S)
    gs[order[info.codepoint]].draw(pen); contours += pen.c
    x += pos.x_advance
width = x * S

# ---------- scene ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 3; sc.cycles.glossy_bounces = 2; sc.cycles.diffuse_bounces = 1; sc.cycles.transmission_bounces = 0; sc.cycles.transparent_max_bounces = 2
sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, FRAMES
sc.render.image_settings.file_format = "PNG"; sc.render.filepath = OUT
sc.view_settings.view_transform = "Standard"

cu = bpy.data.curves.new("word", "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"
cu.extrude = 0.06; cu.bevel_depth = 0.006; cu.bevel_resolution = 2
for c in contours:
    pts = c[:-1] if len(c) > 1 and c[0] == c[-1] else c
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, (px, py) in enumerate(pts): sp.points[i].co = (px - width / 2, py - 0.36, 0, 1)
    sp.use_cyclic_u = True
ob = bpy.data.objects.new("word", cu); sc.collection.objects.link(ob)
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
bpy.ops.object.convert(target="MESH")
ob = bpy.context.object

def img_node(nt, path):
    n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(path); n.extension = "EXTEND"; return n

# Photo seen through the letters: mapped to the screen, slowly drifting, with moving mist
def photo_material(name, fade_in=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["Window"], mp.inputs["Vector"])
    # slow push on the photo itself (scale about the centre)
    for f, s in ((1, 1.0), (FRAMES, 0.80)):
        mp.inputs["Scale"].default_value = (s, s, 1); mp.inputs["Location"].default_value = ((1 - s) / 2, (1 - s) / 2, 0)
        mp.inputs["Scale"].keyframe_insert("default_value", frame=f); mp.inputs["Location"].keyframe_insert("default_value", frame=f)
    im = img_node(nt, V + "img/u-jog.jpg"); nt.links.new(mp.outputs["Vector"], im.inputs["Vector"])
    # mist: noise sliding down the screen, adds a soft white veil, about 12 % at most
    mp2 = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["Window"], mp2.inputs["Vector"])
    mp2.inputs["Scale"].default_value = (3.0, 1.6, 1)
    mp2.inputs["Location"].default_value = (0, 0, 0); mp2.inputs["Location"].keyframe_insert("default_value", frame=1)
    mp2.inputs["Location"].default_value = (0.25, 1.4, 0); mp2.inputs["Location"].keyframe_insert("default_value", frame=FRAMES)
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 3
    nt.links.new(mp2.outputs["Vector"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position = 0.5; ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.12, 0.12, 0.12, 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    add = nt.nodes.new("ShaderNodeMix"); add.data_type = "RGBA"; add.blend_type = "SCREEN"; add.inputs[0].default_value = 1
    nt.links.new(im.outputs["Color"], add.inputs[6]); nt.links.new(ramp.outputs["Color"], add.inputs[7])
    col = add.outputs[2]
    if fade_in:
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs[6].default_value = (0.006, 0.012, 0.009, 1)
        nt.links.new(col, mix.inputs[7])
        for f, v in fade_in:
            mix.inputs[0].default_value = v; mix.inputs[0].keyframe_insert("default_value", frame=f)
        col = mix.outputs[2]
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(col, em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs[0])
    return m

face_mat = photo_material("photo")
gold = bpy.data.materials.new("gold"); gold.use_nodes = True
b = gold.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.85, 0.52, 0.16, 1); b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.28
ob.data.materials.append(face_mat); ob.data.materials.append(gold)
for p in ob.data.polygons: p.material_index = 0 if p.normal.z > 0.9 else 1

# backdrop: dark, then the same photo fades in behind the letters as the camera arrives
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, -0.5)); bg = bpy.context.object
bg.scale = (40, 24, 1)
bg.data.materials.append(photo_material("backdrop", fade_in=((1, 0), (240, 0), (340, 1))))

# light for the gold sides
bpy.ops.object.light_add(type="AREA", location=(-1.2, 1.5, 2.2)); L = bpy.context.object
L.data.energy = 260; L.data.size = 3; L.data.color = (1.0, 0.86, 0.66)
L.rotation_euler = (math.radians(-35), math.radians(-25), 0)
bpy.ops.object.light_add(type="AREA", location=(1.6, -1.0, 1.4)); L2 = bpy.context.object
L2.data.energy = 90; L2.data.size = 2; L2.rotation_euler = (math.radians(40), math.radians(35), 0)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.01, 0.02, 0.015, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.6

# camera: slow approach with a gentle turn, then a push through the word
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 50
keys = [(1, (0.0, -2.3, 6.2), (math.radians(20.3), 0, 0)),
        (150, (0.0, -1.9, 5.0), (math.radians(20.8), 0, 0)),
        (260, (0.02, -0.9, 2.6), (math.radians(19), 0, 0)),
        (340, (0.03, -0.15, 0.95), (math.radians(6), 0, 0)),
        (400, (0.03, 0.0, 0.75), (0, 0, 0)),
        (FRAMES, (0.03, 0.0, 0.75), (0, 0, 0))]
# the word rises gently into place, then flies up past the camera
ob.location = (0, 0, -0.5); ob.rotation_euler = (math.radians(-18), 0, 0)
ob.keyframe_insert("location", frame=1); ob.keyframe_insert("rotation_euler", frame=1)
ob.location = (0, 0, 0); ob.rotation_euler = (0, 0, 0)
ob.keyframe_insert("location", frame=75); ob.keyframe_insert("rotation_euler", frame=75)
ob.keyframe_insert("location", frame=330)
ob.location = (0, 0, 1.6); ob.keyframe_insert("location", frame=392)
ob.hide_render = False; ob.keyframe_insert("hide_render", frame=392)
ob.hide_render = True; ob.keyframe_insert("hide_render", frame=393)
for f, loc, rot in keys:
    cam.location = loc; cam.rotation_euler = rot
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
for fc in cam.animation_data.action.fcurves if hasattr(cam.animation_data.action, "fcurves") else []:
    for k in fc.keyframe_points: k.interpolation = "BEZIER"; k.easing = "AUTO"

sc.render.film_transparent = False
if "--still" in sys.argv:
    for f in map(int, sys.argv[sys.argv.index("--still")+1].split(",")):
        sc.frame_set(f); sc.render.filepath = OUT + f"still_{f:04d}.png"; bpy.ops.render.render(write_still=True)
else:
    if "--start" in sys.argv: sc.frame_start = int(sys.argv[sys.argv.index("--start")+1])
    if "--pct" in sys.argv: sc.render.resolution_percentage = int(sys.argv[sys.argv.index("--pct")+1])
    bpy.ops.render.render(animation=True)
