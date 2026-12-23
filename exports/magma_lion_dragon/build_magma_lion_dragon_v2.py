import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Euler
import numpy as np

# ---------------------------------------------------------------------------
# Output paths
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

BLEND_OUT = os.path.join(SCRIPT_DIR, "MagmaLionDragon_v2.blend")
FBX_CLEAN = os.path.join(SCRIPT_DIR, "MagmaLionDragon_v2.fbx")
GLB_CLEAN = os.path.join(SCRIPT_DIR, "MagmaLionDragon_v2.glb")
FBX_AURA = os.path.join(SCRIPT_DIR, "MagmaLionDragon_v2_WithAura.fbx")
GLB_AURA = os.path.join(SCRIPT_DIR, "MagmaLionDragon_v2_WithAura.glb")
RENDER_HERO = os.path.join(SCRIPT_DIR, "preview_v2_hero.png")
RENDER_SIDE = os.path.join(SCRIPT_DIR, "preview_v2_back_side.png")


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
    print("[TEX] Generating v2 volcanic basalt / molten lava / warm gold textures...")
    res = 512
    rng = np.random.default_rng(19)

    # 1) Basalt obsidian skin with organic glowing magma fissures
    edge, cid = voronoi_edge_field(res, 34, seed=42, wrap=True)
    cell_tone = rng.uniform(0.55, 1.35, size=34).astype(np.float32)[cid]
    micro = rng.uniform(0.84, 1.16, size=(res, res)).astype(np.float32)
    base_r = np.clip(0.058 * cell_tone * micro, 0.02, 0.13)
    base_g = np.clip(0.026 * cell_tone * micro, 0.01, 0.06)
    base_b = np.clip(0.025 * cell_tone * micro, 0.01, 0.06)

    crack_halo = np.clip(1.0 - edge / 0.028, 0.0, 1.0) ** 2.7
    crack_core = np.clip(1.0 - edge / 0.009, 0.0, 1.0) ** 1.4
    r = np.clip(base_r + crack_halo * 0.90 + crack_core * 0.35, 0.0, 1.0)
    g = np.clip(base_g + crack_halo * 0.09 + crack_core * 0.42, 0.0, 1.0)
    b = np.clip(base_b + crack_halo * 0.005 + crack_core * 0.04, 0.0, 1.0)
    a = np.ones((res, res), dtype=np.float32)
    img_magma_col = save_rgba_png(np.stack([r, g, b, a], axis=-1), os.path.join(TEX_DIR, "v2_magma_color.png"))

    em_r = np.clip(crack_halo * 0.95 + crack_core * 0.48, 0.0, 1.0)
    em_g = np.clip(crack_halo * 0.08 + crack_core * 0.44, 0.0, 1.0)
    em_b = np.clip(crack_core * 0.03, 0.0, 1.0)
    img_magma_em = save_rgba_png(np.stack([em_r, em_g, em_b, a], axis=-1), os.path.join(TEX_DIR, "v2_magma_emit.png"))

    # 2) Molten crimson-orange lava wing membrane
    edge_w, _ = voronoi_edge_field(res, 56, seed=108, wrap=True)
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    glow_band = np.clip(1.0 - np.abs(yy - 0.56) * 1.40, 0.08, 1.0)
    veins = np.clip(1.0 - edge_w / 0.026, 0.0, 1.0) ** 2.1
    hot_core = np.clip(1.0 - edge_w / 0.010, 0.0, 1.0) ** 1.5
    hot = np.clip(glow_band * 0.40 + veins * 0.65 + hot_core * 0.48, 0.0, 1.0)
    noise_w = rng.uniform(0.90, 1.10, size=(res, res)).astype(np.float32)
    wr = np.clip((0.09 + 0.91 * (hot ** 1.12)) * noise_w, 0.0, 1.0)
    wg = np.clip((0.008 + 0.44 * (hot ** 3.0)) * noise_w, 0.0, 1.0)
    wb = np.clip((0.004 + 0.04 * (hot ** 5.0)) * noise_w, 0.0, 1.0)
    scorch = np.clip((edge_w - 0.024) / 0.052, 0.0, 1.0) * (1.0 - glow_band * 0.45)
    wr *= (1.0 - scorch * 0.78)
    wg *= (1.0 - scorch * 0.90)
    wb *= (1.0 - scorch * 0.90)
    img_wing_col = save_rgba_png(np.stack([wr, wg, wb, a], axis=-1), os.path.join(TEX_DIR, "v2_lava_wing.png"))

    # 3) Rich warm amber-gold gradient for mane, claws, chest plates
    gy = np.linspace(0.0, 1.0, res, dtype=np.float32)[:, None]
    gx = np.linspace(0.0, 1.0, res, dtype=np.float32)[None, :]
    grain = 0.94 + 0.06 * np.sin(gx * math.pi * 10.0)
    gr = np.clip((0.76 + 0.24 * gy) * grain, 0.0, 1.0)
    gg = np.clip((0.36 + 0.40 * gy) * grain, 0.0, 1.0)
    gb = np.clip((0.04 + 0.14 * gy) * grain, 0.0, 1.0)
    img_gold_col = save_rgba_png(np.stack([gr, gg, gb, a], axis=-1), os.path.join(TEX_DIR, "v2_gold_color.png"))

    # 4) Fiery aura ribbon gradient (transparent edges -> blazing orange-crimson center)
    ay = np.linspace(0.0, 1.0, res, dtype=np.float32)[:, None]
    ax = np.linspace(0.0, 1.0, res, dtype=np.float32)[None, :]
    edge_fade = np.maximum(np.sin(ax * math.pi), 0.0) ** 1.4
    tip_fade = (1.0 - ay) ** 0.75 * np.clip(ay * 5.0, 0.0, 1.0)
    flicker = 0.72 + 0.28 * np.sin(ax * 18.0 + ay * 12.0)
    alpha_a = np.clip(edge_fade * tip_fade * flicker * 0.95, 0.0, 1.0)
    ar = np.ones((res, res), dtype=np.float32) * 1.0
    ag = np.clip(0.18 + 0.58 * (1.0 - ay) * edge_fade, 0.0, 1.0)
    ab = np.clip(0.02 + 0.12 * (edge_fade ** 3) * (1.0 - ay), 0.0, 1.0)
    img_aura = save_rgba_png(np.stack([ar, ag, ab, alpha_a], axis=-1), os.path.join(TEX_DIR, "v2_aura_flame.png"))

    for im in (img_magma_col, img_magma_em, img_wing_col, img_gold_col, img_aura):
        im.pack()

    return {
        "magma_col": img_magma_col,
        "magma_em": img_magma_em,
        "wing_col": img_wing_col,
        "gold_col": img_gold_col,
        "aura": img_aura,
    }


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------
def make_textured_material(name: str, color_img, emit_img=None, emit_strength=0.0,
                           roughness=0.52, metallic=0.10):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_c = nt.nodes.new("ShaderNodeTexImage")
    tex_c.image = color_img
    nt.links.new(tex_c.outputs["Color"], bsdf.inputs["Base Color"])

    if emit_img is not None and emit_strength > 0:
        tex_e = nt.nodes.new("ShaderNodeTexImage")
        tex_e.image = emit_img
        nt.links.new(tex_e.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    elif emit_strength > 0:
        nt.links.new(tex_c.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def make_aura_material(name: str, aura_img, emit_strength=5.2):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.2
    bsdf.inputs["Metallic"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_a = nt.nodes.new("ShaderNodeTexImage")
    tex_a.image = aura_img
    nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(tex_a.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def make_solid_material(name: str, color, roughness=0.42, metallic=0.1,
                        emit_color=None, emit_strength=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Alpha"].default_value = alpha
    if emit_color is not None and emit_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emit_color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


# ---------------------------------------------------------------------------
# Organic Sculpted Geometry Helpers (NO boxy cubes!)
# ---------------------------------------------------------------------------
def add_box_uv(obj: bpy.types.Object, scale: float = 0.52):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(obj.data)
    bm.free()


def make_organic_loft(name: str, rings_spec: list, sides: int = 12,
                      mat=None, uv_scale: float = 0.48, smooth: bool = True):
    """
    Create a smooth organic muscular tube/body from ring specs:
    Each spec is (center_xyz, rx, rz, pitch_deg, yaw_deg) OR (center_xyz, rx, ry, rz)
    Here we build along an arbitrary 3D spine using tangent frames!
    rings_spec: list of (Vector_center, radius_u, radius_v)
    """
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

        # Keep world-up stable for torso/head/limbs
        ref = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((0, 1, 0))
        u = t.cross(ref).normalized()
        v = u.cross(t).normalized()
        # Ensure v points generally upward when possible
        if v.z < -0.2 and abs(t.z) < 0.8:
            u = -u
            v = -v

        ring = []
        for s in range(sides):
            ang = (s / float(sides)) * math.pi * 2.0
            # Subtle organic flattening on bottom/top if desired naturally via ellipse
            co = p + u * (math.cos(ang) * ru) + v * (math.sin(ang) * rv)
            ring.append(bm.verts.new(co))
        rings.append(ring)

    # Start & end caps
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


def make_sculpted_ellipsoid(name: str, loc: tuple, scale: tuple, rot_deg=(0, 0, 0),
                            segs=14, rings=10, mat=None, uv_scale=0.52,
                            flatten_bottom=0.0, taper_front=0.0, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    sx, sy, sz = scale
    for v in bm.verts:
        # Optional taper toward -Y (front snout)
        tf = 1.0
        if taper_front != 0.0 and v.co.y < 0:
            tf = max(0.35, 1.0 - (-v.co.y) * taper_front)
        v.co.x *= sx * tf
        v.co.y *= sy
        v.co.z *= sz * (0.85 if (taper_front != 0.0 and v.co.y < 0) else 1.0)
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


def make_curved_spike(name: str, rx: float, ry: float, length: float, sides: int,
                      loc: tuple, direction: Vector, roll_deg=0.0, mat=None,
                      curve_vec: Vector = None, segs: int = 3, smooth: bool = False):
    bm = bmesh.new()
    rings = []
    for s in range(segs):
        t = s / float(segs)
        sc = (1.0 - t * 0.72) ** 0.92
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
    add_box_uv(obj, 0.72)
    return obj


def make_curved_tube(name: str, points: list, radii: list, sides: int = 8,
                     mat_base=None, mat_tip=None, split_ratio=0.55, smooth=True):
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
        mi = 1 if (mat_tip is not None and (i / max(1, n - 2)) >= split_ratio) else 0
        for s in range(sides):
            ns = (s + 1) % sides
            f = bm.faces.new((r0[s], r0[ns], r1[ns], r1[s]))
            f.material_index = mi

    tip = bm.verts.new(Vector(points[-1]) + (Vector(points[-1]) - Vector(points[-2])).normalized() * 0.14)
    last = rings[-1]
    for s in range(sides):
        ns = (s + 1) % sides
        f = bm.faces.new((last[s], last[ns], tip))
        f.material_index = 1 if mat_tip is not None else 0

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_base)
    if mat_tip is not None:
        obj.data.materials.append(mat_tip)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    add_box_uv(obj, 0.58)
    return obj


def make_sharp_eye(name: str, loc: tuple, sgn: int, mat_eye, mat_core):
    """Build a razor-sharp aggressive slanted predatory eye (no blocky box!)."""
    bm = bmesh.new()
    # Sharp diamond-slit blade pointing inward-down & sweeping sharply upward-outward
    inner = bm.verts.new((-sgn * 0.22, -0.02, -0.075))
    mid_top = bm.verts.new((sgn * 0.04, -0.06, 0.088))
    mid_bot = bm.verts.new((sgn * 0.02, -0.055, -0.068))
    outer = bm.verts.new((sgn * 0.28, 0.08, 0.135))
    back = bm.verts.new((sgn * 0.02, 0.10, 0.015))

    faces_eye = [
        (inner, mid_bot, mid_top),
        (mid_top, mid_bot, outer),
        (inner, mid_top, back),
        (mid_top, outer, back),
        (outer, mid_bot, back),
        (mid_bot, inner, back),
    ]
    for fverts in faces_eye:
        f = bm.faces.new(fverts)
        f.material_index = 0

    # Inner blazing bright slit core
    c_in = bm.verts.new((-sgn * 0.11, -0.072, -0.028))
    c_top = bm.verts.new((sgn * 0.04, -0.078, 0.032))
    c_bot = bm.verts.new((sgn * 0.03, -0.076, -0.032))
    c_out = bm.verts.new((sgn * 0.16, -0.022, 0.058))
    for fv in ((c_in, c_bot, c_top), (c_top, c_bot, c_out)):
        f = bm.faces.new(fv)
        f.material_index = 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler((math.radians(-6), math.radians(sgn * 14), math.radians(sgn * -8)), "XYZ")
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_eye)
    obj.data.materials.append(mat_core)
    return obj


def make_wing_membrane(name: str, bone_pts: list, scallop_depth: float, mat):
    bm = bmesh.new()
    thickness = 0.04
    uv_layer = bm.loops.layers.uv.verify()

    for f_idx in range(len(bone_pts) - 1):
        a_pts = bone_pts[f_idx]
        b_pts = bone_pts[f_idx + 1]
        m = min(len(a_pts), len(b_pts))
        for seg in range(m - 1):
            t0 = seg / float(m - 1)
            t1 = (seg + 1) / float(m - 1)
            p00, p01 = a_pts[seg], a_pts[seg + 1]
            p10, p11 = b_pts[seg], b_pts[seg + 1]
            mid0 = (p00 + p10) * 0.5
            mid1 = (p01 + p11) * 0.5
            if seg == m - 2:
                pull_dir = (a_pts[0] - mid1).normalized()
                mid1 = mid1 + pull_dir * scallop_depth
            # Slight graceful curve outward for realism
            nrm = (p01 - p00).cross(p10 - p00)
            if nrm.length < 1e-6:
                nrm = Vector((0, 1, 0))
            nrm.normalize()
            mid0 = mid0 + nrm * 0.06
            mid1 = mid1 + nrm * 0.04

            for sign in (1.0, -1.0):
                off = nrm * (thickness * 0.5 * sign)
                v00 = bm.verts.new(p00 + off)
                v01 = bm.verts.new(p01 + off)
                vm0 = bm.verts.new(mid0 + off)
                vm1 = bm.verts.new(mid1 + off)
                v10 = bm.verts.new(p10 + off)
                v11 = bm.verts.new(p11 + off)

                u0 = f_idx / float(max(1, len(bone_pts) - 1))
                u1 = (f_idx + 1) / float(max(1, len(bone_pts) - 1))
                um = (u0 + u1) * 0.5
                if sign > 0:
                    f1 = bm.faces.new((v00, vm0, vm1, v01))
                    f2 = bm.faces.new((vm0, v10, v11, vm1))
                    uvs1 = [(u0, t0), (um, t0), (um, t1), (u0, t1)]
                    uvs2 = [(um, t0), (u1, t0), (u1, t1), (um, t1)]
                else:
                    f1 = bm.faces.new((v01, vm1, vm0, v00))
                    f2 = bm.faces.new((vm1, v11, v10, vm0))
                    uvs1 = list(reversed([(u0, t0), (um, t0), (um, t1), (u0, t1)]))
                    uvs2 = list(reversed([(um, t0), (u1, t0), (u1, t1), (um, t1)]))
                for lp, uv in zip(f1.loops, uvs1):
                    lp[uv_layer].uv = uv
                for lp, uv in zip(f2.loops, uvs2):
                    lp[uv_layer].uv = uv

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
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


# ---------------------------------------------------------------------------
# Fiery Aura VFX Builder (ground ring + swirling flame ribbons + embers)
# ---------------------------------------------------------------------------
def make_flame_ribbon(name: str, radius_start: float, radius_end: float,
                      z_start: float, z_end: float, angle_start: float,
                      angle_sweep: float, width: float, mat, segs: int = 18):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    rows = []
    for i in range(segs + 1):
        t = i / float(segs)
        ang = angle_start + t * angle_sweep
        r = radius_start + (radius_end - radius_start) * t + math.sin(t * math.pi * 2.0) * 0.28
        z = z_start + (z_end - z_start) * t
        w = width * math.sin(t * math.pi)
        c = Vector((math.cos(ang) * r, math.sin(ang) * r, z))
        radial = Vector((math.cos(ang), math.sin(ang), 0.15)).normalized()
        v_in = bm.verts.new(c - radial * (w * 0.5) - Vector((0, 0, w * 0.35)))
        v_out = bm.verts.new(c + radial * (w * 0.5) + Vector((0, 0, w * 0.35)))
        rows.append((v_in, v_out, t))

    for i in range(segs):
        a0, a1, t0 = rows[i]
        b0, b1, t1 = rows[i + 1]
        f = bm.faces.new((a0, a1, b1, b0))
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


def make_ground_aura_ring(name: str, inner_r: float, outer_r: float, z: float, mat, segs: int = 40):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    ring_in = []
    ring_out = []
    for i in range(segs):
        ang = (i / float(segs)) * math.pi * 2.0
        ring_in.append(bm.verts.new((math.cos(ang) * inner_r, math.sin(ang) * inner_r, z)))
        ring_out.append(bm.verts.new((math.cos(ang) * outer_r, math.sin(ang) * outer_r, z)))
    for i in range(segs):
        ni = (i + 1) % segs
        f = bm.faces.new((ring_in[i], ring_out[i], ring_out[ni], ring_in[ni]))
        u0 = i / float(segs)
        u1 = (i + 1) / float(segs)
        for lp, uv in zip(f.loops, [(0.5, 0.25), (0.5, 0.92), (0.5, 0.92), (0.5, 0.25)]):
            lp[uv_layer].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def build_aura_vfx(tex: dict):
    mat_aura = make_aura_material("Mat_AuraFlame", tex["aura"], emit_strength=3.6)
    mat_ember = make_solid_material(
        "Mat_AuraEmber", (1.0, 0.22, 0.02), roughness=0.2,
        emit_color=(1.0, 0.26, 0.02), emit_strength=3.8
    )
    aura_parts = []

    # Ground molten aura ring beneath the beast
    aura_parts.append(make_ground_aura_ring("AuraVFX_GroundRingInner", 2.45, 3.15, 0.04, mat_aura, segs=44))
    aura_parts.append(make_ground_aura_ring("AuraVFX_GroundRingOuter", 3.65, 4.10, 0.06, mat_aura, segs=44))

    # 5 dramatic swirling flame ribbons kept clear of the lion's face (-Y front)
    ribbon_specs = [
        # Left flank swirling up behind left wing
        (3.4, 2.9, 0.25, 4.4, math.radians(110), math.radians(135), 0.92),
        # Right flank swirling up behind right wing
        (3.4, 2.9, 0.30, 4.6, math.radians(-30), math.radians(-125), 0.90),
        # Low front-to-side sweeping ring hugging paws (well below face!)
        (3.3, 3.8, 0.22, 1.45, math.radians(190), math.radians(150), 0.68),
        # Upper back rising aura arc behind horns/wings
        (3.2, 4.4, 1.80, 5.4, math.radians(20),  math.radians(140), 0.78),
        # Trailing tail-side volcanic swirl
        (3.0, 4.0, 0.45, 3.6, math.radians(65),  math.radians(110), 0.72),
    ]
    for idx, (r0, r1, z0, z1, a0, sw, wd) in enumerate(ribbon_specs):
        aura_parts.append(make_flame_ribbon(f"AuraVFX_Ribbon_{idx}", r0, r1, z0, z1, a0, sw, wd, mat_aura))

    # Floating glowing embers / sparks swirling outside the face area
    rng = random.Random(2026)
    for ei in range(28):
        ang = rng.uniform(0, math.pi * 2.0)
        dist = rng.uniform(2.5, 5.5)
        ez = rng.uniform(0.45, 6.0)
        ex = math.cos(ang) * dist
        ey = math.sin(ang) * dist * 0.75
        # Keep embers clear of the lion's roaring face
        if ey < -1.5 and abs(ex) < 1.3 and 2.5 < ez < 4.5:
            ey -= 1.2
        sz = rng.uniform(0.038, 0.082)
        aura_parts.append(make_sculpted_ellipsoid(
            f"AuraVFX_Ember_{ei}",
            (ex, ey, ez),
            (sz, sz * 0.8, sz * 1.55),
            rot_deg=(rng.uniform(-25, 25), rng.uniform(-25, 25), rng.uniform(0, 180)),
            segs=6, rings=5, mat=mat_ember, smooth=True
        ))

    return aura_parts


# ---------------------------------------------------------------------------
# Main Build
# ---------------------------------------------------------------------------
def build_magma_lion_dragon_v2():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tex = generate_textures()

    mat_magma = make_textured_material(
        "Mat_MagmaBasalt", tex["magma_col"], tex["magma_em"],
        emit_strength=2.45, roughness=0.50, metallic=0.16
    )
    mat_gold = make_textured_material(
        "Mat_StylizedGold", tex["gold_col"], emit_img=None,
        emit_strength=0.12, roughness=0.32, metallic=0.48
    )
    mat_wing = make_textured_material(
        "Mat_LavaWingMembrane", tex["wing_col"], emit_img=tex["wing_col"],
        emit_strength=1.90, roughness=0.42, metallic=0.0
    )
    mat_eye = make_solid_material(
        "Mat_SharpCrimsonEye", (1.0, 0.03, 0.01), roughness=0.12,
        emit_color=(1.0, 0.03, 0.01), emit_strength=3.6
    )
    mat_eye_core = make_solid_material(
        "Mat_SharpEyeCore", (1.0, 0.55, 0.08), roughness=0.08,
        emit_color=(1.0, 0.65, 0.12), emit_strength=6.5
    )
    mat_mouth = make_solid_material("Mat_InnerMouth", (0.24, 0.02, 0.03), roughness=0.6)
    mat_fang = make_solid_material("Mat_IvoryFang", (0.97, 0.94, 0.87), roughness=0.22, metallic=0.05)
    mat_obsidian = make_solid_material("Mat_DarkObsidian", (0.045, 0.024, 0.026), roughness=0.42, metallic=0.28)

    body_parts = []

    # ---- SCULPTED ORGANIC MUSCULAR TORSO (facing -Y -> -Z in Roblox) ----
    torso_rings = [
        (Vector((0.0, -1.65, 2.52)), 0.72, 0.68),  # front chest lip
        (Vector((0.0, -1.05, 2.50)), 1.08, 0.98),  # broad heroic lion ribcage
        (Vector((0.0, -0.35, 2.38)), 1.04, 0.95),  # muscular shoulder barrel
        (Vector((0.0,  0.48, 2.26)), 0.84, 0.78),  # athletic tapered waist
        (Vector((0.0,  1.32, 2.28)), 0.90, 0.84),  # muscular pelvis/haunch
        (Vector((0.0,  2.08, 2.22)), 0.72, 0.68),  # rump tapering to tail
    ]
    body_parts.append(make_organic_loft("Torso_Organic", torso_rings, sides=14, mat=mat_magma, uv_scale=0.46))

    # Shoulder muscle bulges
    for sgn in (-1, 1):
        body_parts.append(make_sculpted_ellipsoid(
            f"ShoulderMuscle_{sgn}", (sgn * 0.96, -0.78, 2.34), (0.58, 0.68, 0.72),
            rot_deg=(-12, sgn * -8, sgn * -6), segs=12, rings=8, mat=mat_magma
        ))
        body_parts.append(make_sculpted_ellipsoid(
            f"HipMuscle_{sgn}", (sgn * 0.86, 1.48, 2.18), (0.52, 0.64, 0.66),
            rot_deg=(14, sgn * 6, 0), segs=12, rings=8, mat=mat_magma
        ))

    # Curved golden armored chest/belly plates hugging the chest contour
    for idx, (y, z, rx, rz, pitch) in enumerate([
        (-1.58, 1.88, 0.62, 0.16, 40),
        (-1.42, 2.12, 0.70, 0.17, 34),
        (-1.18, 2.34, 0.74, 0.17, 26),
        (-0.88, 2.50, 0.70, 0.16, 18),
        (-1.32, 1.66, 0.56, 0.15, 56),
        (-0.86, 1.50, 0.50, 0.14, 74),
    ]):
        body_parts.append(make_sculpted_ellipsoid(
            f"ChestArmor_{idx}", (0.0, y, z), (rx, 0.28, rz),
            rot_deg=(pitch, 0, 0), segs=10, rings=6, mat=mat_gold
        ))

    # ---- SCULPTED MUSCULAR LEGS + ROUNDED PAWS + CURVED GOLDEN CLAWS ----
    leg_defs = [
        ("FL", -1, True,  -1.02, -0.82, -1.14, -1.14),
        ("FR",  1, True,   1.02, -0.82,  1.14, -1.14),
        ("RL", -1, False, -0.92,  1.52, -1.00,  1.68),
        ("RR",  1, False,  0.92,  1.52,  1.00,  1.68),
    ]
    for lname, sgn, is_front, hx, hy, px, py in leg_defs:
        if is_front:
            rings_leg = [
                (Vector((hx, hy, 2.18)), 0.52, 0.56),
                (Vector((hx + sgn * 0.06, hy - 0.16, 1.52)), 0.44, 0.46),
                (Vector((px, py + 0.04, 0.92)), 0.36, 0.38),
                (Vector((px, py - 0.04, 0.36)), 0.40, 0.42),
            ]
        else:
            rings_leg = [
                (Vector((hx, hy, 2.12)), 0.50, 0.58),
                (Vector((hx + sgn * 0.05, hy + 0.34, 1.44)), 0.42, 0.46),  # athletic hind hock
                (Vector((px, py + 0.18, 0.88)), 0.33, 0.36),
                (Vector((px, py - 0.02, 0.36)), 0.38, 0.40),
            ]
        body_parts.append(make_organic_loft(f"Leg_{lname}", rings_leg, sides=10, mat=mat_magma, uv_scale=0.52))

        # Sculpted golden shin guard plate wrapping outer leg edge
        body_parts.append(make_sculpted_ellipsoid(
            f"ShinGuard_{lname}",
            (px + sgn * 0.24, py + (-0.18 if is_front else 0.16), 0.68),
            (0.18, 0.24, 0.48), rot_deg=(0, sgn * 10, 0), segs=8, rings=6, mat=mat_gold
        ))
        body_parts.append(make_sculpted_ellipsoid(
            f"AnkleGuard_{lname}",
            (px + sgn * 0.22, py + (-0.22 if is_front else 0.20), 0.32),
            (0.22, 0.28, 0.18), rot_deg=(0, 0, 0), segs=8, rings=6, mat=mat_gold
        ))

        # Rounded muscular lion paw (flat bottom touching Z=0!)
        body_parts.append(make_sculpted_ellipsoid(
            f"Paw_{lname}", (px, py - 0.18, 0.24), (0.48, 0.58, 0.28),
            segs=12, rings=8, mat=mat_obsidian, flatten_bottom=0.18
        ))
        # Individual sculpted toes
        for ti, tx in enumerate((-0.26, 0.0, 0.26)):
            body_parts.append(make_sculpted_ellipsoid(
                f"Toe_{lname}_{ti}", (px + tx, py - 0.52, 0.20), (0.14, 0.20, 0.18),
                segs=8, rings=6, mat=mat_obsidian, flatten_bottom=0.22
            ))
            # Sharp curved golden claw
            body_parts.append(make_curved_spike(
                f"Claw_{lname}_{ti}", 0.085, 0.115, 0.52, 5,
                (px + tx, py - 0.64, 0.22), Vector((0.0, -0.82, -0.54)),
                roll_deg=35, mat=mat_gold, curve_vec=Vector((0.0, 0.12, -0.18)), segs=3, smooth=True
            ))

    # ---- SCULPTED ORGANIC LION HEAD (NO cube skull!) ----
    # Cranium
    body_parts.append(make_sculpted_ellipsoid(
        "Head_Cranium", (0.0, -1.68, 3.68), (0.74, 0.78, 0.64),
        rot_deg=(-6, 0, 0), segs=14, rings=10, mat=mat_gold, taper_front=0.22
    ))
    # Sculpted dark brow mask ridge wrapping above the sharp eyes
    body_parts.append(make_sculpted_ellipsoid(
        "Head_BrowMask", (0.0, -2.02, 3.96), (0.72, 0.44, 0.24),
        rot_deg=(14, 0, 0), segs=12, rings=7, mat=mat_obsidian, taper_front=0.25
    ))
    # Muscular rounded lion snout / bridge
    body_parts.append(make_sculpted_ellipsoid(
        "Head_Snout", (0.0, -2.38, 3.55), (0.46, 0.50, 0.25),
        rot_deg=(-6, 0, 0), segs=12, rings=8, mat=mat_gold, taper_front=0.22
    ))
    # Sculpted whisker pads on sides of muzzle
    for sgn in (-1, 1):
        body_parts.append(make_sculpted_ellipsoid(
            f"WhiskerPad_{sgn}", (sgn * 0.24, -2.54, 3.46), (0.20, 0.24, 0.15),
            segs=8, rings=6, mat=mat_gold
        ))
    # Sleek obsidian nose
    body_parts.append(make_sculpted_ellipsoid(
        "Head_Nose", (0.0, -2.84, 3.62), (0.17, 0.12, 0.11),
        rot_deg=(16, 0, 0), segs=8, rings=6, mat=mat_obsidian
    ))
    # Open roaring lower jaw
    body_parts.append(make_sculpted_ellipsoid(
        "Head_LowerJaw", (0.0, -2.28, 3.04), (0.36, 0.44, 0.15),
        rot_deg=(28, 0, 0), segs=10, rings=7, mat=mat_gold, taper_front=0.18
    ))
    # Inner dark crimson mouth cavity
    body_parts.append(make_sculpted_ellipsoid(
        "Head_InnerMouth", (0.0, -2.22, 3.28), (0.30, 0.36, 0.19),
        rot_deg=(16, 0, 0), segs=8, rings=6, mat=mat_mouth
    ))
    # Sharp ivory fangs + incisors
    for sgn in (-1, 1):
        body_parts.append(make_curved_spike(
            f"FangUpper_{sgn}", 0.058, 0.058, 0.29, 5,
            (sgn * 0.24, -2.62, 3.40), Vector((0, -0.06, -1.0)), mat=mat_fang, smooth=True
        ))
        body_parts.append(make_curved_spike(
            f"FangLower_{sgn}", 0.048, 0.048, 0.22, 5,
            (sgn * 0.19, -2.50, 3.10), Vector((0, -0.18, 1.0)), mat=mat_fang, smooth=True
        ))
    for ix in (-0.10, 0.0, 0.10):
        body_parts.append(make_curved_spike(
            f"Incisor_{ix:.2f}", 0.028, 0.028, 0.10, 4,
            (ix, -2.69, 3.41), Vector((0, -0.08, -1.0)), mat=mat_fang, smooth=True
        ))

    # ---- RAZOR-SHARP PREDATORY EYES ----
    for sgn in (-1, 1):
        body_parts.append(make_sharp_eye(
            f"SharpEye_{sgn}", (sgn * 0.38, -2.42, 3.82), sgn, mat_eye, mat_eye_core
        ))
        # Swept-back fierce brow fin above each eye
        body_parts.append(make_curved_spike(
            f"BrowFin_{sgn}", 0.11, 0.06, 0.56, 4,
            (sgn * 0.22, -2.38, 3.96), Vector((sgn * 0.85, 0.42, 0.34)),
            mat=mat_obsidian, smooth=False
        ))

    # ---- LUSH LAYERED GOLDEN SPIKE MANE ----
    mane_rings = [
        (-1.74, 3.42, 0.84, 0.78, 16, 1.12, 0.27, 0.56),
        (-1.28, 3.30, 1.14, 1.08, 18, 1.38, 0.33, 0.72),
        (-0.80, 3.08, 1.32, 1.18, 16, 1.32, 0.35, 0.88),
    ]
    spike_idx = 0
    rng = random.Random(99)
    for r_idx, (cy, cz, rx, rz, count, slen, br, tilt_back) in enumerate(mane_rings):
        for i in range(count):
            ang = (i / float(count)) * math.pi * 2.0 + (r_idx * 0.19)
            dx, dz = math.cos(ang), math.sin(ang)
            loc = (dx * rx, cy, cz + dz * rz)
            length = slen * rng.uniform(0.86, 1.16)
            if dz < -0.3:
                dir_v = Vector((dx * 0.68, -0.06 + r_idx * 0.12, dz * 1.18))
                length *= 1.18
            else:
                dir_v = Vector((dx * 0.96, tilt_back, dz * 0.90))
            body_parts.append(make_curved_spike(
                f"ManeSpike_{spike_idx}", br * rng.uniform(0.92, 1.10), br * 0.72,
                length, 5, loc, dir_v, roll_deg=rng.uniform(0, 45), mat=mat_gold,
                curve_vec=Vector((0, 0.14, -0.08)), segs=3, smooth=False
            ))
            spike_idx += 1

    # Lower chest mane cascade
    for i, (cx, cy, cz, dvec, ln) in enumerate([
        (0.0, -1.66, 2.48, Vector((0.0, -0.32, -1.0)), 1.05),
        (-0.44, -1.58, 2.55, Vector((-0.34, -0.30, -1.0)), 0.96),
        (0.44, -1.58, 2.55, Vector((0.34, -0.30, -1.0)), 0.96),
        (-0.82, -1.44, 2.68, Vector((-0.62, -0.22, -0.92)), 0.90),
        (0.82, -1.44, 2.68, Vector((0.62, -0.22, -0.92)), 0.90),
    ]):
        body_parts.append(make_curved_spike(
            f"ManeChest_{i}", 0.28, 0.22, ln, 5, (cx, cy, cz), dvec,
            roll_deg=18, mat=mat_gold, curve_vec=Vector((0, 0.08, -0.10)), segs=3, smooth=False
        ))

    # ---- SWEEPING CURVED HORNS ----
    for sgn in (-1, 1):
        body_parts.append(make_curved_tube(
            f"HornOuter_{sgn}",
            [
                (sgn * 0.52, -1.68, 4.14),
                (sgn * 0.86, -1.34, 4.62),
                (sgn * 1.18, -0.90, 4.94),
                (sgn * 1.40, -0.50, 5.28),
                (sgn * 1.50, -0.32, 5.66),
            ],
            [0.19, 0.16, 0.13, 0.09, 0.035], sides=8,
            mat_base=mat_obsidian, mat_tip=mat_gold, split_ratio=0.48, smooth=True
        ))
        body_parts.append(make_curved_tube(
            f"HornInner_{sgn}",
            [
                (sgn * 0.26, -1.80, 4.20),
                (sgn * 0.42, -1.44, 4.76),
                (sgn * 0.56, -1.08, 5.18),
                (sgn * 0.62, -0.80, 5.56),
            ],
            [0.14, 0.11, 0.085, 0.035], sides=8, mat_base=mat_gold, smooth=True
        ))

    # ---- MASSIVE ORGANIC DRAGON WINGS ----
    for sgn in (-1, 1):
        side = "L" if sgn < 0 else "R"
        shoulder = Vector((sgn * 0.88, -0.22, 3.00))
        elbow = Vector((sgn * 2.18, 0.56, 3.55))
        wrist = Vector((sgn * 3.18, 0.32, 5.18))

        body_parts.append(make_curved_tube(
            f"WingArm_{side}",
            [shoulder, (shoulder + elbow) * 0.5 + Vector((0, 0, -0.14)), elbow, wrist],
            [0.24, 0.20, 0.18, 0.21], sides=8, mat_base=mat_magma, smooth=True
        ))
        body_parts.append(make_sculpted_ellipsoid(
            f"WingWristArmor_{side}", tuple(wrist + Vector((0, 0, 0.12))),
            (0.28, 0.28, 0.26), rot_deg=(0, sgn * -24, 0), segs=8, rings=6, mat=mat_gold
        ))
        body_parts.append(make_curved_spike(
            f"WingThumbClaw_{side}", 0.12, 0.12, 0.68, 5,
            tuple(wrist + Vector((sgn * 0.06, -0.10, 0.28))),
            Vector((sgn * 0.24, -0.25, 1.0)), mat=mat_gold, smooth=True
        ))

        finger_defs = [
            [wrist, Vector((sgn * 4.58, 0.96, 4.68)), Vector((sgn * 5.72, 1.40, 3.74))],
            [wrist, Vector((sgn * 4.28, 1.14, 3.72)), Vector((sgn * 5.02, 1.50, 2.38))],
            [wrist, Vector((sgn * 3.46, 1.18, 3.12)), Vector((sgn * 3.88, 1.44, 1.82))],
            [elbow, Vector((sgn * 2.40, 1.10, 2.66)), Vector((sgn * 2.50, 1.34, 1.66))],
            [shoulder, Vector((sgn * 1.44, 0.72, 2.36)), Vector((sgn * 1.54, 1.06, 1.92))],
        ]
        for fi, fpts in enumerate(finger_defs):
            body_parts.append(make_curved_tube(
                f"WingFinger_{side}_{fi}", fpts, [0.10, 0.075, 0.036], sides=7,
                mat_base=mat_obsidian, mat_tip=mat_gold, split_ratio=0.72, smooth=True
            ))
            if fi < 3:
                tip_dir = (fpts[-1] - fpts[-2]).normalized()
                body_parts.append(make_curved_spike(
                    f"WingTipClaw_{side}_{fi}", 0.068, 0.068, 0.34, 5,
                    tuple(fpts[-1]), tip_dir, mat=mat_gold, smooth=True
                ))
        body_parts.append(make_wing_membrane(
            f"WingMembrane_{side}", finger_defs, scallop_depth=0.48, mat=mat_wing
        ))

    # ---- DORSAL GOLDEN SPINE SPIKES + CURLING DRAGON TAIL ----
    for si, (sloc, sdir, slen, srad) in enumerate([
        ((0.0, 0.42, 2.98), Vector((0, 0.42, 1.0)), 0.72, 0.18),
        ((0.0, 0.90, 2.96), Vector((0, 0.48, 1.0)), 0.68, 0.17),
        ((0.0, 1.36, 2.92), Vector((0, 0.54, 1.0)), 0.64, 0.16),
        ((0.0, 1.82, 2.86), Vector((0, 0.62, 0.92)), 0.60, 0.15),
        ((0.0, 2.22, 2.74), Vector((0, 0.74, 0.84)), 0.56, 0.14),
    ]):
        body_parts.append(make_curved_spike(
            f"BackSpike_{si}", srad, srad * 0.65, slen, 4, sloc, sdir,
            mat=mat_gold, curve_vec=Vector((0, 0.12, 0.0)), segs=3, smooth=False
        ))

    tail_pts = [
        Vector((0.0, 2.02, 2.34)),
        Vector((0.28, 2.94, 1.98)),
        Vector((0.90, 3.52, 1.44)),
        Vector((1.52, 3.68, 0.86)),
        Vector((1.66, 3.12, 0.52)),
        Vector((1.18, 2.46, 0.64)),
        Vector((0.54, 2.18, 1.00)),
        Vector((0.14, 2.34, 1.44)),
    ]
    tail_rad = [0.46, 0.39, 0.33, 0.27, 0.22, 0.18, 0.13, 0.075]
    body_parts.append(make_curved_tube(
        "Tail_Body", [tuple(p) for p in tail_pts], tail_rad, sides=10, mat_base=mat_magma, smooth=True
    ))
    for ti in range(len(tail_pts) - 1):
        p = (tail_pts[ti] + tail_pts[ti + 1]) * 0.5
        tang = (tail_pts[ti + 1] - tail_pts[ti]).normalized()
        out_dir = (Vector((0, 0, 1)) + tang * 0.35).normalized()
        body_parts.append(make_curved_spike(
            f"TailSpike_{ti}", 0.11 * (1.0 - ti * 0.07), 0.075,
            0.44 * (1.0 - ti * 0.06), 4, tuple(p + Vector((0, 0, tail_rad[ti] * 0.68))),
            out_dir, mat=mat_gold, smooth=False
        ))
    tip_t = (tail_pts[-1] - tail_pts[-2]).normalized()
    body_parts.append(make_curved_spike(
        "TailTipBlade", 0.16, 0.08, 0.56, 4, tuple(tail_pts[-1]), tip_t, mat=mat_gold, smooth=False
    ))

    # ---- Join CLEAN creature mesh & ground dead-flush on Z = 0.000 ----
    bpy.ops.object.select_all(action="DESELECT")
    for obj in body_parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = body_parts[0]
    bpy.ops.object.join()
    hero = bpy.context.active_object
    hero.name = "MagmaLionDragon_v2"

    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    min_z = min(v.co.z for v in hero.data.vertices)
    if abs(min_z) > 1e-4:
        for v in hero.data.vertices:
            v.co.z -= min_z
        hero.data.update()

    tri_count = sum(max(0, len(p.vertices) - 2) for p in hero.data.polygons)
    print(f"[MODEL v2] Polys={len(hero.data.polygons)} Tris={tri_count} Mats={len(hero.data.materials)} minZ={min(v.co.z for v in hero.data.vertices):.4f}")

    # Export CLEAN creature (no aura) for rigged Roblox gameplay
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

    # ---- Build AURA VFX around the beast ----
    aura_parts = build_aura_vfx(tex)

    # Export WITH AURA (hero + aura meshes together)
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
    render_preview(RENDER_HERO, loc=(-8.4, -12.4, 3.85), target=(0.0, 0.2, 2.55), lens=34)
    render_preview(RENDER_SIDE, loc=(9.6, 8.8, 4.6), target=(0.0, 0.5, 2.45), lens=32)


def setup_stage():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("NightVolcanicV2")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.012, 0.016, 0.045, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    mat_floor = make_solid_material("Mat_StageFloor", (0.06, 0.06, 0.085), roughness=0.72, metallic=0.14)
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

    add_area("KeyWarm", (-6.8, -8.2, 6.8), (0, 0, 2.5), 920, 6.5, (1.0, 0.80, 0.52))
    add_area("RimCool", (7.2, 6.5, 7.2), (0, 0, 2.5), 720, 7.0, (0.50, 0.72, 1.0))

    lava = bpy.data.lights.new("LavaUnderglow", "POINT")
    lava.energy = 380
    lava.color = (1.0, 0.20, 0.03)
    lo = bpy.data.objects.new("LavaUnderglow", lava)
    lo.location = (0.0, -1.0, 0.72)
    bpy.context.collection.objects.link(lo)


def render_preview(out_path: str, loc: tuple, target: tuple, lens: float = 34.0):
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
    build_magma_lion_dragon_v2()
