"""A flowering Lobelia siphilitica from the species description: materials, light and assembly in Blender.
The video uses its materials and light; lob_geom.py makes the flowers and leaves, lob_textures.py the textures.
Run: blender -b -P build_lobelia.py -- [--seed 3] [--out out]   (metres in the scene, mm in lob_geom)"""

import json
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lob_geom as G  # noqa: E402
import lob_textures as TX  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
SEED = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 3
OUT = argv[argv.index("--out") + 1] if "--out" in argv else os.path.join(HERE, "out")
TEXDIR = os.path.join(HERE, "textures")
HDRI = os.path.join(HERE, "hdri", "meadow_2.hdr")
os.makedirs(OUT, exist_ok=True)
os.makedirs(TEXDIR, exist_ok=True)
MM = 0.001
DEG = np.pi / 180


# ----------------------------------------------------------------------------- textures
def make_textures():
    rng = np.random.default_rng(7)
    alb, nrm, _ = TX.leaf_maps(rng)
    TX.write_png(os.path.join(TEXDIR, "leaf_albedo.png"), alb)
    TX.write_png(os.path.join(TEXDIR, "leaf_normal.png"), nrm)
    TX.write_png(os.path.join(TEXDIR, "petal_atlas.png"), TX.petal_atlas(rng))


