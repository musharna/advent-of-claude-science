"""Blender frames of the plant going from pressed to standing, on a clear background.
blender -b -P scene.py -- --out DIR [--times 6,12.5] [--range A B] [--spp 64] [--scale 100] [--style color|marked] [--quad]
marked = parts from the outline in ink, guessed parts in gray. Frames are RGBA PNG named by 30 fps frame number; existing files are skipped."""

import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "species")]
import build_lobelia as BL

import play as PL
import timeline as TL

argv = sys.argv[sys.argv.index("--") + 1 :]


def opt(flag, default, n=1):
    if flag not in argv:
        return default
    i = argv.index(flag)
    return argv[i + 1] if n == 1 else argv[i + 1 : i + 1 + n]


OUT, SPP, SCALE, STYLE = (
    opt("--out", "."),
    int(opt("--spp", 64)),
    int(opt("--scale", 100)),
    opt("--style", "color"),
)
MM = 0.001


def materials():
    mats = BL.make_materials()
    rm = bpy.data.materials.new("LS_Root")
    rm.use_nodes = True
    b = rm.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.24, 0.16, 0.09, 1)
    b.inputs["Roughness"].default_value = 0.85
    BL.upgrade_materials_for_render(mats[:6])
    marks = []
    for name, col in (("Ink", (0.006, 0.007, 0.006, 1)), ("Guess", (0.075, 0.073, 0.07, 1))):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        c = m.node_tree.nodes["Principled BSDF"]
        c.inputs["Base Color"].default_value = col
        c.inputs["Roughness"].default_value = 0.8
        c.inputs["Specular IOR Level"].default_value = 0.15
        if name == "Guess":  # mostly its own light, so that shade does not turn it black
            c.inputs["Base Color"].default_value = (0.02, 0.02, 0.019, 1)
            c.inputs["Emission Color"].default_value = (1.0, 0.97, 0.92, 1)
            c.inputs["Emission Strength"].default_value = float(opt("--glow", 0.13))
        marks.append(m)
    return mats + [rm], marks


def make_mesh(name, P, mats):
    """Mesh in the standing pose with coincident points welded, and which baked point each mesh point follows."""
    v, f, uv, mat = P.mesh[name]
    V = P.verts(name, 1.0) * MM
    key = np.round(V / 2e-6).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    faces, loops, slots, i = [], [], [], 0
    uv = np.asarray(uv, float)
    for fc, m in zip(f, mat):
        g = [int(inv[k]) for k in fc]
        keep = [j for j in range(len(g)) if g[j] != g[j - 1]]
        if len({g[j] for j in keep}) == len(keep) >= 3:
            faces.append([g[j] for j in keep])
            loops += [i + j for j in keep]
            slots.append(m)
        i += len(fc)
    assert i == len(uv), (name, i, len(uv))
    me = bpy.data.meshes.new(name)
    me.from_pydata(V[first].tolist(), [], faces)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv[loops].ravel())
    me.polygons.foreach_set("material_index", slots)
    me.polygons.foreach_set("use_smooth", [True] * len(faces))
    for m in mats:
        me.materials.append(m)
    me.update()
    return me, first


