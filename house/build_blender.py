"""Run using Blender in background mode. Rebuilds from sanitized local geometry and scalar fields."""

import base64
import json
import sys
import zlib
from pathlib import Path

import bpy
import numpy as np
import openvdb as vdb
from mathutils import Vector

if not bpy.app.background:
    raise RuntimeError("Use background Blender only")
bpy.ops.wm.read_factory_settings(use_empty=True)
w = Path(__file__).resolve().parent / "data"
out = Path.cwd() / "build" / "WaveMap"
p = out / "Pulse"
p.mkdir(exist_ok=True, parents=True)
D = json.loads((w / "model.json").read_text())
S = bpy.context.scene
S.name = "01  Pulse"
S.frame_start = 1
S.frame_end = 336
S.render.fps = 12
S.render.filepath = "//Render/Pulse_"
S.world = bpy.data.worlds.new("Midnight")
S.world.color = (0.005, 0.009, 0.024)
S.world.use_nodes = True
S.world.node_tree.nodes.get("Background").inputs[0].default_value = (0.003, 0.006, 0.017, 1.0)
S.render.engine = "BLENDER_EEVEE"
S.view_settings.view_transform = "Standard"
S.render.resolution_x = 1600
S.render.resolution_y = 1000
S.render.resolution_percentage = 100
S.eevee.taa_render_samples = 24
for pos, power in [((10, -7, 12), 2000), ((-7, 3, 10), 1500), ((3, 9, 12), 1350)]:
    light = bpy.data.lights.new("Softbox", "AREA")
    light.energy = power
    light.size = 9
    obj = bpy.data.objects.new("Softbox", light)
    S.collection.objects.link(obj)
    obj.location = pos
    obj.rotation_euler = (Vector((1, 0, 1)) - obj.location).to_track_quat("-Z", "Y").to_euler()


def col(name, owner):
    a = bpy.data.collections.new(name)
    owner.collection.children.link(a)
    return a


def obj(label, d, c):
    a = bpy.data.objects.new(label, d)
    c.objects.link(a)
    return a


def color(h):
    return [float(int(h[i : i + 2], 16) / 255) ** 2.2 for i in [0, 2, 4]] + [1.0]


