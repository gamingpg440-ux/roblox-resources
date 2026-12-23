import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Euler
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

BLEND_OUT = os.path.join(SCRIPT_DIR, "VoidCrystalRhino.blend")
FBX_CLEAN = os.path.join(SCRIPT_DIR, "VoidCrystalRhino.fbx")
GLB_CLEAN = os.path.join(SCRIPT_DIR, "VoidCrystalRhino.glb")
FBX_AURA = os.path.join(SCRIPT_DIR, "VoidCrystalRhino_WithAura.fbx")
GLB_AURA = os.path.join(SCRIPT_DIR, "VoidCrystalRhino_WithAura.glb")
RENDER_HERO = os.path.join(SCRIPT_DIR, "preview_rhino_hero.png")
RENDER_SIDE = os.path.join(SCRIPT_DIR, "preview_rhino_back_side.png")


# ---------------------------------------------------------------------------
# Procedural Texture Generation
# ---------------------------------------------------------------------------
def save_rgba_png(arr_rgba: np.ndarray, filepath: str):
    h, w, _ = arr_rgba.shape
    img = bpy.data.images.new(os.path.basename(filepath), width=w, height=h, alpha=True)
    img.pixels.foreach_set(arr_rgba.astype(np.float32).ravel())
    img.filepath_raw = filepath
    img.file_format = "PNG"
    img.save()
    return img


def voronoi_edge_field(res: int, num_pts: int, seed: int, wrap: bool = True):
    rng = np.random.default_rng(seed)
    pts = rng.random((num_pts, 2), dtype=np.float32)
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    d1 = np.full((res, res), 1e9, dtype=np.float32)
    d2 = np.full((res, res), 1e9, dtype=np.float32)
    cell_id = np.zeros((res, res), dtype=np.int32)
    for i in range(num_pts):
        dx = np.abs(xx - pts[i, 0])
        dy = np.abs(yy - pts[i, 1])
        if wrap:
            dx = np.minimum(dx, 1.0 - dx)
            dy = np.minimum(dy, 1.0 - dy)
        dist = np.sqrt(dx * dx + dy * dy)
        m = dist < d1
        d2 = np.where(m, d1, np.minimum(d2, dist))
        d1 = np.where(m, dist, d1)
        cell_id = np.where(m, i, cell_id)
    return d2 - d1, cell_id