def load_img(name, colorspace="sRGB"):
    img = bpy.data.images.load(os.path.join(TEXDIR, name), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


# ----------------------------------------------------------------------------- materials
def _principled(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    return m, nt, bsdf, nt.nodes["Material Output"]


def make_materials():
    """Plain Principled materials first (what glTF can carry); render extras are added later."""
    mats = {}
    # leaf
    m, nt, b, out = _principled("LS_Leaf")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_img("leaf_albedo.png")
    tex.name = "albedo"
    ntex = nt.nodes.new("ShaderNodeTexImage")
    ntex.image = load_img("leaf_normal.png", "Non-Color")
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 1.0
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.58
    mats["LS_Leaf"] = m
    # corolla
    m, nt, b, out = _principled("LS_Corolla")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_img("petal_atlas.png")
    tex.name = "albedo"
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.72
    mats["LS_Corolla"] = m
    # stem / pedicel / hypanthium
    m, nt, b, out = _principled("LS_Stem")
    b.inputs["Base Color"].default_value = (0.165, 0.270, 0.060, 1)
    b.inputs["Roughness"].default_value = 0.50
    mats["LS_Stem"] = m
    # anther tube
    m, nt, b, out = _principled("LS_Anther")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_img("petal_atlas.png")
    tex.name = "albedo"
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.62
    mats["LS_Anther"] = m
    # hairs
    m, nt, b, out = _principled("LS_Hair")
    b.inputs["Base Color"].default_value = (0.86, 0.88, 0.80, 1)
    b.inputs["Roughness"].default_value = 0.35
    mats["LS_Hair"] = m
    # calyx lobes, auricles and hypanthium: lighter yellow-green than the leaves
    m, nt, b, out = _principled("LS_Calyx")
    b.inputs["Base Color"].default_value = (0.215, 0.325, 0.080, 1)
    b.inputs["Roughness"].default_value = 0.55
    mats["LS_Calyx"] = m
    return [mats[n] for n in G.MATERIAL_NAMES]


def _insert_translucency(m, weight, tint=(1, 1, 1), boost=1.0):
    """Mix a Translucent BSDF (thin-sheet light transmission) into a Principled material."""
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    out = nt.nodes["Material Output"]
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
    mixs = nt.nodes.new("ShaderNodeMixShader")
    mixs.inputs[0].default_value = weight
    src = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].links else None
    if src is not None:
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs[0].default_value = 1.0
        nt.links.new(src, mul.inputs[6])
        mul.inputs[7].default_value = (
            tint[0] * boost,
            tint[1] * boost,
            tint[2] * boost,
            1,
        )
        nt.links.new(mul.outputs[2], tr.inputs["Color"])
    else:
        c = b.inputs["Base Color"].default_value
        tr.inputs["Color"].default_value = (
            c[0] * tint[0] * boost,
            c[1] * tint[1] * boost,
            c[2] * tint[2] * boost,
            1,
        )
    if b.inputs["Normal"].links:
        nt.links.new(b.inputs["Normal"].links[0].from_socket, tr.inputs["Normal"])
    nt.links.new(b.outputs[0], mixs.inputs[1])
    nt.links.new(tr.outputs[0], mixs.inputs[2])
    nt.links.new(mixs.outputs[0], out.inputs["Surface"])


def upgrade_materials_for_render(mats):
    """Cycles-only refinements. Not exported to glTF (the .glb keeps the plain PBR set)."""
    leaf, cor, stem, anth, hair, cal = mats
    # ---- leaf: paler matte underside, per-leaf hue shift, senescence via object color, translucency
    nt = leaf.node_tree
    b = nt.nodes["Principled BSDF"]
    tex = nt.nodes["albedo"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs[3].default_value = 0.478
    mr.inputs[4].default_value = 0.512
    nt.links.new(oi.outputs["Random"], mr.inputs[0])
    nt.links.new(mr.outputs[0], hsv.inputs["Hue"])
    mrv = nt.nodes.new("ShaderNodeMapRange")
    mrv.inputs[3].default_value = 0.74
    mrv.inputs[4].default_value = 0.98
    nt.links.new(oi.outputs["Random"], mrv.inputs[0])
    nt.links.new(mrv.outputs[0], hsv.inputs["Value"])
    nt.links.new(tex.outputs["Color"], hsv.inputs["Color"])
    sen = nt.nodes.new("ShaderNodeMix")  # multiply by object color (white = healthy)
    sen.data_type = "RGBA"
    sen.blend_type = "MULTIPLY"
    sen.inputs[0].default_value = 1.0
    nt.links.new(hsv.outputs[0], sen.inputs[6])
    nt.links.new(oi.outputs["Color"], sen.inputs[7])
    under = nt.nodes.new("ShaderNodeMix")
    under.data_type = "RGBA"
    nt.links.new(geo.outputs["Backfacing"], under.inputs[0])
    pale = nt.nodes.new("ShaderNodeMix")
    pale.data_type = "RGBA"
    pale.inputs[0].default_value = 0.35
    nt.links.new(sen.outputs[2], pale.inputs[6])
    pale.inputs[7].default_value = (0.22, 0.33, 0.16, 1)
    nt.links.new(sen.outputs[2], under.inputs[6])
    nt.links.new(pale.outputs[2], under.inputs[7])
    nt.links.new(under.outputs[2], b.inputs["Base Color"])
    rough = nt.nodes.new("ShaderNodeMapRange")
    rough.inputs[3].default_value = 0.58
    rough.inputs[4].default_value = 0.72
    nt.links.new(geo.outputs["Backfacing"], rough.inputs[0])
    nt.links.new(rough.outputs[0], b.inputs["Roughness"])
    b.inputs["Specular IOR Level"].default_value = 0.25
    b.inputs["Coat Weight"].default_value = 0.0
    b.inputs["Coat Roughness"].default_value = 0.25
    _insert_translucency(leaf, 0.22, tint=(1.25, 1.35, 0.55), boost=1.0)
    # ---- corolla: velvety sheen, fine cell-level bump, strong translucency
    nt = cor.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Sheen Weight"].default_value = 0.22
    b.inputs["Sheen Roughness"].default_value = 0.45
    b.inputs["Specular IOR Level"].default_value = 0.15
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2600, 90, 1)  # elongated cells along the petal
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.0
    nz.inputs["Detail"].default_value = 3.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.40
    bump.inputs["Distance"].default_value = 0.0002
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs[0], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])
    _insert_translucency(cor, 0.34, tint=(1.0, 0.95, 1.1), boost=1.0)
    # ---- stem: streaked green, purple-flushed toward the base, slight translucency
    nt = stem.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (900, 900, 25)
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.0
    nz.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs[0], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = (0.075, 0.140, 0.030, 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (0.160, 0.255, 0.060, 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs[0])
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    zr = nt.nodes.new("ShaderNodeMapRange")
    zr.inputs[1].default_value = 0.0
    zr.inputs[2].default_value = 0.22
    zr.inputs[3].default_value = 0.55
    zr.inputs[4].default_value = 0.0
    nt.links.new(sep.outputs["Z"], zr.inputs[0])
    flush = nt.nodes.new("ShaderNodeMix")
    flush.data_type = "RGBA"
    nt.links.new(zr.outputs[0], flush.inputs[0])
    nt.links.new(ramp.outputs[0], flush.inputs[6])
    flush.inputs[7].default_value = (0.150, 0.075, 0.085, 1)
    nt.links.new(flush.outputs[2], b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.0003
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])
    b.inputs["Specular IOR Level"].default_value = 0.45
    b.inputs["Subsurface Weight"].default_value = 0.15
    b.inputs["Subsurface Radius"].default_value = (0.0012, 0.0020, 0.0006)
    b.inputs["Subsurface Scale"].default_value = 1.0
    # ---- hairs: bright, glassy-white trichomes
    _insert_translucency(hair, 0.55, boost=1.1)
    hair.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.8
    _insert_translucency(cal, 0.25, tint=(1.2, 1.3, 0.6))


