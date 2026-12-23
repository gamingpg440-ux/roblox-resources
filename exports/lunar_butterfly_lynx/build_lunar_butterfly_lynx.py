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

BLEND_OUT = os.path.join(SCRIPT_DIR, "LunarButterflyLynx.blend")
FBX_CLEAN = os.path.join(SCRIPT_DIR, "LunarButterflyLynx.fbx")
GLB_CLEAN = os.path.join(SCRIPT_DIR, "LunarButterflyLynx.glb")
FBX_AURA = os.path.join(SCRIPT_DIR, "LunarButterflyLynx_WithAura.fbx")
GLB_AURA = os.path.join(SCRIPT_DIR, "LunarButterflyLynx_WithAura.glb")
RENDER_HERO = os.path.join(SCRIPT_DIR, "preview_lynx_hero.png")
RENDER_SIDE = os.path.join(SCRIPT_DIR, "preview_lynx_back_side.png")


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


def generate_textures():
    print("[TEX] Generating Lunar Butterfly Lynx fur, wing & eye textures...")
    res = 512
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    a = np.ones((res, res), dtype=np.float32)

    # 1) Soft snowy white with dusty lavender tabby stripes
    wave = np.sin(xx * math.pi * 2.0 * 3.0) * 0.045 + np.sin(xx * math.pi * 2.0 * 7.0) * 0.015
    stripe_field = np.sin((yy + wave) * math.pi * 2.0 * 5.0)
    stripe = np.clip((stripe_field - 0.18) / 0.35, 0.0, 1.0)
    # Soft white fur base (0.94, 0.91, 0.96) -> dusty lavender-plum stripe (0.46, 0.39, 0.56)
    fr = 0.94 * (1.0 - stripe) + 0.46 * stripe
    fg = 0.91 * (1.0 - stripe) + 0.39 * stripe
    fb = 0.96 * (1.0 - stripe) + 0.56 * stripe
    img_fur_stripe = save_rgba_png(np.stack([fr, fg, fb, a], axis=-1), os.path.join(TEX_DIR, "lynx_fur_tabby.png"))

    # 2) Luminous stained-glass butterfly wing (dark plum border + dark veins + glowing lilac-pink-white interior)
    # Coordinates centered per wing UV (u: 0 root -> 1 outer edge, v: 0 bottom -> 1 top)
    r_dist = np.sqrt((xx * 0.92) ** 2 + ((yy - 0.48) * 1.12) ** 2)
    # Border thickens toward outer rim
    border = np.clip((r_dist - 0.72) / 0.08, 0.0, 1.0)
    # Delicate radial butterfly veins emanating from wing root (u=0, v=0.5)
    ang = np.arctan2((yy - 0.5), np.maximum(xx, 0.02))
    vein_rad = np.abs(np.sin(ang * 7.5))
    vein_mask = np.clip(1.0 - vein_rad / 0.095, 0.0, 1.0)
    # Secondary curved cross-vein arc
    cross_vein = np.clip(1.0 - np.abs(r_dist - 0.46) / 0.022, 0.0, 1.0)
    dark_lines = np.clip(np.maximum(border, np.maximum(vein_mask * 0.85, cross_vein * 0.75)), 0.0, 1.0)

    # Interior glow: bright pearly pink-white core -> luminous pastel violet -> deep plum rim
    core_glow = np.clip(1.0 - r_dist / 0.78, 0.0, 1.0)
    wr_in = 0.62 + 0.36 * (core_glow ** 0.75)
    wg_in = 0.32 + 0.60 * (core_glow ** 1.35)
    wb_in = 0.94 + 0.06 * core_glow

    # Dark plum vein/border color
    wr = wr_in * (1.0 - dark_lines) + 0.14 * dark_lines
    wg = wg_in * (1.0 - dark_lines) + 0.08 * dark_lines
    wb = wb_in * (1.0 - dark_lines) + 0.24 * dark_lines

    # Subtle bright white-lilac dots on outer dark border
    dots = np.clip(1.0 - np.abs(np.sin(ang * 14.0)) / 0.24, 0.0, 1.0) * np.clip(1.0 - np.abs(r_dist - 0.84) / 0.032, 0.0, 1.0)
    wr = np.clip(wr + dots * 0.82, 0.0, 1.0)
    wg = np.clip(wg + dots * 0.68, 0.0, 1.0)
    wb = np.clip(wb + dots * 0.92, 0.0, 1.0)
    img_wing = save_rgba_png(np.stack([wr, wg, wb, a], axis=-1), os.path.join(TEX_DIR, "lynx_butterfly_wing.png"))

    # Emissive wing map (interior glows strongly, veins stay crisp & dark!)
    em_mask = (1.0 - dark_lines * 0.94)
    ew_r = wr * em_mask
    ew_g = wg * em_mask
    ew_b = wb * em_mask
    img_wing_em = save_rgba_png(np.stack([ew_r, ew_g, ew_b, a], axis=-1), os.path.join(TEX_DIR, "lynx_butterfly_wing_em.png"))

    # 3) Anime violet gradient eye texture (dark top lash/lid -> deep plum -> glowing bright lilac bottom + sparkle)
    ey = yy  # 0 bottom, 1 top
    er = 0.72 * (1.0 - ey) + 0.12 * ey
    eg = 0.42 * (1.0 - ey) + 0.04 * ey
    eb = 0.98 * (1.0 - ey) + 0.24 * ey
    # Dark pupil center
    pup = np.clip(1.0 - np.sqrt(((xx - 0.5) * 1.4) ** 2 + ((yy - 0.42) * 1.2) ** 2) / 0.24, 0.0, 1.0)
    er *= (1.0 - pup * 0.72)
    eg *= (1.0 - pup * 0.82)
    eb *= (1.0 - pup * 0.48)
    # Dark top eyeliner band
    lash = np.clip((ey - 0.76) / 0.06, 0.0, 1.0)
    er *= (1.0 - lash * 0.92)
    eg *= (1.0 - lash * 0.94)
    eb *= (1.0 - lash * 0.86)
    # Bright anime sparkle highlight
    sp1 = np.clip(1.0 - np.sqrt((xx - 0.34) ** 2 + (yy - 0.62) ** 2) / 0.10, 0.0, 1.0)
    sp2 = np.clip(1.0 - np.sqrt((xx - 0.64) ** 2 + (yy - 0.26) ** 2) / 0.06, 0.0, 1.0)
    sp = np.clip(sp1 + sp2, 0.0, 1.0)
    er = np.clip(er + sp * 0.95, 0.0, 1.0)
    eg = np.clip(eg + sp * 0.92, 0.0, 1.0)
    eb = np.clip(eb + sp * 1.00, 0.0, 1.0)
    img_eye = save_rgba_png(np.stack([er, eg, eb, a], axis=-1), os.path.join(TEX_DIR, "lynx_anime_eye.png"))

    # 4) Soft pastel lilac aura ring gradient
    ay, ax = yy, xx
    edge_fade = np.maximum(np.sin(ax * math.pi), 0.0) ** 1.5
    tip_fade = (1.0 - ay) ** 0.7 * np.clip(ay * 4.5, 0.0, 1.0)
    alpha_a = np.clip(edge_fade * tip_fade * 0.88, 0.0, 1.0)
    ar = np.clip(0.76 + 0.22 * edge_fade, 0.0, 1.0)
    ag = np.clip(0.46 + 0.38 * (edge_fade ** 2), 0.0, 1.0)
    ab = np.ones((res, res), dtype=np.float32) * 1.0
    img_aura = save_rgba_png(np.stack([ar, ag, ab, alpha_a], axis=-1), os.path.join(TEX_DIR, "lynx_aura_lilac.png"))

    for im in (img_fur_stripe, img_wing, img_wing_em, img_eye, img_aura):
        im.pack()

    return {
        "fur_tabby": img_fur_stripe,
        "wing": img_wing,
        "wing_em": img_wing_em,
        "eye": img_eye,
        "aura": img_aura,
    }


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------
def make_textured_material(name, col_img, em_img=None, emit_strength=0.0, roughness=0.72, metallic=0.0):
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