def generate_textures():
    print("[TEX] Generating Void Crystal Rhino textures...")
    res = 512
    rng = np.random.default_rng(77)

    # 1) Dark obsidian/slate armor with glowing violet/purple void fissures
    edge, cid = voronoi_edge_field(res, 30, seed=64, wrap=True)
    tone = rng.uniform(0.65, 1.25, size=30).astype(np.float32)[cid]
    micro = rng.uniform(0.88, 1.12, size=(res, res)).astype(np.float32)

    base_r = np.clip(0.085 * tone * micro, 0.03, 0.16)
    base_g = np.clip(0.072 * tone * micro, 0.025, 0.14)
    base_b = np.clip(0.115 * tone * micro, 0.04, 0.21)

    crack_halo = np.clip(1.0 - edge / 0.032, 0.0, 1.0) ** 2.6
    crack_core = np.clip(1.0 - edge / 0.011, 0.0, 1.0) ** 1.4

    r = np.clip(base_r + crack_halo * 0.52 + crack_core * 0.45, 0.0, 1.0)
    g = np.clip(base_g + crack_halo * 0.08 + crack_core * 0.25, 0.0, 1.0)
    b = np.clip(base_b + crack_halo * 0.92 + crack_core * 0.35, 0.0, 1.0)
    a = np.ones((res, res), dtype=np.float32)
    img_armor_col = save_rgba_png(np.stack([r, g, b, a], axis=-1), os.path.join(TEX_DIR, "void_armor_color.png"))

    em_r = np.clip(crack_halo * 0.58 + crack_core * 0.48, 0.0, 1.0)
    em_g = np.clip(crack_halo * 0.07 + crack_core * 0.26, 0.0, 1.0)
    em_b = np.clip(crack_halo * 0.98 + crack_core * 0.42, 0.0, 1.0)
    img_armor_em = save_rgba_png(np.stack([em_r, em_g, em_b, a], axis=-1), os.path.join(TEX_DIR, "void_armor_emit.png"))

    # 2) Rich vivid electric royal violet -> neon magenta crystal gradient (stays saturated under AgX!)
    gy = np.linspace(0.0, 1.0, res, dtype=np.float32)[:, None]
    gx = np.linspace(0.0, 1.0, res, dtype=np.float32)[None, :]
    facet = 0.90 + 0.10 * np.sin(gx * math.pi * 6.0)
    cr = np.clip((0.36 + 0.62 * (gy ** 1.15)) * facet, 0.0, 1.0)
    cg = np.clip((0.02 + 0.14 * (gy ** 2.4)) * facet, 0.0, 1.0)
    cb = np.clip((0.92 + 0.08 * gy) * facet, 0.0, 1.0)
    img_crystal = save_rgba_png(np.stack([cr, cg, cb, a], axis=-1), os.path.join(TEX_DIR, "void_crystal_color.png"))

    # 3) Void aura ribbon gradient (transparent edges -> electric violet/magenta glow)
    ay = np.linspace(0.0, 1.0, res, dtype=np.float32)[:, None]
    ax = np.linspace(0.0, 1.0, res, dtype=np.float32)[None, :]
    edge_fade = np.maximum(np.sin(ax * math.pi), 0.0) ** 1.45
    tip_fade = (1.0 - ay) ** 0.72 * np.clip(ay * 5.0, 0.0, 1.0)
    flicker = 0.74 + 0.26 * np.sin(ax * 16.0 + ay * 10.0)
    alpha_a = np.clip(edge_fade * tip_fade * flicker * 0.92, 0.0, 1.0)
    ar = np.clip(0.58 + 0.38 * (1.0 - ay) * edge_fade, 0.0, 1.0)
    ag = np.clip(0.08 + 0.26 * (edge_fade ** 2.5) * (1.0 - ay), 0.0, 1.0)
    ab = np.ones((res, res), dtype=np.float32) * 1.0
    img_aura = save_rgba_png(np.stack([ar, ag, ab, alpha_a], axis=-1), os.path.join(TEX_DIR, "void_aura_energy.png"))

    for im in (img_armor_col, img_armor_em, img_crystal, img_aura):
        im.pack()

    return {
        "armor_col": img_armor_col,
        "armor_em": img_armor_em,
        "crystal": img_crystal,
        "aura": img_aura,
    }


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------
def make_textured_material(name, col_img, em_img=None, emit_strength=0.0, roughness=0.5, metallic=0.15):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexImage")
    tc.image = col_img
    nt.links.new(tc.outputs["Color"], bsdf.inputs["Base Color"])

    if em_img is not None and emit_strength > 0:
        te = nt.nodes.new("ShaderNodeTexImage")
        te.image = em_img
        nt.links.new(te.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    elif emit_strength > 0:
        nt.links.new(tc.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def make_aura_material(name, aura_img, emit_strength=3.6):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.2
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    ta = nt.nodes.new("ShaderNodeTexImage")
    ta.image = aura_img
    nt.links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ta.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(ta.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def make_solid_material(name, color, roughness=0.45, metallic=0.1, emit_color=None, emit_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emit_color is not None and emit_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emit_color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


# ---------------------------------------------------------------------------
# Organic Armored Geometry Helpers
# ---------------------------------------------------------------------------
def add_box_uv(obj, scale=0.48):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            lp[uv_layer].uv = (u, v)
    bm.to_mesh(obj.data)
    bm.free()


def make_organic_loft(name, rings_spec, sides=14, mat=None, uv_scale=0.48, smooth=True):
    bm = bmesh.new()
    n = len(rings_spec)
    rings = []
    for i, (center, ru, rv) in enumerate(rings_spec):
        p = Vector(center)
        if i == 0:
            t = (Vector(rings_spec[1][0]) - p).normalized()
        elif i == n - 1:
            t = (p - Vector(rings_spec[i - 1][0])).normalized()
        else:
            t = (Vector(rings_spec[i + 1][0]) - Vector(rings_spec[i - 1][0])).normalized()
        ref = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((0, 1, 0))
        u = t.cross(ref).normalized()
        v = u.cross(t).normalized()
        if v.z < -0.2 and abs(t.z) < 0.8:
            u, v = -u, -v
        ring = []
        for s in range(sides):
            ang = (s / float(sides)) * math.pi * 2.0
            ring.append(bm.verts.new(p + u * (math.cos(ang) * ru) + v * (math.sin(ang) * rv)))
        rings.append(ring)

    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(sides):
            ns = (s + 1) % sides
            bm.faces.new((r0[s], r0[ns], r1[ns], r1[s]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    add_box_uv(obj, uv_scale)
    return obj


def make_sculpted_ellipsoid(name, loc, scale, rot_deg=(0, 0, 0), segs=12, rings=8,
                            mat=None, uv_scale=0.52, flatten_bottom=0.0, taper_front=0.0, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    sx, sy, sz = scale
    for v in bm.verts:
        tf = 1.0
        if taper_front != 0.0 and v.co.y < 0:
            tf = max(0.32, 1.0 - (-v.co.y) * taper_front)
        v.co.x *= sx * tf
        v.co.y *= sy
        v.co.z *= sz * (0.86 if (taper_front != 0.0 and v.co.y < 0) else 1.0)
        if flatten_bottom > 0.0 and v.co.z < -sz * (1.0 - flatten_bottom):
            v.co.z = -sz * (1.0 - flatten_bottom)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    bpy.context.collection.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    add_box_uv(obj, uv_scale)
    return obj


def make_armor_plate(name, size, loc, rot_deg=(0, 0, 0), mat=None, bevel_w=0.08, uv_scale=0.5):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=2, affect="EDGES", clamp_overlap=True)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    bpy.context.collection.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    add_box_uv(obj, uv_scale)
    return obj


def make_crystal_spike(name, rx, ry, length, sides, loc, direction, roll_deg=0.0,
                       mat=None, curve_vec=None, segs=3, smooth=False):
    bm = bmesh.new()
    rings = []
    for s in range(segs):
        t = s / float(segs)
        sc = (1.0 - t * 0.62) ** 0.9
        off = Vector((0, 0, t * length))
        if curve_vec is not None:
            off += curve_vec * (t * t)
        ring = []
        for i in range(sides):
            ang = (i / float(sides)) * math.pi * 2.0 + math.radians(roll_deg)
            ring.append(bm.verts.new((math.cos(ang) * rx * sc + off.x, math.sin(ang) * ry * sc + off.y, off.z)))
        rings.append(ring)
    tip_pos = Vector((0, 0, length)) + (curve_vec if curve_vec is not None else Vector((0, 0, 0)))
    tip = bm.verts.new(tip_pos)
    bm.faces.new(list(reversed(rings[0])))
    for s in range(segs - 1):
        r0, r1 = rings[s], rings[s + 1]
        for i in range(sides):
            ni = (i + 1) % sides
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    last = rings[-1]
    for i in range(sides):
        ni = (i + 1) % sides
        bm.faces.new((last[i], last[ni], tip))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Vector((0, 0, 1)).rotation_difference(direction.normalized()).to_euler()
    bpy.context.collection.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    add_box_uv(obj, 0.7)
    return obj


def make_curved_tube(name, points, radii, sides=10, mat=None, smooth=True):
    bm = bmesh.new()
    rings = []
    n = len(points)
    for i, (pt, rad) in enumerate(zip(points, radii)):
        p = Vector(pt)
        if i == 0:
            t = (Vector(points[1]) - p).normalized()
        elif i == n - 1:
            t = (p - Vector(points[i - 1])).normalized()
        else:
            t = (Vector(points[i + 1]) - Vector(points[i - 1])).normalized()
        ref = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
        u = t.cross(ref).normalized()
        v = t.cross(u).normalized()
        ring = []
        for s in range(sides):
            ang = (s / float(sides)) * math.pi * 2.0
            ring.append(bm.verts.new(p + (u * math.cos(ang) + v * math.sin(ang)) * rad))
        rings.append(ring)
    bm.faces.new(list(reversed(rings[0])))
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(sides):
            ns = (s + 1) % sides
            bm.faces.new((r0[s], r0[ns], r1[ns], r1[s]))
    tip = bm.verts.new(Vector(points[-1]) + (Vector(points[-1]) - Vector(points[-2])).normalized() * 0.14)
    last = rings[-1]
    for s in range(sides):
        ns = (s + 1) % sides
        bm.faces.new((last[s], last[ns], tip))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    add_box_uv(obj, 0.52)
    return obj


def make_sharp_eye(name, loc, sgn, mat_eye, mat_core):
    bm = bmesh.new()
    inner = bm.verts.new((-sgn * 0.24, -0.04, -0.085))
    mid_top = bm.verts.new((sgn * 0.05, -0.08, 0.095))
    mid_bot = bm.verts.new((sgn * 0.03, -0.07, -0.075))
    outer = bm.verts.new((sgn * 0.30, 0.08, 0.15))
    back = bm.verts.new((sgn * 0.02, 0.12, 0.02))
    for fv in (
        (inner, mid_bot, mid_top),
        (mid_top, mid_bot, outer),
        (inner, mid_top, back),
        (mid_top, outer, back),
        (outer, mid_bot, back),
        (mid_bot, inner, back),
    ):
        f = bm.faces.new(fv)
        f.material_index = 0

    c_in = bm.verts.new((-sgn * 0.12, -0.088, -0.032))
    c_top = bm.verts.new((sgn * 0.05, -0.096, 0.038))
    c_bot = bm.verts.new((sgn * 0.03, -0.092, -0.035))
    c_out = bm.verts.new((sgn * 0.18, -0.022, 0.068))
    for fv in ((c_in, c_bot, c_top), (c_top, c_bot, c_out)):
        f = bm.faces.new(fv)
        f.material_index = 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler((math.radians(-6), math.radians(sgn * 18), math.radians(sgn * -10)), "XYZ")
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_eye)
    obj.data.materials.append(mat_core)
    return obj


# ---------------------------------------------------------------------------
# Void Aura VFX
# ---------------------------------------------------------------------------
def make_ground_aura_ring(name, inner_r, outer_r, z, mat, segs=44):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    rin, rout = [], []
    for i in range(segs):
        ang = (i / float(segs)) * math.pi * 2.0
        rin.append(bm.verts.new((math.cos(ang) * inner_r, math.sin(ang) * inner_r, z)))
        rout.append(bm.verts.new((math.cos(ang) * outer_r, math.sin(ang) * outer_r, z)))
    for i in range(segs):
        ni = (i + 1) % segs
        f = bm.faces.new((rin[i], rout[i], rout[ni], rin[ni]))
        for lp, uv in zip(f.loops, [(0.5, 0.25), (0.5, 0.90), (0.5, 0.90), (0.5, 0.25)]):
            lp[uv_layer].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def make_energy_ribbon(name, r0, r1, z0, z1, a0, sweep, width, mat, segs=18):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    rows = []
    for i in range(segs + 1):
        t = i / float(segs)
        ang = a0 + t * sweep
        r = r0 + (r1 - r0) * t + math.sin(t * math.pi * 2.0) * 0.25
        z = z0 + (z1 - z0) * t
        w = width * math.sin(t * math.pi)
        c = Vector((math.cos(ang) * r, math.sin(ang) * r, z))
        rad = Vector((math.cos(ang), math.sin(ang), 0.14)).normalized()
        rows.append((
            bm.verts.new(c - rad * (w * 0.5) - Vector((0, 0, w * 0.30))),
            bm.verts.new(c + rad * (w * 0.5) + Vector((0, 0, w * 0.30))),
            t,
        ))
    for i in range(segs):
        a0v, a1v, t0 = rows[i]
        b0v, b1v, t1 = rows[i + 1]
        f = bm.faces.new((a0v, a1v, b1v, b0v))
        for lp, uv in zip(f.loops, [(0.0, t0), (1.0, t0), (1.0, t1), (0.0, t1)]):
            lp[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def build_aura_vfx(tex):
    mat_aura = make_aura_material("Mat_VoidAura", tex["aura"], emit_strength=3.6)
    mat_spark = make_solid_material(
        "Mat_VoidSpark", (0.72, 0.16, 1.0), roughness=0.2,
        emit_color=(0.76, 0.18, 1.0), emit_strength=4.0
    )
    parts = [
        make_ground_aura_ring("AuraVFX_RingInner", 2.9, 3.65, 0.04, mat_aura),
        make_ground_aura_ring("AuraVFX_RingOuter", 4.15, 4.65, 0.06, mat_aura),
        make_energy_ribbon("AuraVFX_Ribbon_L", 3.8, 3.2, 0.30, 3.8, math.radians(105), math.radians(135), 0.78, mat_aura),
        make_energy_ribbon("AuraVFX_Ribbon_R", 3.8, 3.2, 0.35, 3.9, math.radians(-25), math.radians(-125), 0.76, mat_aura),
        make_energy_ribbon("AuraVFX_Ribbon_Back", 3.5, 4.5, 1.15, 4.3, math.radians(15), math.radians(150), 0.68, mat_aura),
        make_energy_ribbon("AuraVFX_Ribbon_Low", 3.6, 4.1, 0.20, 1.15, math.radians(195), math.radians(145), 0.56, mat_aura),
    ]
    rng = random.Random(515)
    for i in range(26):
        ang = rng.uniform(0, math.pi * 2.0)
        dist = rng.uniform(2.6, 5.4)
        ez = rng.uniform(0.45, 5.2)
        ex, ey = math.cos(ang) * dist, math.sin(ang) * dist * 0.85
        if ey < -1.8 and abs(ex) < 1.3 and 1.2 < ez < 3.4:
            ey -= 1.2
        sz = rng.uniform(0.036, 0.082)
        parts.append(make_sculpted_ellipsoid(
            f"AuraVFX_Spark_{i}", (ex, ey, ez), (sz, sz * 0.8, sz * 1.65),
            segs=6, rings=5, mat=mat_spark
        ))
    return parts


# ---------------------------------------------------------------------------
# Main Build
# ---------------------------------------------------------------------------
def build_void_crystal_rhino():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tex = generate_textures()

    mat_armor = make_textured_material(
        "Mat_VoidArmor", tex["armor_col"], tex["armor_em"],
        emit_strength=2.4, roughness=0.46, metallic=0.22
    )
    mat_crystal = make_textured_material(
        "Mat_VoidCrystal", tex["crystal"], em_img=tex["crystal"],
        emit_strength=1.85, roughness=0.18, metallic=0.12
    )
    mat_belly = make_solid_material("Mat_SlateBelly", (0.42, 0.39, 0.46), roughness=0.58, metallic=0.08)
    mat_obsidian = make_solid_material("Mat_DarkObsidian", (0.075, 0.062, 0.098), roughness=0.44, metallic=0.26)
    mat_eye = make_solid_material(
        "Mat_VoidEye", (0.78, 0.04, 1.0), roughness=0.12,
        emit_color=(0.82, 0.04, 1.0), emit_strength=3.2
    )
    mat_eye_core = make_solid_material(
        "Mat_VoidEyeCore", (1.0, 0.68, 1.0), roughness=0.08,
        emit_color=(1.0, 0.72, 1.0), emit_strength=6.2
    )

    parts = []

    # ---- MASSIVE HUNCHED ARMORED RHINO TORSO (facing -Y -> -Z in Roblox) ----
    torso_rings = [
        (Vector((0.0, -2.05, 2.38)), 0.96, 0.92),  # thick armored neck collar
        (Vector((0.0, -1.25, 2.66)), 1.48, 1.32),  # towering muscular shoulder hump!
        (Vector((0.0, -0.15, 2.52)), 1.38, 1.24),  # wide armored barrel chest
        (Vector((0.0,  0.98, 2.28)), 1.18, 1.06),  # tapered muscular mid-back
        (Vector((0.0,  1.95, 2.06)), 1.06, 0.94),  # powerful hindquarters
        (Vector((0.0,  2.72, 1.88)), 0.74, 0.68),  # rear tapering to tail
    ]
    parts.append(make_organic_loft("Torso_Rhino", torso_rings, sides=14, mat=mat_armor, uv_scale=0.44))

    # Layered beveled obsidian shoulder & back armor plates
    for sgn in (-1, 1):
        parts.append(make_sculpted_ellipsoid(
            f"ShoulderHump_{sgn}", (sgn * 1.18, -0.95, 2.48), (0.72, 0.96, 0.88),
            rot_deg=(-14, sgn * -12, sgn * -6), segs=12, rings=8, mat=mat_armor
        ))
        parts.append(make_armor_plate(
            f"ShoulderPlate_{sgn}", (0.78, 1.18, 0.92),
            (sgn * 1.36, -0.88, 2.30), rot_deg=(-10, sgn * -14, sgn * -10), mat=mat_armor, bevel_w=0.10
        ))
        parts.append(make_sculpted_ellipsoid(
            f"HipBulk_{sgn}", (sgn * 0.96, 1.72, 2.02), (0.58, 0.82, 0.76),
            rot_deg=(16, sgn * 8, 0), segs=12, rings=8, mat=mat_armor
        ))

    # Light slate-grey ribbed belly armor plates curving under chest & throat
    for idx, (y, z, rx, rz, pitch) in enumerate([
        (-2.12, 1.88, 0.72, 0.24, 34),
        (-1.68, 1.62, 0.96, 0.26, 26),
        (-1.05, 1.48, 1.08, 0.26, 14),
        (-0.35, 1.42, 1.02, 0.24, 4),
        ( 0.38, 1.42, 0.90, 0.22, -6),
        ( 1.05, 1.48, 0.78, 0.20, -14),
    ]):
        parts.append(make_sculpted_ellipsoid(
            f"BellyPlate_{idx}", (0.0, y, z), (rx, 0.42, rz),
            rot_deg=(pitch, 0, 0), segs=10, rings=6, mat=mat_belly
        ))

    # ---- LOW AGGRESSIVE ARMORED RHINO HEAD ----
    parts.append(make_sculpted_ellipsoid(
        "Head_Skull", (0.0, -2.55, 2.28), (0.98, 1.02, 0.72),
        rot_deg=(10, 0, 0), segs=14, rings=10, mat=mat_armor, taper_front=0.28
    ))
    # Armored snout & nose bridge sloping fiercely forward
    parts.append(make_sculpted_ellipsoid(
        "Head_Snout", (0.0, -3.32, 2.02), (0.62, 0.74, 0.42),
        rot_deg=(14, 0, 0), segs=12, rings=8, mat=mat_armor, taper_front=0.24
    ))
    # Sculpted slate-grey lower jaw
    parts.append(make_sculpted_ellipsoid(
        "Head_LowerJaw", (0.0, -2.96, 1.68), (0.58, 0.76, 0.26),
        rot_deg=(12, 0, 0), segs=10, rings=7, mat=mat_belly, taper_front=0.20
    ))
    # Cheek armor flanges (low enough so sharp eyes blaze clearly!)
    for sgn in (-1, 1):
        parts.append(make_armor_plate(
            f"CheekPlate_{sgn}", (0.30, 0.78, 0.34),
            (sgn * 0.86, -2.38, 2.04), rot_deg=(12, sgn * 16, sgn * -12), mat=mat_armor, bevel_w=0.06
        ))
        # Dark heavy brow armor ridge sharply angled ABOVE eye
        parts.append(make_armor_plate(
            f"BrowArmor_{sgn}", (0.46, 0.50, 0.16),
            (sgn * 0.68, -2.86, 2.60), rot_deg=(16, sgn * 24, sgn * -18), mat=mat_obsidian, bevel_w=0.04
        ))
        # RAZOR-SHARP glowing violet predatory eyes (pushed clearly outward & forward!)
        parts.append(make_sharp_eye(
            f"SharpEye_{sgn}", (sgn * 0.74, -2.94, 2.40), sgn, mat_eye, mat_eye_core
        ))

    # ---- ICONIC HUGE SWEEPING GLOWING CRYSTAL NOSE HORN + SECONDARY HORN ----
    parts.append(make_crystal_spike(
        "MainCrystalHorn", 0.36, 0.46, 2.05, 6,
        (0.0, -3.62, 2.16), Vector((0.0, -0.45, 0.89)),
        roll_deg=30, mat=mat_crystal, curve_vec=Vector((0.0, 0.62, 0.22)), segs=4, smooth=False
    ))
    parts.append(make_crystal_spike(
        "SecondaryHorn", 0.18, 0.22, 0.88, 5,
        (0.0, -2.98, 2.66), Vector((0.0, -0.25, 0.96)),
        roll_deg=18, mat=mat_crystal, curve_vec=Vector((0.0, 0.22, 0.08)), segs=3, smooth=False
    ))

    # ---- LONG DORSAL ROW OF JAGGED GLOWING VIOLET CRYSTAL SPIKES ----
    spine_specs = [
        ((0.0, -2.28, 2.86), Vector((0, 0.18, 1.0)), 0.72, 0.20),
        ((0.0, -1.68, 3.22), Vector((0, 0.22, 1.0)), 1.18, 0.28),
        ((0.0, -1.02, 3.48), Vector((0, 0.28, 1.0)), 1.48, 0.32),  # tallest shoulder crystal!
        ((0.0, -0.30, 3.38), Vector((0, 0.34, 1.0)), 1.32, 0.29),
        ((0.0,  0.40, 3.16), Vector((0, 0.40, 0.96)), 1.14, 0.26),
        ((0.0,  1.06, 2.90), Vector((0, 0.46, 0.92)), 0.96, 0.23),
        ((0.0,  1.68, 2.62), Vector((0, 0.52, 0.88)), 0.82, 0.20),
        ((0.0,  2.26, 2.34), Vector((0, 0.58, 0.82)), 0.70, 0.18),
    ]
    for si, (loc, dvec, slen, srad) in enumerate(spine_specs):
        parts.append(make_crystal_spike(
            f"DorsalCrystal_{si}", srad * 0.78, srad * 1.18, slen, 5, loc, dvec,
            roll_deg=18, mat=mat_crystal, curve_vec=Vector((0, 0.16, 0.0)), segs=3, smooth=False
        ))

    # Flanking mini crystal clusters near shoulders
    for sgn in (-1, 1):
        for ci, (cy, cz, ln) in enumerate([(-1.25, 3.10, 0.76), (-0.52, 3.04, 0.64)]):
            parts.append(make_crystal_spike(
                f"SideCrystal_{sgn}_{ci}", 0.16, 0.20, ln, 5,
                (sgn * 0.58, cy, cz), Vector((sgn * 0.38, 0.30, 0.92)),
                mat=mat_crystal, segs=2, smooth=False
            ))

    # ---- 4 MASSIVE ARMORED LEGS + 3 GLOWING VIOLET CRYSTAL CLAWS EACH ----
    leg_specs = [
        ("FL", -1, True,  -1.42, -1.08, -1.78, -1.62),
        ("FR",  1, True,   1.42, -1.08,  1.78, -1.62),
        ("RL", -1, False, -1.18,  1.68, -1.42,  1.88),
        ("RR",  1, False,  1.18,  1.68,  1.42,  1.88),
    ]
    for lname, sgn, is_front, hx, hy, px, py in leg_specs:
        if is_front:
            rings = [
                (Vector((hx, hy, 2.20)), 0.66, 0.68),
                (Vector((hx + sgn * 0.18, hy - 0.26, 1.48)), 0.54, 0.56),
                (Vector((px, py + 0.08, 0.88)), 0.48, 0.50),
                (Vector((px, py - 0.02, 0.38)), 0.56, 0.58),
            ]
        else:
            rings = [
                (Vector((hx, hy, 2.02)), 0.60, 0.66),
                (Vector((hx + sgn * 0.14, hy + 0.34, 1.38)), 0.48, 0.52),
                (Vector((px, py + 0.16, 0.84)), 0.44, 0.48),
                (Vector((px, py - 0.02, 0.38)), 0.52, 0.56),
            ]
        parts.append(make_organic_loft(f"Leg_{lname}", rings, sides=10, mat=mat_armor, uv_scale=0.50))

        # Smooth organic armored knee/forearm greave cuff
        parts.append(make_sculpted_ellipsoid(
            f"LegCuff_{lname}",
            (px, py + (0.02 if is_front else 0.06), 0.72),
            (0.54, 0.58, 0.30), rot_deg=(6 if is_front else -4, sgn * -6, 0),
            segs=10, rings=6, mat=mat_armor
        ))

        # Sturdy dark obsidian rhino foot grounded flush on Z=0
        parts.append(make_sculpted_ellipsoid(
            f"Foot_{lname}", (px, py - 0.18, 0.28), (0.64, 0.74, 0.32),
            segs=12, rings=8, mat=mat_obsidian, flatten_bottom=0.22
        ))

        # 3 glowing electric-purple crystal claws/toes per foot!
        for ti, tx in enumerate((-0.34, 0.0, 0.34)):
            parts.append(make_crystal_spike(
                f"CrystalToe_{lname}_{ti}", 0.15, 0.16, 0.56, 5,
                (px + tx, py - 0.66, 0.26), Vector((0.0, -0.84, -0.52)),
                roll_deg=36, mat=mat_crystal, curve_vec=Vector((0.0, 0.06, -0.14)), segs=2, smooth=False
            ))

    # ---- HEAVY CURVED ARMORED TAIL + VIOLET CRYSTAL SPIKES + SCYTHE TIP ----
    tail_pts = [
        Vector((0.0, 2.52, 1.92)),
        Vector((0.18, 3.38, 1.56)),
        Vector((0.62, 4.18, 1.18)),
        Vector((1.22, 4.62, 0.82)),
        Vector((1.58, 4.46, 0.62)),
        Vector((1.38, 3.92, 0.68)),
    ]
    tail_r = [0.56, 0.44, 0.34, 0.25, 0.18, 0.11]
    parts.append(make_curved_tube("Tail_Body", [tuple(p) for p in tail_pts], tail_r, sides=10, mat=mat_armor))

    for ti in range(len(tail_pts) - 1):
        p = (tail_pts[ti] + tail_pts[ti + 1]) * 0.5
        tang = (tail_pts[ti + 1] - tail_pts[ti]).normalized()
        out_dir = (Vector((0, 0, 1)) + tang * 0.35).normalized()
        parts.append(make_crystal_spike(
            f"TailCrystal_{ti}", 0.13 * (1.0 - ti * 0.08), 0.18 * (1.0 - ti * 0.08),
            0.60 * (1.0 - ti * 0.08), 5, tuple(p + Vector((0, 0, tail_r[ti] * 0.66))),
            out_dir, mat=mat_crystal, segs=2, smooth=False
        ))

    # Curved glowing violet crystal scythe tail tip!
    tip_dir = (tail_pts[-1] - tail_pts[-2]).normalized()
    parts.append(make_crystal_spike(
        "TailScytheTip", 0.18, 0.12, 1.05, 5, tuple(tail_pts[-1]), tip_dir,
        mat=mat_crystal, curve_vec=Vector((-0.38, -0.32, 0.12)), segs=4, smooth=False
    ))

    # ---- Join CLEAN creature mesh & ground dead-flush on Z = 0.000 ----
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    hero = bpy.context.active_object
    hero.name = "VoidCrystalRhino"

    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    min_z = min(v.co.z for v in hero.data.vertices)
    if abs(min_z) > 1e-4:
        for v in hero.data.vertices:
            v.co.z -= min_z
        hero.data.update()

    tri_count = sum(max(0, len(p.vertices) - 2) for p in hero.data.polygons)
    print(f"[RHINO] Polys={len(hero.data.polygons)} Tris={tri_count} Mats={len(hero.data.materials)} minZ={min(v.co.z for v in hero.data.vertices):.4f}")

    # Export CLEAN creature
    bpy.ops.object.select_all(action="DESELECT")
    hero.select_set(True)
    bpy.context.view_layer.objects.active = hero
    bpy.ops.export_scene.fbx(
        filepath=FBX_CLEAN, use_selection=True, axis_forward="-Z", axis_up="Y",
        path_mode="COPY", embed_textures=True, mesh_smooth_type="FACE", add_leaf_bones=False
    )
    bpy.ops.export_scene.gltf(
        filepath=GLB_CLEAN, export_format="GLB", use_selection=True,
        export_yup=True, export_materials="EXPORT"
    )
    print(f"[EXPORT] Clean FBX ({os.path.getsize(FBX_CLEAN)} B) + GLB ({os.path.getsize(GLB_CLEAN)} B)")

    # Build Aura VFX & export WithAura
    aura_parts = build_aura_vfx(tex)
    bpy.ops.object.select_all(action="DESELECT")
    hero.select_set(True)
    for ap in aura_parts:
        ap.select_set(True)
    bpy.context.view_layer.objects.active = hero
    bpy.ops.export_scene.fbx(
        filepath=FBX_AURA, use_selection=True, axis_forward="-Z", axis_up="Y",
        path_mode="COPY", embed_textures=True, mesh_smooth_type="FACE", add_leaf_bones=False
    )
    bpy.ops.export_scene.gltf(
        filepath=GLB_AURA, export_format="GLB", use_selection=True,
        export_yup=True, export_materials="EXPORT"
    )
    print(f"[EXPORT] WithAura FBX ({os.path.getsize(FBX_AURA)} B) + GLB ({os.path.getsize(GLB_AURA)} B)")

    # Stage & render dramatic previews
    setup_stage()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    render_preview(RENDER_HERO, loc=(-8.8, -11.4, 3.2), target=(0.0, 0.2, 2.05), lens=36)
    render_preview(RENDER_SIDE, loc=(9.6, 8.6, 4.2), target=(0.0, 0.8, 1.95), lens=34)


def setup_stage():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("NightVoid")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.015, 0.012, 0.042, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    mat_floor = make_solid_material("Mat_StageFloor", (0.075, 0.072, 0.115), roughness=0.68, metallic=0.18)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= 26.0
        v.co.y *= 26.0
        v.co.z = v.co.z * 0.5 - 0.25
    mesh = bpy.data.meshes.new("Stage_Floor")
    bm.to_mesh(mesh)
    bm.free()
    floor = bpy.data.objects.new("Stage_Floor", mesh)
    bpy.context.collection.objects.link(floor)
    floor.data.materials.append(mat_floor)

    def add_area(name, loc, target, energy, size, color):
        lt = bpy.data.lights.new(name, "AREA")
        lt.energy = energy
        lt.size = size
        lt.color = color
        ob = bpy.data.objects.new(name, lt)
        ob.location = Vector(loc)
        ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.collection.objects.link(ob)

    add_area("KeyCool", (-6.8, -8.5, 6.2), (0, 0, 2.0), 820, 6.5, (0.78, 0.72, 1.0))
    add_area("RimViolet", (7.2, 6.5, 6.8), (0, 0, 2.0), 760, 7.0, (0.75, 0.42, 1.0))

    glow = bpy.data.lights.new("VoidUnderglow", "POINT")
    glow.energy = 380
    glow.color = (0.72, 0.18, 1.0)
    go = bpy.data.objects.new("VoidUnderglow", glow)
    go.location = (0.0, -1.2, 0.75)
    bpy.context.collection.objects.link(go)


def render_preview(out_path, loc, target, lens=36.0):
    scene = bpy.context.scene
    cam = scene.camera
    if cam is None:
        cd = bpy.data.cameras.new("PreviewCam")
        cam = bpy.data.objects.new("PreviewCam", cd)
        bpy.context.collection.objects.link(cam)
        scene.camera = cam
    cam.data.lens = lens
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER] Saved -> {out_path}")


if __name__ == "__main__":
    build_void_crystal_rhino()