# ----------------------------------------------------------------------------- meshes / objects
def make_mesh(name, mb, mats, weld=1.5e-6):
    V, F, UV, MAT = mb.arrays(MM)
    if not (np.isfinite(V).all() and np.isfinite(UV).all()):
        raise ValueError(f"{name}: non-finite geometry ({int((~np.isfinite(V)).sum())} bad coords)")
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], F)
    uvl = me.uv_layers.new(name="UVMap")
    uvl.data.foreach_set("uv", UV.ravel())
    me.polygons.foreach_set("material_index", MAT)
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    for m in mats:
        me.materials.append(m)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld)
    bm.to_mesh(me)
    bm.free()
    me.update()
    return me


class Plant:
    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        r = self.rng
        self.H = r.uniform(840, 900)
        self.h_raceme = self.H * r.uniform(0.72, 0.75)
        self.sway = (
            r.uniform(-1, 1),
            r.uniform(-1, 1),
            r.uniform(0.6, 1.4),
            r.uniform(0, 6.28),
            r.uniform(0, 6.28),
        )

    def axis(self, h):
        return G.stem_axis(np.asarray(h, float), self.H, self.sway)

    def organ_matrix(self, h, phi, elev, roll=0.0, sink=0.85, scale=1.0):
        p = self.axis(h)
        tz = G.unit(self.axis(h + 1.0) - self.axis(h - 1.0))
        rad = np.array([np.cos(phi), np.sin(phi), 0.0])
        rad = G.unit(rad - np.dot(rad, tz) * tz)
        X = np.cos(elev) * rad + np.sin(elev) * tz
        Z = -np.sin(elev) * rad + np.cos(elev) * tz
        if roll:
            Rm = G.rot_axis(X, roll)
            Z = Rm @ Z
        Y = np.cross(Z, X)
        o = (p + rad * float(G.stem_radius(h, self.H, self.h_raceme)) * sink) * MM
        M = Matrix.Identity(4)
        for i in range(3):
            M[i][0], M[i][1], M[i][2], M[i][3] = (
                X[i] * scale,
                Y[i] * scale,
                Z[i] * scale,
                o[i],
            )
        return M


