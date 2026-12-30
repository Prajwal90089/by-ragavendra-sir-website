"""The chapter numerals 01-09 as solid gold letters (Blender, Cycles), each turning from edge-on to the front under
studio lights: NF frames per numeral, 0 = turned YAW0 away, NF - 1 = YAW1 past the front -> render/vfx/num/<nn>/<ff>.png.
compose.py (big_number) chooses the frame for the angle it wants, so the turn can slow down and drift.

    python3 vfx_num.py [--only 1,2] [--still 20,45] [--out DIR/]"""
import os, sys, math, bpy

V = os.path.dirname(os.path.abspath(__file__)) + "/"; OUT = V + "render/vfx/num/"
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
NF, YAW0, YAW1 = 48, -80.0, 12.0
RX, RY = 900, 640
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(arg("--samples", 12)); sc.cycles.use_denoising = True
sc.cycles.denoising_prefilter = "FAST"; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .04
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 1; sc.cycles.glossy_bounces = 3; sc.cycles.caustics_reflective = False
sc.render.resolution_x, sc.render.resolution_y = RX, RY; sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; sc.view_settings.view_transform = "Standard"
sc.render.use_persistent_data = True

font = bpy.data.fonts.load(V + "fonts/NotoSerif-ExtraBold.ttf")
cu = bpy.data.curves.new("num", "FONT"); cu.font = font; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.size = 2.75
cu.extrude = .17; cu.bevel_depth = .035; cu.bevel_resolution = 4; cu.resolution_u = 10
ob = bpy.data.objects.new("num", cu); sc.collection.objects.link(ob); ob.rotation_mode = "XYZ"

m = bpy.data.materials.new("gold"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (.93, .52, .13, 1); b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = .27
cu.materials.append(m)

w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]
bg.inputs[0].default_value = (.10, .13, .22, 1); bg.inputs[1].default_value = .55                 # a dim blue room
def panel(loc, size, e, col):
    l = bpy.data.lights.new("a", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size; l.energy = e; l.color = col
    o = bpy.data.objects.new("a", l); o.location = loc; sc.collection.objects.link(o)
    c = o.constraints.new("TRACK_TO"); c.target = ob; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
panel((-4.2, -3.4, 4.2), (1.6, 4.5), 420, (1, .93, .80)); panel((4.6, -2.2, 1.0), (.7, 5), 190, (1, .80, .55)); panel((0, -6.5, -2.6), (6, 1.0), 70, (.70, .80, 1))
panel((0, 3.0, 4.0), (6, 1), 260, (1, .90, .74))
panel((0, -14, 6.5), (10, 3), 300, (1, .88, .70))                    # behind the camera: what the faces mirror, so light slides over them as they turn
panel((-3.4, -13, 0), (1.1, 7), 210, (1, .88, .70)); panel((4.2, -13, 0), (1.0, 7), 150, (1, .82, .60))
cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
co.location = (0, -9.5, 0); co.rotation_euler = (math.radians(90), 0, 0); cam.angle = math.radians(25)

n = 0
for k in [int(x) for x in arg("--only", "1,2,3,4,5,6,7,8,9").split(",")]:
    cu.body = f"{k:02d}"; d = arg("--out", OUT) + f"{k:02d}/"; os.makedirs(d, exist_ok=True)
    for f in [int(x) for x in arg("--still", "").split(",") if x] or range(NF):
        p = d + f"{f:02d}.png"
        if os.path.exists(p) and "--force" not in sys.argv: continue
        ob.rotation_euler = (math.radians(90), 0, math.radians(YAW0 + (YAW1 - YAW0) * f / (NF - 1)))
        sc.render.filepath = p; bpy.ops.render.render(write_still=True); n += 1
print("DONE", n)