def make_aura_material(name, aura_img, emit_strength=3.2):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.25
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    ta = nt.nodes.new("ShaderNodeTexImage")
    ta.image = aura_img
    nt.links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ta.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(ta.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def make_solid_material(name, color, roughness=0.72, metallic=0.0, emit_color=None, emit_strength=0.0):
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
# Organic Fluffy Geometry Helpers
# ---------------------------------------------------------------------------
def add_box_uv(obj, scale=0.45):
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


def make_organic_loft(name, rings_spec, sides=12, mat=None, uv_scale=0.45, smooth=True):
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
                            mat=None, uv_scale=0.48, flatten_bottom=0.0, taper_front=0.0, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    sx, sy, sz = scale
    for v in bm.verts:
        tf = 1.0
        if taper_front != 0.0 and v.co.y < 0:
            tf = max(0.38, 1.0 - (-v.co.y) * taper_front)
        v.co.x *= sx * tf
        v.co.y *= sy
        v.co.z *= sz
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


def make_fur_tuft(name, rx, ry, length, sides, loc, direction, roll_deg=0.0,
                  mat=None, curve_vec=None, segs=3, smooth=True):
    bm = bmesh.new()
    rings = []
    for s in range(segs):
        t = s / float(segs)
        sc = (1.0 - t * 0.72) ** 0.85
        off = Vector((0, 0, t * length))
        if curve_vec is not None:
            off += curve_vec * (t * t)
        ring = []
        for i in range(sides):
            ang = (i / float(sides)) * math.pi * 2.0 + math.radians(roll_deg)
            ring.append(bm.verts.new((math.cos(ang) * rx * sc + off.x, math.sin(ang) * ry * sc + off.y, off.z)))
        rings.append(ring)
    tip = bm.verts.new(Vector((0, 0, length)) + (curve_vec if curve_vec is not None else Vector((0, 0, 0))))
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
    add_box_uv(obj, 0.55)
    return obj


def make_butterfly_wing(name, root: Vector, sgn: int, is_upper: bool, mat):
    """Build a gracefully curved double-sided stained-glass butterfly wing with exact [0,1] UVs."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    thickness = 0.045

    # Wing profile grid: rows (u: 0 root -> 1 outer edge), cols (v: 0 bottom -> 1 top)
    nu, nv = 6, 7
    grid_front = []
    grid_back = []
    for iu in range(nu):
        u = iu / float(nu - 1)
        row_f, row_b = [], []
        for iv in range(nv):
            v = iv / float(nv - 1)
            if is_upper:
                span = 3.25 * (0.42 + 0.58 * math.sin(v * math.pi * 0.85))
                height = (v - 0.12) * (0.65 + 2.55 * (u ** 0.72))
                curve_y = 0.42 + u * 1.15 + math.sin(u * math.pi) * 0.25
                # Rounded butterfly upper tip
                x_off = u * span * (1.0 - 0.12 * (1.0 - v) ** 2)
                z_off = height * (0.85 + 0.15 * math.sin(u * math.pi * 0.65))
            else:
                span = 2.05 * (0.45 + 0.55 * math.sin(v * math.pi))
                height = (v - 0.78) * (0.55 + 1.48 * (u ** 0.75))
                curve_y = 0.46 + u * 0.92 + math.sin(u * math.pi) * 0.18
                x_off = u * span
                z_off = height

            pos = root + Vector((sgn * x_off, curve_y, z_off))
            row_f.append(bm.verts.new(pos + Vector((0, -thickness * 0.5, 0))))
            row_b.append(bm.verts.new(pos + Vector((0,  thickness * 0.5, 0))))
        grid_front.append(row_f)
        grid_back.append(row_b)

    for iu in range(nu - 1):
        for iv in range(nv - 1):
            u0, u1 = iu / float(nu - 1), (iu + 1) / float(nu - 1)
            v0, v1 = iv / float(nv - 1), (iv + 1) / float(nv - 1)
            # Front
            ff = bm.faces.new((grid_front[iu][iv], grid_front[iu + 1][iv], grid_front[iu + 1][iv + 1], grid_front[iu][iv + 1]))
            for lp, uv in zip(ff.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                lp[uv_layer].uv = uv
            # Back
            fb = bm.faces.new((grid_back[iu][iv + 1], grid_back[iu + 1][iv + 1], grid_back[iu + 1][iv], grid_back[iu][iv]))
            for lp, uv in zip(fb.loops, [(u0, v1), (u1, v1), (u1, v0), (u0, v0)]):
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


def make_anime_eye_quad(name, loc, sgn, mat_eye):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    # Slightly narrower curved eye patch that hugs the head smoothly (no protruding corners!)
    w, h = 0.19, 0.16
    v0 = bm.verts.new((-w,  0.03, -h * 0.85))
    v1 = bm.verts.new(( w,  0.03, -h * 0.85))
    v2 = bm.verts.new(( w * 0.96, 0.02,  h * 0.82))
    v3 = bm.verts.new((-w * 0.96, 0.02,  h * 0.82))
    f = bm.faces.new((v0, v1, v2, v3))
    uvs = [(0, 0), (1, 0), (1, 1), (0, 1)] if sgn > 0 else [(1, 0), (0, 0), (0, 1), (1, 1)]
    for lp, uv in zip(f.loops, uvs):
        lp[uv_layer].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler((math.radians(-3), math.radians(sgn * -4), math.radians(sgn * 18)), "XYZ")
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_eye)
    return obj


def make_mini_butterfly(name, loc, rot_deg, scale, mat_wing, mat_body):
    objs = []
    # Tiny body
    objs.append(make_sculpted_ellipsoid(
        name + "_Body", loc, (0.04 * scale, 0.14 * scale, 0.04 * scale),
        rot_deg=rot_deg, segs=6, rings=5, mat=mat_body
    ))
    rot_m = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix()
    for sgn in (-1, 1):
        for is_up, dy, dz, sx, sz, tilt in [
            (True,  0.04, 0.08, 0.24, 0.20, 26),
            (False, -0.04, -0.05, 0.16, 0.14, 18),
        ]:
            off = rot_m @ Vector((sgn * sx * 0.55 * scale, dy * scale, dz * scale))
            objs.append(make_sculpted_ellipsoid(
                f"{name}_W_{sgn}_{is_up}",
                tuple(Vector(loc) + off),
                (sx * 0.55 * scale, 0.025 * scale, sz * 0.55 * scale),
                rot_deg=(rot_deg[0] + tilt, rot_deg[1] + sgn * 18, rot_deg[2] + sgn * -22),
                segs=6, rings=5, mat=mat_wing
            ))
    return objs


# ---------------------------------------------------------------------------
# Dreamy Lilac Aura VFX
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


def build_aura_vfx(tex, mat_wing, mat_plum):
    mat_aura = make_aura_material("Mat_LilacAura", tex["aura"], emit_strength=3.0)
    mat_spark = make_solid_material(
        "Mat_FairySpark", (0.94, 0.72, 1.0), roughness=0.15,
        emit_color=(0.94, 0.68, 1.0), emit_strength=4.2
    )
    parts = [
        make_ground_aura_ring("AuraVFX_RingInner", 2.15, 2.75, 0.04, mat_aura),
        make_ground_aura_ring("AuraVFX_RingOuter", 3.25, 3.70, 0.06, mat_aura),
    ]
    # 5 glowing floating mini butterflies around the lynx
    bf_spots = [
        ((-2.6, -1.2, 3.4), (18, 22, -25), 1.35),
        (( 2.9, -0.8, 3.8), (12, -24, 20), 1.50),
        ((-2.2,  1.6, 2.2), (24, 14, -40), 1.15),
        (( 2.4,  2.2, 2.7), (15, -18, 32), 1.25),
        (( 0.8,  2.6, 4.3), (10, 12, 15), 1.10),
    ]
    for idx, (loc, rot, sc) in enumerate(bf_spots):
        parts.extend(make_mini_butterfly(f"AuraVFX_Butterfly_{idx}", loc, rot, sc, mat_wing, mat_plum))

    rng = random.Random(321)
    for i in range(26):
        ang = rng.uniform(0, math.pi * 2.0)
        dist = rng.uniform(2.0, 4.8)
        ez = rng.uniform(0.45, 4.8)
        ex, ey = math.cos(ang) * dist, math.sin(ang) * dist * 0.82
        if ey < -1.4 and abs(ex) < 1.2 and 1.8 < ez < 3.6:
            ey -= 1.0
        sz = rng.uniform(0.036, 0.072)
        parts.append(make_sculpted_ellipsoid(
            f"AuraVFX_Spark_{i}", (ex, ey, ez), (sz, sz * 0.8, sz * 1.4),
            segs=6, rings=5, mat=mat_spark
        ))
    return parts


# ---------------------------------------------------------------------------
# Main Build
# ---------------------------------------------------------------------------
def build_lunar_butterfly_lynx():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tex = generate_textures()

    mat_white = make_solid_material("Mat_SnowWhiteFur", (0.94, 0.91, 0.96), roughness=0.78)
    mat_lavender = make_solid_material("Mat_LavenderFur", (0.48, 0.40, 0.60), roughness=0.76)
    mat_plum = make_solid_material("Mat_DarkPlum", (0.28, 0.20, 0.38), roughness=0.68)
    mat_bow = make_solid_material("Mat_PastelLilacBow", (0.68, 0.52, 0.88), roughness=0.45)
    mat_ear_pink = make_solid_material("Mat_InnerEarPink", (0.92, 0.72, 0.80), roughness=0.75)
    mat_fur_tabby = make_textured_material("Mat_TabbyFur", tex["fur_tabby"], roughness=0.78)
    mat_wing = make_textured_material(
        "Mat_ButterflyWing", tex["wing"], em_img=tex["wing_em"],
        emit_strength=1.85, roughness=0.28
    )
    mat_eye = make_textured_material(
        "Mat_AnimeVioletEye", tex["eye"], em_img=tex["eye"],
        emit_strength=1.35, roughness=0.14
    )

    parts = []

    # ---- GRACEFUL SCULPTED FELINE TORSO (facing -Y -> -Z in Roblox) ----
    torso_rings = [
        (Vector((0.0, -1.35, 2.04)), 0.66, 0.66),
        (Vector((0.0, -0.72, 2.08)), 0.80, 0.76),
        (Vector((0.0,  0.18, 1.98)), 0.68, 0.66),
        (Vector((0.0,  1.05, 2.02)), 0.74, 0.72),
        (Vector((0.0,  1.62, 1.96)), 0.56, 0.54),
    ]
    parts.append(make_organic_loft("Torso_Lynx", torso_rings, sides=14, mat=mat_fur_tabby, uv_scale=0.44))

    # ---- 4 SLENDER FLUFFY CAT LEGS + SNOWY WHITE PAWS ----
    leg_defs = [
        ("FL", -1, True,  -0.66, -0.78, -0.70, -0.92),
        ("FR",  1, True,   0.66, -0.78,  0.70, -0.92),
        ("RL", -1, False, -0.62,  1.12, -0.68,  1.24),
        ("RR",  1, False,  0.62,  1.12,  0.68,  1.24),
    ]
    for lname, sgn, is_front, hx, hy, px, py in leg_defs:
        if is_front:
            rings = [
                (Vector((hx, hy, 1.88)), 0.36, 0.38),
                (Vector((px, py + 0.06, 1.24)), 0.31, 0.33),
                (Vector((px, py, 0.68)), 0.28, 0.30),
                (Vector((px, py - 0.04, 0.26)), 0.32, 0.34),
            ]
        else:
            rings = [
                (Vector((hx, hy, 1.86)), 0.40, 0.46),
                (Vector((hx + sgn * 0.04, hy + 0.28, 1.22)), 0.32, 0.36),
                (Vector((px, py + 0.14, 0.68)), 0.26, 0.30),
                (Vector((px, py - 0.02, 0.26)), 0.30, 0.32),
            ]
        parts.append(make_organic_loft(f"Leg_{lname}", rings, sides=10, mat=mat_fur_tabby, uv_scale=0.52))
        # Cute snowy white ankle puff & rounded paw grounded on Z=0
        parts.append(make_sculpted_ellipsoid(
            f"Paw_{lname}", (px, py - 0.12, 0.22), (0.34, 0.40, 0.24),
            segs=10, rings=7, mat=mat_white, flatten_bottom=0.18
        ))
        for ti, tx in enumerate((-0.16, 0.0, 0.16)):
            parts.append(make_sculpted_ellipsoid(
                f"Toe_{lname}_{ti}", (px + tx, py - 0.38, 0.14), (0.10, 0.14, 0.12),
                segs=7, rings=5, mat=mat_white, flatten_bottom=0.22
            ))

    # ---- LUSH LAYERED CHEST RUFF (snowy white + lavender underlayer) ----
    for i, (ang_deg, z, rx, ln, mat_t) in enumerate([
        (0,   2.18, 0.0,  1.15, mat_white),
        (-28, 2.22, -0.34, 1.08, mat_white),
        ( 28, 2.22,  0.34, 1.08, mat_white),
        (-52, 2.34, -0.58, 0.96, mat_white),
        ( 52, 2.34,  0.58, 0.96, mat_white),
        (-18, 2.48, -0.26, 0.90, mat_lavender),
        ( 18, 2.48,  0.26, 0.90, mat_lavender),
        (-42, 2.52, -0.54, 0.85, mat_lavender),
        ( 42, 2.52,  0.54, 0.85, mat_lavender),
    ]):
        ang = math.radians(ang_deg)
        dir_v = Vector((math.sin(ang) * 0.48, -0.38, -1.0))
        parts.append(make_fur_tuft(
            f"ChestRuff_{i}", 0.25, 0.20, ln, 6,
            (rx, -1.24, z), dir_v, mat=mat_t, curve_vec=Vector((0, -0.10, -0.06))
        ))

    # ---- CUTE LILAC RIBBON BOWTIE + MINI BUTTERFLY CHARM ----
    parts.append(make_sculpted_ellipsoid(
        "Bow_Knot", (0.0, -1.62, 2.48), (0.10, 0.09, 0.10), segs=8, rings=6, mat=mat_bow
    ))
    for sgn in (-1, 1):
        parts.append(make_sculpted_ellipsoid(
            f"Bow_Loop_{sgn}", (sgn * 0.22, -1.60, 2.50), (0.18, 0.08, 0.13),
            rot_deg=(0, sgn * -14, sgn * -10), segs=8, rings=6, mat=mat_bow
        ))
        parts.append(make_fur_tuft(
            f"Bow_Tail_{sgn}", 0.075, 0.04, 0.34, 4,
            (sgn * 0.08, -1.60, 2.42), Vector((sgn * 0.36, -0.12, -1.0)), mat=mat_bow
        ))
    parts.extend(make_mini_butterfly("BowButterfly", (0.0, -1.72, 2.42), (72, 0, 0), 0.72, mat_wing, mat_plum))

    # ---- ADORABLE FLUFFY LYNX HEAD + ANIME VIOLET EYES ----
    head_c = Vector((0.0, -1.28, 3.06))
    parts.append(make_sculpted_ellipsoid(
        "Head_Base", tuple(head_c), (0.76, 0.72, 0.68), segs=14, rings=10, mat=mat_white, taper_front=0.14
    ))
    # Cute rounded muzzle
    parts.append(make_sculpted_ellipsoid(
        "Head_Muzzle", (0.0, -1.86, 2.86), (0.31, 0.24, 0.19), segs=10, rings=7, mat=mat_white
    ))
    # Tiny dark triangle nose
    parts.append(make_sculpted_ellipsoid(
        "Head_Nose", (0.0, -2.07, 2.91), (0.075, 0.055, 0.055), segs=7, rings=5, mat=mat_plum
    ))
    # Soft layered lavender bangs / crown hair framing the face nicely
    for bi, (bx, bz, dx, ln) in enumerate([
        (0.0,   3.62,  0.0,  0.56),
        (-0.22, 3.60, -0.14, 0.58),
        ( 0.22, 3.60,  0.14, 0.58),
        (-0.46, 3.52, -0.32, 0.68),
        ( 0.46, 3.52,  0.32, 0.68),
        (-0.62, 3.40, -0.44, 0.62),
        ( 0.62, 3.40,  0.44, 0.62),
    ]):
        parts.append(make_fur_tuft(
            f"HairBang_{bi}", 0.17, 0.11, ln, 5,
            (bx, -1.66, bz), Vector((dx, -0.34, -0.92)), mat=mat_lavender,
            curve_vec=Vector((dx * 0.10, -0.05, -0.08))
        ))

    # Anime half-lidded violet gradient eyes tucked flush on head surface!
    for sgn in (-1, 1):
        parts.append(make_anime_eye_quad(
            f"AnimeEye_{sgn}", (sgn * 0.28, -1.91, 3.07), sgn, mat_eye
        ))
        # Soft fluffy cheek tufts flaring outward!
        for ci, (cz, dvec, ln, m_t) in enumerate([
            (3.04, Vector((sgn * 1.0,  0.14, -0.18)), 0.72, mat_white),
            (2.86, Vector((sgn * 0.96, 0.18, -0.36)), 0.68, mat_white),
            (3.22, Vector((sgn * 0.94, 0.16,  0.04)), 0.62, mat_lavender),
        ]):
            parts.append(make_fur_tuft(
                f"CheekTuft_{sgn}_{ci}", 0.20, 0.16, ln, 5,
                (sgn * 0.62, -1.32, cz), dvec, mat=m_t
            ))

    # Tall pointed LYNX EARS with pink inner ear + snowy white tip tufts!
    for sgn in (-1, 1):
        ear_base = Vector((sgn * 0.48, -1.24, 3.52))
        ear_dir = Vector((sgn * 0.28, -0.04, 1.0))
        parts.append(make_fur_tuft(
            f"EarOuter_{sgn}", 0.28, 0.18, 0.98, 5, tuple(ear_base), ear_dir, mat=mat_lavender, smooth=False
        ))
        parts.append(make_fur_tuft(
            f"EarInner_{sgn}", 0.16, 0.08, 0.72, 4,
            tuple(ear_base + Vector((0, -0.10, 0.06))), ear_dir, mat=mat_ear_pink, smooth=False
        ))
        # Signature snowy white lynx ear tip tuft!
        parts.append(make_fur_tuft(
            f"EarTipTuft_{sgn}", 0.075, 0.075, 0.36, 4,
            tuple(ear_base + ear_dir.normalized() * 0.90),
            Vector((sgn * 0.16, 0.0, 1.0)), mat=mat_white
        ))
    # Cute mini butterfly perched on right ear base
    parts.extend(make_mini_butterfly("EarButterfly", (0.58, -1.58, 3.68), (22, -26, 20), 0.78, mat_wing, mat_plum))

    # ---- MASSIVE GLOWING BUTTERFLY WINGS (Upper + Lower pairs!) ----
    for sgn in (-1, 1):
        side = "L" if sgn < 0 else "R"
        parts.append(make_butterfly_wing(
            f"WingUpper_{side}", Vector((sgn * 0.56, -0.16, 2.38)), sgn, True, mat_wing
        ))
        parts.append(make_butterfly_wing(
            f"WingLower_{side}", Vector((sgn * 0.50,  0.04, 2.02)), sgn, False, mat_wing
        ))

    # ---- SUPER FLUFFY SWEEPING CAT TAIL (with lavender/white stripes & butterfly) ----
    tail_rings = [
        (Vector((0.0,  1.52, 1.98)), 0.32, 0.34),
        (Vector((0.36, 2.28, 1.92)), 0.50, 0.54),
        (Vector((0.92, 2.92, 1.82)), 0.68, 0.72),
        (Vector((1.48, 3.24, 1.62)), 0.64, 0.68),
        (Vector((1.92, 3.12, 1.48)), 0.44, 0.48),
        (Vector((2.16, 2.78, 1.42)), 0.22, 0.24),
    ]
    parts.append(make_organic_loft("Tail_Fluffy", tail_rings, sides=12, mat=mat_fur_tabby, uv_scale=0.45))
    # Fluffy white tip tufts on tail
    for ti, off in enumerate([(0.0, 0.0, 0.0), (0.08, -0.10, 0.14), (-0.06, -0.12, -0.12)]):
        parts.append(make_fur_tuft(
            f"TailTipTuft_{ti}", 0.18, 0.18, 0.56, 5,
            tuple(Vector((2.06, 2.86, 1.44)) + Vector(off)),
            Vector((0.68, -0.58, 0.18)), mat=mat_white
        ))
    # Cute mini butterfly resting on fluffy tail
    parts.extend(make_mini_butterfly("TailButterfly", (1.18, 2.52, 2.38), (18, 24, -18), 0.76, mat_wing, mat_plum))

    # ---- Join CLEAN creature mesh & ground dead-flush at Z = 0.000 ----
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    hero = bpy.context.active_object
    hero.name = "LunarButterflyLynx"

    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    min_z = min(v.co.z for v in hero.data.vertices)
    if abs(min_z) > 1e-4:
        for v in hero.data.vertices:
            v.co.z -= min_z
        hero.data.update()

    tri_count = sum(max(0, len(p.vertices) - 2) for p in hero.data.polygons)
    print(f"[LYNX] Polys={len(hero.data.polygons)} Tris={tri_count} Mats={len(hero.data.materials)} minZ={min(v.co.z for v in hero.data.vertices):.4f}")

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
    aura_parts = build_aura_vfx(tex, mat_wing, mat_plum)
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

    # Stage & render dreamy lavender twilight previews
    setup_stage()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    render_preview(RENDER_HERO, loc=(-6.2, -9.2, 2.85), target=(0.0, 0.2, 2.05), lens=36)
    render_preview(RENDER_SIDE, loc=(7.6, 7.6, 3.6), target=(0.1, 0.6, 2.0), lens=34)


def setup_stage():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("LavenderTwilight")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.12, 0.08, 0.24, 1.0)
        bg.inputs["Strength"].default_value = 0.95

    mat_floor = make_solid_material("Mat_StageFloor", (0.20, 0.16, 0.30), roughness=0.42, metallic=0.12)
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

    add_area("KeySoft", (-5.5, -7.2, 5.8), (0, 0, 2.0), 760, 6.5, (1.0, 0.92, 1.0))
    add_area("RimLilac", (6.5, 5.8, 6.2), (0, 0, 2.0), 680, 7.0, (0.82, 0.56, 1.0))

    glow = bpy.data.lights.new("LilacUnderglow", "POINT")
    glow.energy = 260
    glow.color = (0.85, 0.55, 1.0)
    go = bpy.data.objects.new("LilacUnderglow", glow)
    go.location = (0.0, -0.8, 0.72)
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
    build_lunar_butterfly_lynx()