def build(seed):
    make_textures()
    mats = make_materials()
    plant = Plant(seed)
    rng = plant.rng
    H, hr = plant.H, plant.h_raceme
    col = bpy.data.collections.new("Lobelia_siphilitica")
    bpy.context.scene.collection.children.link(col)
    root = bpy.data.objects.new("Lobelia_siphilitica", None)
    root.empty_display_size = 0.05
    col.objects.link(root)
    stats = {"seed": seed, "height_mm": round(H, 1), "raceme_from_mm": round(hr, 1)}

    def add(name, mesh, M, color=None):
        ob = bpy.data.objects.new(name, mesh)
        ob.matrix_world = M
        ob.parent = root
        if color is not None:
            ob.color = color
        col.objects.link(ob)
        return ob

    # ---- stem
    add(
        "Stem",
        make_mesh("Stem", G.build_stem(rng, H, hr, plant.sway), mats),
        Matrix.Identity(4),
    )

    # ---- cauline leaves: alternate (spiral), sessile, largest around mid-stem
    phi = rng.uniform(0, 2 * np.pi)
    h = 42.0
    n_leaf = 0
    while h < hr - 7:
        q = (h - 42.0) / (hr - 56.0)
        L = float(np.interp(q, [0, 0.15, 0.42, 0.75, 1.0], [62, 105, 135, 110, 72])) * rng.uniform(0.9, 1.1)
        Wd = L * rng.uniform(0.30, 0.38)
        old = q < 0.08
        arch0 = float(np.interp(q, [0, 0.4, 1.0], [24, 42, 56])) + rng.normal(0, 5)
        droop = rng.uniform(22, 40) + (22 if old else 0)
        mb = G.build_leaf(
            rng,
            L,
            Wd,
            n_teeth=int(rng.integers(17, 25)),
            arch0=arch0,
            droop=droop,
            fold=rng.uniform(11, 20),
            wave=rng.uniform(0.7, 1.5),
            twist=rng.normal(0, 14),
            hairs=30,
        )
        color = None
        if old:  # the lowest leaves are yellowing by anthesis
            k = rng.uniform(0.3, 1.0)
            color = (1 + 0.45 * k, 1 + 0.15 * k, 1 - 0.35 * k, 1)
        add(
            f"Leaf_{n_leaf:02d}",
            make_mesh(f"Leaf_{n_leaf:02d}", mb, mats),
            plant.organ_matrix(h, phi, 0.0, roll=rng.normal(0, 0.08)),
            color,
        )
        n_leaf += 1
        phi += (137.5 + rng.normal(0, 9)) * DEG
        h += float(np.interp(q, [0, 0.3, 1.0], [10, 15, 11])) * rng.uniform(0.8, 1.2)
    stats["cauline_leaves"] = n_leaf

    # ---- raceme: one flower per node in the axil of a leafy bract; opens from the bottom up
    flowers = []
    for i in range(5):
        mb, p = G.build_open_flower(rng)
        flowers.append((make_mesh(f"Flower_open_{i}", mb, mats), p))
    bud_ts = [1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.12]
    buds = [make_mesh(f"Bud_{int(t * 100):03d}", G.build_bud(rng, t)[0], mats) for t in bud_ts]
    bract_meshes = []
    for i in range(7):
        mb = G.build_leaf(
            rng,
            40.0,
            40.0 * rng.uniform(0.24, 0.30),
            n_teeth=int(rng.integers(9, 13)),
            arch0=0.0,
            droop=rng.uniform(15, 40),
            fold=rng.uniform(14, 24),
            wave=rng.uniform(0.5, 1.2),
            twist=rng.normal(0, 10),
            nv=6,
            hairs=46,
            tooth_amp=0.085,
            base_rows=22,
        )
        bract_meshes.append(make_mesh(f"Bract_{i}", mb, mats))
    nodes = []
    h = hr
    while h < H - 9:
        nodes.append(h)
        f = (h - hr) / (H - hr)
        h += (5.0 * (1 - f) ** 1.2 + 2.0) * rng.uniform(0.85, 1.15)
    n = len(nodes)
    n_open = n_bud = 0
    fruits = [make_mesh(f"Fruit_{i}", G.build_fruit(rng)[0], mats) for i in range(3)]
    n_fruit_nodes = int(rng.integers(3, 6))
    n_fruit = 0
    for k, h in enumerate(nodes):
        f = k / (n - 1)
        phi += (137.5 + rng.normal(0, 8)) * DEG
        b_len = float(np.interp(f, [0, 0.15, 0.45, 1.0], [58, 40, 22, 7])) * rng.uniform(0.85, 1.15)
        ph = phi + rng.normal(0, 0.10)
        if k < n_fruit_nodes:  # the raceme opens from the bottom: oldest flowers are spent
            kind, me = "Fruit", fruits[k % len(fruits)]
            el = rng.uniform(34, 52) * DEG
            roll, sc = rng.normal(0, 0.15), rng.uniform(0.95, 1.05)
            n_fruit += 1
        elif f < 0.45:
            kind, (me, p) = "Flower", flowers[int(rng.integers(len(flowers)))]
            el = rng.uniform(26, 42) * DEG
            roll, sc = rng.normal(0, 0.10), rng.uniform(0.94, 1.06)
            n_open += 1
        else:
            t = float(np.interp(f, [0.45, 0.58, 0.78, 1.0], [1.0, 0.72, 0.38, 0.08]))
            j = int(np.argmin([abs(t - bt) for bt in bud_ts]))
            kind, me = "Bud", buds[j]
            el = (float(np.interp(t, [0, 1], [74, 46])) + rng.normal(0, 4)) * DEG
            roll, sc = rng.normal(0, 0.15), float(np.clip(t / bud_ts[j], 0.85, 1.12))
            n_bud += 1
        # the bract subtends its flower: always held below it, never through it
        b_el = max(el - rng.uniform(14, 26) * DEG, 4 * DEG)
        add(
            f"Bract_n{k:02d}",
            bract_meshes[k % len(bract_meshes)],
            plant.organ_matrix(h - 0.8, phi, b_el, roll=rng.normal(0, 0.12), scale=b_len / 40.0),
        )
        add(f"{kind}_n{k:02d}", me, plant.organ_matrix(h, ph, el, roll=roll, scale=sc))
    # apical tuft of the youngest bracts
    for k in range(7):
        phi += 137.5 * DEG
        add(
            f"Bract_apex{k}",
            bract_meshes[k % len(bract_meshes)],
            plant.organ_matrix(
                H - 8 + k * 1.0,
                phi,
                rng.uniform(68, 82) * DEG,
                scale=rng.uniform(0.10, 0.17),
            ),
        )
    stats.update(
        raceme_nodes=n,
        open_flowers=n_open,
        buds=n_bud,
        spent_flowers=n_fruit,
        raceme_length_mm=round(H - hr, 1),
        flower_params_mm=[{k: round(float(v), 2) for k, v in p.items()} for _, p in flowers],
    )
    return col, root, mats, plant, stats