def mat(name, h, alpha, glow=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = color(h)
    m.use_nodes = True
    tree = m.node_tree
    bs = tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = color(h)
    bs.inputs["Roughness"].default_value = 0.71
    bs.inputs["Emission Color"].default_value = color(h)
    bs.inputs["Emission Strength"].default_value = glow
    if alpha < 1:
        m.surface_render_method = "BLENDED"
        m.use_transparency_overlap = True
        t = tree.nodes.new("ShaderNodeBsdfTransparent")
        mix = tree.nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = alpha
        tree.links.new(t.outputs[0], mix.inputs[1])
        tree.links.new(bs.outputs[0], mix.inputs[2])
        tree.links.new(mix.outputs[0], tree.nodes.get("Material Output").inputs[0])
        t.location = (-180, 300)
        mix.location = (290, 100)
    return m


home = bpy.data.scenes.new("02  House and lot")
home.world = S.world
home.render.engine = "BLENDER_EEVEE"
home.view_settings.view_transform = "AgX"
home.render.resolution_x = 1600
home.render.resolution_y = 1200
home.render.resolution_percentage = 100
for o in S.objects:
    if o.type == "LIGHT":
        home.collection.objects.link(o)
home.eevee.taa_render_samples = 48
for pos, watt in [((5, 18, 9), 2650), ((-6, 16, 6), 1520)]:
    a = bpy.data.lights.new("Front fill", "AREA")
    a.shape = "DISK"
    a.size = 9
    a.energy = watt
    l = obj("Front fill", a, home.collection)
    l.location = pos
    l.rotation_euler = (Vector((1, 6, 2)) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


def camera(s, pos, loc, scale):
    c = obj(s.name + "  /  camera", bpy.data.cameras.new("Orthographic"), s.collection)
    c.location = pos
    c.rotation_euler = (Vector(loc) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    c.data.type = "ORTHO"
    c.data.ortho_scale = scale
    s.camera = c


camera(home, (-17, 31, 17), (1.5, 1, 2), 33)
camera(S, (25, -22, 13), (1.3, 0.9, 1.35), 24.0)
S.eevee.volumetric_tile_size = "2"
S.eevee.volumetric_samples = 124
names = ["Basement", "Main", "Upper", "Garage"]
mc = {}
for ix, s in enumerate([S, home]):
    levels = [col("Level " + str(j) + "  /  " + name, s) for j, name in enumerate(names)]
    roofs = col("Roof  /  inferred profile", s)
    for d in D["mesh"]:
        l = d["layer"]
        k = d["mat"]
        i = d["z"]
        roof = l == "Roof and fascia"
        wall = l in [
            "Structure",
            "Inferred closure",
            "Joinery",
            "Exterior details",
            "Garage finish",
        ]
        slab = l == "Platform"
        steps = l.startswith("Stair")
        alpha = 1.0
        if ix == 0:
            alpha = (
                0.033
                if roof
                else (
                    0.056
                    if wall
                    else (0.105 if slab else (0.58 if steps else (0.17 if l != "Router" else 1.0)))
                )
            )
        elif k == "Glass":
            alpha = 0.54
        clr = (
            D["palette"][k]
            if ix or steps or l == "Router"
            else ("7d9abd" if wall or roof else "8b9fa6" if slab else D["palette"][k])
        )
        key = (k, alpha, ix, clr)
        if key not in mc:
            mc[key] = mat(
                ("House" if ix else "Section") + "  /  " + k,
                clr,
                alpha,
                4 if k in ["Beacon", "WallLight"] else (0.38 if ix == 0 else 0),
            )
        g = bpy.data.meshes.new(names[i] + "  /  " + k)
        g.from_pydata(d["v"], [], d["f"])
        g.update()
        g.materials.append(mc[key])
        o = obj(names[i] + "  /  " + l + "  /  " + k, g, roofs if roof else levels[i])
        if ix and not roof and not slab:
            b = o.modifiers.new("Chamfer", "BEVEL")
            b.width = 0.008
            b.segments = 2
site = col("Approximate surroundings", home)
data = np.frombuffer(
    zlib.decompress(base64.b64decode(D["extras"][0])), dtype=[("xyz", "<i2", 3), ("rgb", "u1", 3)]
)
for i, c in enumerate(np.unique(data["rgb"], axis=0)):
    xyz = data["xyz"][(data["rgb"] == c).all(1)] / 500.0
    geo = bpy.data.meshes.new("Site")
    geo.from_pydata(xyz.tolist(), [], np.arange(len(xyz)).reshape(-1, 3).tolist())
    geo.update()
    geo.materials.append(mat("Site finish", bytes(c).hex(), 1, 0.25))
    obj("Site " + str(i), geo, site)
for b in range(3):
    paths = np.frombuffer(
        zlib.decompress((w / f"field{b}.zlib").read_bytes()), dtype=np.uint8
    ).reshape(112, 60, 100, 88)
    S.timeline_markers.new(["2.4 GHz", "5 GHz", "6 GHz"][b] + "   /   one burst", frame=b * 112 + 1)
    for j, frame in enumerate(paths):
        path = p / f"Pulse_{1 + j + b * 112:04}.vdb"
        if path.exists() and "--reuse" in sys.argv:
            continue
        g = vdb.FloatGrid()
        g.gridClass = vdb.GridClass.FOG_VOLUME
        g.name = "density"
        g.transform = vdb.createLinearTransform(voxelSize=0.15)
        g.transform.postTranslate((-4.8, -6.6, -2.85))
        g.copyFromArray(np.ascontiguousarray(frame.transpose(2, 1, 0), "f") / 50.0)
        vdb.write(str(path), grids=[g])
    print("saved band", b, flush=True)
d = bpy.data.volumes.new("Router  /  single pulse")
d.filepath = "//Pulse/Pulse_0001.vdb"
d.is_sequence = True
d.frame_start = 1
d.frame_duration = 336
d.sequence_mode = "CLIP"
d.display.density = 0.22
o = obj("Signal  /  336 solver frames", d, S.collection)
m = bpy.data.materials.new("Pulse energy  /  local dB")
m.use_nodes = True
t = m.node_tree
t.nodes.clear()


def node(kind, x, y):
    a = t.nodes.new("ShaderNode" + kind)
    a.location = (x * 230, y * 240)
    return a


def link(a, b):
    t.links.new(a, b)


val = node("VolumeInfo", -4, 0).outputs["Density"]
ramp = node("ValToRGB", -2, 1)
cr = ramp.color_ramp
cr.elements.remove(cr.elements[1])
for j, (v, c) in enumerate(
    [
        (0, "000000"),
        (0.14, "07011e"),
        (0.26, "2e108e"),
        (0.37, "8752ff"),
        (0.48, "ff3c95"),
        (0.6, "ff8544"),
        (0.78, "ffe175"),
        (1, "ffffd5"),
    ]
):
    e = cr.elements.new(v) if j else cr.elements[0]
    e.position = v
    e.color = color(c)
link(val, ramp.inputs[0])
scale = node("MapRange", -2, -1)
scale.inputs[1].default_value = 0.245
scale.inputs[2].default_value = 0.73
scale.inputs[3].default_value = 0
scale.inputs[4].default_value = 0.43
link(val, scale.inputs[0])
vol = node("VolumePrincipled", 0, 1)
vol.inputs["Density"].default_value = 0
vol.inputs["Density Attribute"].default_value = ""
vol.inputs["Color Attribute"].default_value = ""
link(ramp.outputs[0], vol.inputs["Emission Color"])
link(scale.outputs[0], vol.inputs["Emission Strength"])
link(vol.outputs[0], node("OutputMaterial", 2, 1).inputs["Volume"])
d.materials.append(m)
S.frame_set(139)
bpy.data.texts.new("START HERE").write(
    "WaveMap • Render with F12. One simulated basement source. Frames 1–112, 113–224 and 225–336 correspond to 2.4, 5 and 6 GHz. Keep Pulse alongside this file. Scene 02 shows the assembled building and approximate site. Simplified vehicles. Relative energy and scaled time. No photographic textures."
)
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        area.spaces.active.region_3d.view_perspective = "CAMERA"
        area.spaces.active.overlay.show_overlays = False
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(
    filepath=str(out / "WaveMap.blend"), compress=False, relative_remap=False
)
if "g" in globals():
    del g