def guess(P, n):
    """Parts whose form or color does not come from the outline."""
    return P.kind[n] in ("flower", "fruit", "bud", "bract_assumed", "root") or n == "Leaf_hidden"


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    P = PL.Play()
    mats, marks = materials()
    sc = bpy.context.scene
    quad = "--quad" in argv
    plants = []
    start = P.swings(1)  # all four plants start in one arrangement; plants 2 to 4 then change theirs
    for q in range(4 if quad else 1):
        root = bpy.data.objects.new(f"Plant{q}", None)
        sc.collection.objects.link(root)
        objs = []
        for n in P.names:
            me, idx = make_mesh(n, P, mats)
            if STYLE == "marked":
                for i in range(len(me.materials)):
                    me.materials[i] = marks[int(guess(P, n))]
            ob = bpy.data.objects.new(f"{n}_{q}", me)
            ob.parent = root
            if P.color[n] and STYLE == "color":
                ob.color = P.color[n]
            sc.collection.objects.link(ob)
            objs.append((n, me, idx, float(P.d[n][4][2]) if P.d[n][0] == "turn" else None))
        swing = {
            n: (start[n], (x - start[n] + math.pi) % (2 * math.pi) - math.pi)
            for n, x in P.swings(q + 1).items()
        }
        plants.append((root, objs, swing))
    BL.setup_world(rot_z=0.6, strength=float(opt("--world", 0.95)))
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.get_devices()
    gpus = [d for d in prefs.devices if d.type == "CUDA"]
    for d in prefs.devices:
        d.use = d.type == "CUDA"
    if not gpus and "--cpu" not in argv:
        raise SystemExit("no CUDA device; set LD_LIBRARY_PATH=/usr/lib/wsl/lib")
    sc.cycles.device = "GPU" if gpus else "CPU"
    sc.cycles.samples = SPP
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.cycles.transparent_max_bounces = 16
    sc.cycles.transmission_bounces = 6
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = float(opt("--exposure", 0.35))
    sc.render.resolution_x, sc.render.resolution_y = TL.W, TL.H
    sc.render.resolution_percentage = SCALE
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens, cam_d.sensor_width, cam_d.sensor_fit = TL.LENS, TL.SENSOR, "VERTICAL"
    cam_d.sensor_height = TL.SENSOR
    cam_d.clip_end = 50
    if quad:  # no perspective, so the outer plants do not lean
        cam_d.type, cam_d.ortho_scale = "ORTHO", TL.H / TL.Q_PX * MM
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    fill_d = bpy.data.lights.new(
        "Fill", "SUN"
    )  # soft light from the camera, so leaves in shade keep their color
    fill_d.energy, fill_d.angle = float(opt("--fill", 1.2)), math.radians(60)
    fill = bpy.data.objects.new("Fill", fill_d)
    fill.parent = cam
    sc.collection.objects.link(fill)

    def set_time(t):
        if quad:
            vh, lift, sx = TL.H / TL.Q_PX, TL.quad_lift(t), TL.W / 2
            cz = (TL.Q_BASE - TL.H / 2) / TL.Q_PX
            a = 0.0  # facing the camera, so left stays left
        else:
            cz, vh, sx, lift = TL.camera(t)
            a = math.radians(TL.turn(t))
        dist = vh * TL.LENS / TL.SENSOR
        e = math.radians(lift)
        cam.location = (0, -dist * math.cos(e) * MM, (cz + dist * math.sin(e)) * MM)
        cam.rotation_euler = (math.pi / 2 - e, 0, 0)
        cam_d.shift_x = -(sx - TL.W / 2) / TL.H  # vertical fit: shift is in units of the frame height
        for q, (root, objs, swing) in enumerate(plants):
            if quad:
                s = TL.quad_pose(t)
                stem = s
                at = (TL.Q_X[q] - TL.W / 2) / TL.Q_PX
                x_ax = P.axis_x(0.5 * P.H, s) * s  # flat: same place as the outline
            else:
                stem = lambda z: TL.pose(t, z, P.H)
                at = 0.0
                # turn about the stem at the height the camera looks at, so the plant does not wander
                x_ax = P.axis_x(cz, stem(cz)) * TL.E(t, TL.T["press"], TL.T["press"] + 1.5)
            root.rotation_euler = (0, 0, a)
            root.location = (
                (at - x_ax * math.cos(a)) * MM,
                -x_ax * math.sin(a) * MM,
                0,
            )
            for n, me, idx, z in objs:
                if z is None:
                    V = P.verts(n, stem)
                elif quad:
                    V = P.verts(n, s, swing=(swing[n][0] + swing[n][1] * TL.quad_swing(t)) * s)
                else:
                    V = P.verts(n, TL.pose(t, z, P.H))
                me.vertices.foreach_set("co", (V[idx] * MM).astype(np.float32).ravel())
                me.update()

    if "--times" in argv:
        frames = [round(float(x) * TL.FPS) for x in opt("--times", "").split(",")]
    else:
        a, b = (
            float(x)
            for x in opt(
                "--range",
                (TL.Q0, TL.Q1) if quad else (TL.R0, TL.R1) if STYLE == "color" else (TL.G0, TL.G1),
                2,
            )
        )
        frames = list(range(round(a * TL.FPS), round(b * TL.FPS) + 1, int(opt("--step", 1))))
    os.makedirs(OUT, exist_ok=True)
    for f in frames:
        path = os.path.join(OUT, f"{f:05d}.png")
        if os.path.exists(path) and "--force" not in argv:
            continue
        set_time(f / TL.FPS)
        sc.render.filepath = path + ".part.png"
        bpy.ops.render.render(write_still=True)
        os.replace(path + ".part.png", path)
        print("FRAME_OK", f, flush=True)


main()
