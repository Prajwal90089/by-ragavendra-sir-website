"""3D lotus for the film, built and rendered with Blender (Cycles) through bpy.
Frames 1-45: the flower blooms open. Frames 46-165: it turns 45 degrees (one petal step), so the loop is seamless.
Leaves stay still. Transparent background, 640x640 PNGs in render/lotus/.
    python3 lotus3d.py [--samples 16]"""
import math, os, sys
import bpy

V = os.path.dirname(os.path.abspath(__file__)) + "/"
args = sys.argv[1:]
SAMPLES = int(args[args.index("--samples") + 1]) if "--samples" in args else 16
BLOOM, LOOP = 45, 120

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x = sc.render.resolution_y = 640; sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.frame_start, sc.frame_end = 1, BLOOM + LOOP
sc.render.fps = 30
sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = -.35   # keeps the official saffron saturated
sc.render.filepath = V + "render/lotus/"
sc.cycles.max_bounces = 4


def petal_mesh(name, L, Wd, cup, bend, col0, col1, nu=26, nv=12):
    verts, faces, cols = [], [], []
    for i in range(nu + 1):
        u = i / nu; w = Wd * math.sin(math.pi * min(u, .999) ** .72) + .001
        for j in range(nv + 1):
            v = j / nv * 2 - 1
            x = v * w; y = u * L; z = cup * v * v * w + bend * u * u
            verts.append((x, y, z)); cols.append(tuple(a + (b - a) * u ** 1.3 for a, b in zip(col0, col1)) + (1,))
    for i in range(nu):
        for j in range(nv):
            a = i * (nv + 1) + j; faces.append((a, a + 1, a + nv + 2, a + nv + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for k, c in enumerate(cols): ca.data[k].color = c
    for p in me.polygons: p.use_smooth = True
    return me


def material(name, rough=.45, sss=.25, emit=.18):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "Col"
    nt.links.new(at.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(at.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Subsurface Weight"].default_value = sss
    b.inputs["Emission Strength"].default_value = emit
    b.inputs["Sheen Weight"].default_value = .12
    # fine veins running along each petal, as bump only (light and shadow, no painted lines)
    tc = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexWave"); bm = nt.nodes.new("ShaderNodeBump")
    wv.wave_type = "BANDS"; wv.bands_direction = "X"; wv.inputs["Scale"].default_value = 9; wv.inputs["Distortion"].default_value = 1.5
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); nt.links.new(wv.outputs["Fac"], bm.inputs["Height"])
    bm.inputs["Strength"].default_value = .12; nt.links.new(bm.outputs["Normal"], b.inputs["Normal"])
    return m


petal_mat = material("petal", .42, .2, .06); leaf_mat = material("leaf", .55, .02, .0); leaf_mat.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0; leaf_mat.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .15
pivot = bpy.data.objects.new("pivot", None); sc.collection.objects.link(pivot)

# three rings of eight petals: outer (wide, low), middle, inner (upright)
RINGS = [  # (length, width, open tilt deg, closed tilt deg, angle offset, colour base, colour tip)
    (1.00, .36, 22, 70, 0.0, (.62, .06, .0), (1.0, .36, .02)),
    (.88, .32, 42, 78, 22.5, (.70, .08, .0), (1.0, .42, .04)),
    (.70, .26, 64, 84, 0.0, (.80, .12, .0), (1.0, .50, .08)),
]
petals = []
for r, (L, Wd, open_t, closed_t, off, c0, c1) in enumerate(RINGS):
    me = petal_mesh(f"petal{r}", L, Wd, .55, .12, c0, c1); me.materials.append(petal_mat)
    for k in range(8):
        ob = bpy.data.objects.new(f"p{r}_{k}", me); sc.collection.objects.link(ob)
        hold = bpy.data.objects.new(f"h{r}_{k}", None); sc.collection.objects.link(hold)
        hold.parent = pivot; hold.rotation_euler = (0, 0, math.radians(off + 45 * k)); hold.location = (0, 0, .04 * r)
        ob.parent = hold
        ob.modifiers.new("solid", "SOLIDIFY").thickness = .012
        ob.modifiers.new("sub", "SUBSURF").levels = 1
        petals.append((ob, open_t, closed_t))

# seed pod
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=.17, depth=.12, location=(0, 0, .16))
pod = bpy.context.active_object; pod.parent = pivot
pm = bpy.data.materials.new("pod"); pm.use_nodes = True
pb = pm.node_tree.nodes["Principled BSDF"]; pb.inputs["Base Color"].default_value = (.95, .72, .12, 1)
pb.inputs["Roughness"].default_value = .4; pb.inputs["Emission Color"].default_value = (1, .7, .1, 1); pb.inputs["Emission Strength"].default_value = .3
pod.data.materials.append(pm); pod.modifiers.new("b", "BEVEL").width = .03

# two still leaves
for k, ang in enumerate((-58, 58)):
    me = petal_mesh(f"leaf{k}", 1.05, .42, -.10, -.06, (.004, .07, .012), (.02, .17, .03), 20, 10); me.materials.append(leaf_mat)
    ob = bpy.data.objects.new(f"leaf{k}", me); sc.collection.objects.link(ob)
    ob.rotation_euler = (math.radians(-6), 0, math.radians(ang)); ob.location = (0, 0, -.06)
    ob.modifiers.new("solid", "SOLIDIFY").thickness = .01; ob.modifiers.new("sub", "SUBSURF").levels = 1

# invisible floor that only catches the flower's shadow, so it lands on the film's background
bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, -.16))
bpy.context.active_object.is_shadow_catcher = True

# animation: bloom, then a seamless 45-degree turn
def ease(u): return u * u * (3 - 2 * u)
for f in range(1, BLOOM + LOOP + 1):
    u = min(1.0, (f - 1) / (BLOOM - 1))
    for ob, op, cl in petals:
        ob.rotation_euler = (math.radians(cl + (op - cl) * ease(u)), 0, 0)
        ob.keyframe_insert("rotation_euler", frame=f)
    turn = 0 if f <= BLOOM else 45 * (f - BLOOM) / LOOP
    pivot.rotation_euler = (0, 0, math.radians(-30 * (1 - ease(u)) + turn)); pivot.keyframe_insert("rotation_euler", frame=f)
    s = .55 + .45 * ease(u); pivot.scale = (s, s, s); pivot.keyframe_insert("scale", frame=f)
for ob in [pivot] + [p[0] for p in petals]:
    if ob.animation_data and ob.animation_data.action:
        for fc in getattr(ob.animation_data.action, "fcurves", []):
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"

# camera and light
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, -3.1, 1.75); cam.data.lens = 40
tgt = bpy.data.objects.new("tgt", None); tgt.location = (0, .1, .28); sc.collection.objects.link(tgt)
tc = cam.constraints.new("TRACK_TO"); tc.target = tgt
def light(name, loc, energy, size, color):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.size = size; l.color = color
    o = bpy.data.objects.new(name, l); o.location = loc; sc.collection.objects.link(o)
    o.rotation_euler = (0, 0, 0); c = o.constraints.new("TRACK_TO"); c.target = pivot
light("key", (-2.0, -1.6, 3.2), 240, 1.1, (1, .94, .84))
light("rim", (2.2, 2.6, 1.6), 300, 1.4, (1, .80, .55))
light("fill", (2.8, -2.2, .8), 40, 3.0, (.85, .92, 1))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (.03, .03, .035, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = .6

if "--still" in args:
    for f in [int(x) for x in args[args.index("--still") + 1].split(",")]:
        sc.frame_set(f); sc.render.filepath = V + f"render/lotus_still_{f}.png"; bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