# ----------------------------------------------------------------------------- scene
def setup_world(rot_z=0.0, strength=1.0):
    w = bpy.data.worlds.new("Meadow")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    img = bpy.data.images.load(HDRI, check_existing=True)
    # blurred copy for camera rays = out-of-focus meadow behind the plant
    blur_path = os.path.join(HERE, "hdri", "meadow_2_blur.hdr")
    if not os.path.exists(blur_path):
        wd, ht = img.size
        px = np.empty(wd * ht * 4, np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(ht, wd, 4)
        f = 8
        small = px[: ht // f * f, : wd // f * f].reshape(ht // f, f, wd // f, f, 4).mean((1, 3))
        small = np.minimum(small, 6.0)  # keep the sun from blooming into a white blob
        for _ in range(3):  # separable binomial blur, wraps in longitude
            small = (np.roll(small, 1, 1) + 2 * small + np.roll(small, -1, 1)) / 4
            small[1:-1] = (small[:-2] + 2 * small[1:-1] + small[2:]) / 4
        b = bpy.data.images.new("meadow_2_blur", small.shape[1], small.shape[0], float_buffer=True)
        b.pixels.foreach_set(small.astype(np.float32).ravel())
        b.filepath_raw = blur_path
        b.file_format = "HDR"
        b.save()
    blur = bpy.data.images.load(blur_path, check_existing=True)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "EnvRotation"
    mp.inputs["Rotation"].default_value = (0, 0, rot_z)
    e1 = nt.nodes.new("ShaderNodeTexEnvironment")
    e1.image = img
    e2 = nt.nodes.new("ShaderNodeTexEnvironment")
    e2.image = blur
    e2.interpolation = "Cubic"
    lp = nt.nodes.new("ShaderNodeLightPath")
    mixc = nt.nodes.new("ShaderNodeMix")
    mixc.data_type = "RGBA"
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.name = "Background"
    bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs[0], e1.inputs["Vector"])
    nt.links.new(mp.outputs[0], e2.inputs["Vector"])
    nt.links.new(lp.outputs["Is Camera Ray"], mixc.inputs[0])
    nt.links.new(e1.outputs[0], mixc.inputs[6])
    nt.links.new(e2.outputs[0], mixc.inputs[7])
    nt.links.new(mixc.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs["Surface"])


def add_camera(name, target, dist, az, el, lens, fstop, focus=None, res=(1400, 2100)):
    cam = bpy.data.cameras.new(name)
    cam.lens = lens
    cam.sensor_width = 36
    cam.clip_start = 0.01
    cam.clip_end = 100
    ob = bpy.data.objects.new(name, cam)
    t = np.asarray(target, float)
    d = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    pos = t + d * dist
    fwd = G.unit(t - pos)
    right = G.unit(np.cross(fwd, [0, 0, 1.0]))
    up = np.cross(right, fwd)
    M = Matrix.Identity(4)
    for i in range(3):
        M[i][0], M[i][1], M[i][2], M[i][3] = right[i], up[i], -fwd[i], pos[i]
    ob.matrix_world = M
    cam.dof.use_dof = True
    cam.dof.aperture_fstop = fstop
    cam.dof.focus_distance = float(
        np.linalg.norm((np.asarray(focus, float) if focus is not None else t) - pos)
    )
    ob["res_x"], ob["res_y"] = res
    bpy.context.scene.collection.objects.link(ob)
    return ob


def setup_scene(plant, root):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 256
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 10
    sc.cycles.transparent_max_bounces = 16
    sc.cycles.transmission_bounces = 8
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.film_transparent = False
    setup_world(rot_z=0.6, strength=1.0)
    # ground: shadow catcher so the plant stands in the (blurred) meadow
    stage = bpy.data.collections.new("Stage")
    sc.collection.children.link(stage)
    bpy.ops.mesh.primitive_plane_add(size=8)
    g = bpy.context.active_object
    g.name = "Ground_shadow_catcher"
    g.is_shadow_catcher = True
    for c in g.users_collection:
        c.objects.unlink(g)
    stage.objects.link(g)

    H = plant.H * MM
    mid = plant.axis(plant.H * 0.5) * MM
    rmid = plant.axis((plant.H + plant.h_raceme) / 2) * MM
    add_camera("Cam_full", (mid[0], mid[1], H * 0.49), 1.85, 0.6, 4 * DEG, 85, 8, focus=rmid)
    add_camera("Cam_raceme", (rmid[0], rmid[1], rmid[2] + 0.01), 1.0, 0.6, 2 * DEG, 100, 5.6)
    add_camera("Cam_leaves", (mid[0], mid[1], H * 0.36), 0.95, 0.9, 12 * DEG, 85, 6.3)
    # macro of one open flower: pick the open flower whose axis is closest to side-on to az=0.6
    best, best_s = None, -9
    view = np.array([np.cos(0.6), np.sin(0.6), 0])
    for ob in root.children:
        if ob.name.startswith("Flower_n"):
            x = np.array(ob.matrix_world.col[0][:3])
            x /= np.linalg.norm(x)
            s = abs(np.cross(x, view)[2]) + 0.4 * np.dot(x, view) + 0.3 * ob.matrix_world.translation.z
            if s > best_s:
                best, best_s = ob, s
    Mw = best.matrix_world
    ctr = np.array((Mw @ Matrix.Translation((0.017, 0, 0.0))).translation)
    xdir = np.array(Mw.col[0][:3])
    xdir /= np.linalg.norm(xdir)
    az = np.arctan2(xdir[1], xdir[0])
    add_camera("Cam_macro_side", ctr, 0.125, az + 1.25, 6 * DEG, 100, 16, res=(1800, 1350))
    add_camera("Cam_macro_front", ctr, 0.125, az + 0.30, -2 * DEG, 100, 16, res=(1800, 1350))
    sc.camera = bpy.data.objects["Cam_full"]
    sc["macro_flower"] = best.name


def export_glb(col, path):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in col.all_objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = col.all_objects[0]
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_yup=True,
        export_image_format="AUTO",
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col, root, mats, plant, stats = build(SEED)
    glb = os.path.join(OUT, "lobelia_siphilitica.glb")
    export_glb(col, glb)
    upgrade_materials_for_render(mats)
    setup_scene(plant, root)
    tris = 0
    uniq = set()
    for ob in col.all_objects:
        if ob.type == "MESH":
            ob.data.calc_loop_triangles()
            tris += len(ob.data.loop_triangles)
            uniq.add(ob.data.name)
    stats.update(
        objects=len(col.all_objects),
        unique_meshes=len(uniq),
        triangles_instanced=tris,
        glb_bytes=os.path.getsize(glb),
    )
    with open(os.path.join(OUT, "build_stats.json"), "w") as f:
        json.dump(stats, f, indent=1)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "lobelia_siphilitica.blend"))
    print(
        "BUILD_OK",
        json.dumps({k: v for k, v in stats.items() if k != "flower_params_mm"}),
    )


if __name__ == "__main__":
    main()
