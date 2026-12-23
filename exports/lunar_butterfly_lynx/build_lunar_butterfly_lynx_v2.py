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

BLEND_OUT = os.path.join(SCRIPT_DIR, "LunarButterflyLynx_v2.blend")
FBX_CLEAN = os.path.join(SCRIPT_DIR, "LunarButterflyLynx_v2.fbx")
GLB_CLEAN = os.path.join(SCRIPT_DIR, "LunarButterflyLynx_v2.glb")
RENDER_HERO = os.path.join(SCRIPT_DIR, "preview_lynx_v2_hero.png")
RENDER_SIDE = os.path.join(SCRIPT_DIR, "preview_lynx_v2_back_side.png")


# ---------------------------------------------------------------------------
# Texture Generation (clean stylized anime fur, eyes & butterfly wings)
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
    print("[TEX] Generating v2 Lunar Butterfly Lynx textures...")
    res = 512
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    a = np.ones((res, res), dtype=np.float32)

    # 1) Clean horizontal/slanted lavender tabby stripes (NO wavy zig-zag!)
    # White bottom boots (yy < 0.30) fading into clean slanted dusty-lavender bands above
    boot_mask = np.clip((yy - 0.28) / 0.08, 0.0, 1.0)
    slant = yy + (xx - 0.5) * 0.22
    stripe = np.clip((np.sin(slant * math.pi * 2.0 * 4.5) - 0.28) / 0.22, 0.0, 1.0) * boot_mask
    # Soft off-white pearl (0.93, 0.90, 0.95) & dusty plum-lavender (0.42, 0.35, 0.54)
    fr = 0.93 * (1.0 - stripe) + 0.42 * stripe
    fg = 0.90 * (1.0 - stripe) + 0.35 * stripe
    fb = 0.95 * (1.0 - stripe) + 0.54 * stripe
    img_leg = save_rgba_png(np.stack([fr, fg, fb, a], axis=-1), os.path.join(TEX_DIR, "lynx_v2_leg_fur.png"))

    # 2) Body/tail soft white with subtle organic lavender lynx patches
    patch_field = (
        np.sin(xx * math.pi * 4.0 + 0.4) * np.cos(yy * math.pi * 3.0)
        + 0.45 * np.sin((xx + yy) * math.pi * 6.0)
    )
    patch = np.clip((patch_field - 0.35) / 0.25, 0.0, 1.0)
    br = 0.93 * (1.0 - patch) + 0.45 * patch
    bg_c = 0.90 * (1.0 - patch) + 0.38 * patch
    bb = 0.96 * (1.0 - patch) + 0.57 * patch
    img_body = save_rgba_png(np.stack([br, bg_c, bb, a], axis=-1), os.path.join(TEX_DIR, "lynx_v2_body_fur.png"))

    # 3) Sleek glowing stained-glass butterfly wing (crisp dark plum veins + glowing pink-lilac-white cells)
    # u=0 at body root, u=1 at outer edge; v=0 bottom edge, v=1 top edge
    r_d = np.sqrt((xx * 0.95) ** 2 + ((yy - 0.50) * 1.08) ** 2)
    rim = np.clip((r_d - 0.78) / 0.06, 0.0, 1.0)
    # Curved radial veins from root
    ang = np.arctan2((yy - 0.46), np.maximum(xx, 0.03))
    vein1 = np.clip(1.0 - np.abs(np.sin(ang * 6.2)) / 0.11, 0.0, 1.0)
    vein2 = np.clip(1.0 - np.abs(r_d - 0.52) / 0.025, 0.0, 1.0)
    vein3 = np.clip(1.0 - np.abs(r_d - 0.28) / 0.020, 0.0, 1.0)
    dark = np.clip(np.maximum(rim, np.maximum(vein1 * 0.92, np.maximum(vein2 * 0.78, vein3 * 0.65))), 0.0, 1.0)

    # Luminous pastel violet -> white-pink glow center
    glow = np.clip(1.0 - r_d / 0.80, 0.0, 1.0)
    wi_r = 0.68 + 0.32 * (glow ** 0.8)
    wi_g = 0.36 + 0.58 * (glow ** 1.4)
    wi_b = 0.98 + 0.02 * glow
    # Deep plum veins & border
    wr = wi_r * (1.0 - dark) + 0.13 * dark
    wg = wi_g * (1.0 - dark) + 0.07 * dark
    wb = wi_b * (1.0 - dark) + 0.23 * dark
    # Tiny glowing rim speckles
    dots = np.clip(1.0 - np.abs(np.sin(ang * 13.0)) / 0.22, 0.0, 1.0) * np.clip(1.0 - np.abs(r_d - 0.88) / 0.028, 0.0, 1.0)
    wr = np.clip(wr + dots * 0.90, 0.0, 1.0)
    wg = np.clip(wg + dots * 0.76, 0.0, 1.0)
    wb = np.clip(wb + dots * 0.98, 0.0, 1.0)
    img_wing = save_rgba_png(np.stack([wr, wg, wb, a], axis=-1), os.path.join(TEX_DIR, "lynx_v2_wing.png"))
    em_mask = (1.0 - dark * 0.95)
    img_wing_em = save_rgba_png(np.stack([wr * em_mask, wg * em_mask, wb * em_mask, a], axis=-1), os.path.join(TEX_DIR, "lynx_v2_wing_em.png"))

    # 4) Expressive calm/sleepy anime violet eye (WIDE horizontal shape matching reference!)
    # Thick dark upper lash/eyelid (top 38%), deep dark plum upper iris, glowing bright lilac lower iris, tiny sparkle
    ey = yy  # 0 bottom -> 1 top
    # White sclera slivers on far edges
    sclera = np.clip((np.abs(xx - 0.5) - 0.34) / 0.05, 0.0, 1.0)
    # Iris vertical gradient: glowing luminous violet bottom -> rich deep plum top
    ir = 0.80 * (1.0 - ey) + 0.14 * ey
    ig = 0.44 * (1.0 - ey) + 0.05 * ey
    ib = 1.00 * (1.0 - ey) + 0.28 * ey
    # Deep dark pupil band right under top lid
    pup = np.clip(1.0 - np.sqrt(((xx - 0.5) * 1.15) ** 2 + ((yy - 0.48) * 1.35) ** 2) / 0.27, 0.0, 1.0)
    ir *= (1.0 - pup * 0.72)
    ig *= (1.0 - pup * 0.82)
    ib *= (1.0 - pup * 0.45)

    # Blend sclera
    er = ir * (1.0 - sclera) + 0.96 * sclera
    eg = ig * (1.0 - sclera) + 0.93 * sclera
    eb = ib * (1.0 - sclera) + 0.98 * sclera

    # Thick sleepy dark top eyelash lid (matches calm regal look in image!)
    lash = np.clip((ey - 0.66) / 0.05, 0.0, 1.0)
    er = er * (1.0 - lash) + 0.07 * lash
    eg = eg * (1.0 - lash) + 0.04 * lash
    eb = eb * (1.0 - lash) + 0.12 * lash

    # Crisp anime eye sparkle dots
    sp1 = np.clip(1.0 - np.sqrt((xx - 0.32) ** 2 + (yy - 0.50) ** 2) / 0.085, 0.0, 1.0)
    sp2 = np.clip(1.0 - np.sqrt((xx - 0.66) ** 2 + (yy - 0.24) ** 2) / 0.055, 0.0, 1.0)
    sp = np.clip(sp1 + sp2, 0.0, 1.0)
    er = np.clip(er + sp * 0.95, 0.0, 1.0)
    eg = np.clip(eg + sp * 0.92, 0.0, 1.0)
    eb = np.clip(eb + sp * 1.00, 0.0, 1.0)
    img_eye = save_rgba_png(np.stack([er, eg, eb, a], axis=-1), os.path.join(TEX_DIR, "lynx_v2_eye.png"))

    for im in (img_leg, img_body, img_wing, img_wing_em, img_eye):
        im.pack()

    return {
        "leg_fur": img_leg,
        "body_fur": img_body,
        "wing": img_wing,
        "wing_em": img_wing_em,
        "eye": img_eye,
    }


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------
def make_textured_material(name, col_img, em_img=None, emit_strength=0.0, roughness=0.76):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexImage")
    tc.image = col_img
    nt.links.new(tc.outputs["Color"], bsdf.inputs["Base Color"])
    if em_img is not None and emit_strength > 0:
        te = nt.nodes.new("ShaderNodeTexImage")
        te.image = em_img
        nt.links.new(te.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def make_solid_material(name, color, roughness=0.78, emit_color=None, emit_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    if emit_color is not None and emit_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emit_color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


# ---------------------------------------------------------------------------
# Stylized Fluffy Anime Geometry Helpers
# ---------------------------------------------------------------------------
def assign_vertical_uv(obj, z_min=0.0, z_max=2.0, x_scale=0.6):
    """Clean cylindrical/vertical UV so leg boots stay pure white & stripes stay crisp horizontal!"""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_layer = bm.loops.layers.uv.verify()
    dz = max(0.01, z_max - z_min)
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            ang = math.atan2(co.y, co.x)
            u = (ang / (math.pi * 2.0) + 0.5) * x_scale
            v = (co.z - z_min) / dz
            lp[uv_layer].uv = (u, v)
    bm.to_mesh(obj.data)
    bm.free()


def add_box_uv(obj, scale=0.42):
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


def make_beveled_block(name, size, loc, rot_deg=(0, 0, 0), mat=None, bevel_w=0.06, segs=2, uv_scale=0.44):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    if bevel_w > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=segs, affect="EDGES", clamp_overlap=True)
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


def make_feather_tuft(name, width, thick, length, loc, direction, roll_deg=0.0, mat=None, curve_vec=None):
    """Build a plush flat-diamond anime fur feather tuft (matches reference image's layered softness!)."""
    bm = bmesh.new()
    segs = 3
    rings = []
    for s in range(segs):
        t = s / float(segs)
        # Wide plush belly tapering gracefully to a crisp pointed tip
        sc = math.sin((1.0 - t * 0.72) * math.pi * 0.5)
        w = width * (0.95 - t * 0.62)
        th = thick * (1.0 - t * 0.65)
        off = Vector((0, 0, t * length))
        if curve_vec is not None:
            off += curve_vec * (t * t)
        # 4-sided plush diamond cross-section (crisp readable feather silhouette)
        r = []
        for vx, vy in ((w, 0), (0, th), (-w, 0), (0, -th)):
            ca, sa = math.cos(math.radians(roll_deg)), math.sin(math.radians(roll_deg))
            r.append(bm.verts.new((vx * ca - vy * sa + off.x, vx * sa + vy * ca + off.y, off.z)))
        rings.append(r)
    tip = bm.verts.new(Vector((0, 0, length)) + (curve_vec if curve_vec is not None else Vector((0, 0, 0))))
    bm.faces.new(list(reversed(rings[0])))
    for s in range(segs - 1):
        r0, r1 = rings[s], rings[s + 1]
        for i in range(4):
            ni = (i + 1) % 4
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    last = rings[-1]
    for i in range(4):
        ni = (i + 1) % 4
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
        p.use_smooth = False  # crisp stylized feather facets like the reference!
    return obj


def make_sleek_butterfly_wing(name, root: Vector, sgn: int, is_upper: bool, mat):
    """Sleek swept-out pointed anime fairy butterfly wing matching the reference silhouette."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    th = 0.036
    nu, nv = 7, 7
    gf, gb = [], []
    for iu in range(nu):
        u = iu / float(nu - 1)
        rf, rb = [], []
        for iv in range(nv):
            v = iv / float(nv - 1)
            if is_upper:
                # Swept sharply up-and-out with graceful pointed upper tip!
                span = 3.15 * (0.28 + 0.72 * math.sin(v * math.pi * 0.78))
                top_arc = (u ** 0.78) * (1.85 + 1.25 * (v ** 0.9))
                bot_drop = (1.0 - v) * (-0.35 + 0.65 * u)
                x_off = u * span * (0.62 + 0.38 * v)
                z_off = (v - 0.16) * (0.65 + 2.35 * (u ** 0.72)) + 0.25 * (u ** 1.3) * v
                y_off = 0.25 + u * 0.95 + math.sin(u * math.pi) * 0.18
            else:
                # Smaller dainty rounded lower hindwing tucked below upper wing
                span = 1.95 * (0.35 + 0.65 * math.sin(v * math.pi))
                x_off = u * span
                z_off = (v - 0.80) * (0.48 + 1.45 * (u ** 0.72))
                y_off = 0.32 + u * 0.78 + math.sin(u * math.pi) * 0.14
            pos = root + Vector((sgn * x_off, y_off, z_off))
            rf.append(bm.verts.new(pos + Vector((0, -th * 0.5, 0))))
            rb.append(bm.verts.new(pos + Vector((0,  th * 0.5, 0))))
        gf.append(rf)
        gb.append(rb)
    for iu in range(nu - 1):
        for iv in range(nv - 1):
            u0, u1 = iu / float(nu - 1), (iu + 1) / float(nu - 1)
            v0, v1 = iv / float(nv - 1), (iv + 1) / float(nv - 1)
            ff = bm.faces.new((gf[iu][iv], gf[iu + 1][iv], gf[iu + 1][iv + 1], gf[iu][iv + 1]))
            for lp, uv in zip(ff.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                lp[uv_layer].uv = uv
            fb = bm.faces.new((gb[iu][iv + 1], gb[iu + 1][iv + 1], gb[iu + 1][iv], gb[iu][iv]))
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


def make_flat_eye(name, loc, sgn, mat_eye):
    """Flat wide expressive anime cat eye sitting cleanly on the front face plane."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    w, h = 0.25, 0.16
    v0 = bm.verts.new((-w, 0, -h))
    v1 = bm.verts.new(( w, 0, -h))
    v2 = bm.verts.new(( w, 0,  h))
    v3 = bm.verts.new((-w, 0,  h))
    f = bm.faces.new((v0, v1, v2, v3))
    uvs = [(0, 0), (1, 0), (1, 1), (0, 1)] if sgn > 0 else [(1, 0), (0, 0), (0, 1), (1, 1)]
    for lp, uv in zip(f.loops, uvs):
        lp[uv_layer].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_eye)
    return obj


def make_ellipsoid(name, loc, scale, rot_deg=(0, 0, 0), segs=10, rings=7, mat=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    sx, sy, sz = scale
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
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
    return obj


def make_mini_butterfly(name, loc, rot_deg, scale, mat_wing, mat_plum):
    objs = [
        make_ellipsoid(name + "_B", loc, (0.03 * scale, 0.12 * scale, 0.03 * scale), rot_deg, 6, 5, mat_plum)
    ]
    rm = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix()
    for sgn in (-1, 1):
        for is_up, dy, dz, sx, sz, tilt in [
            (True,  0.03, 0.07, 0.25, 0.20, 28),
            (False, -0.04, -0.05, 0.16, 0.13, 18),
        ]:
            off = rm @ Vector((sgn * sx * 0.56 * scale, dy * scale, dz * scale))
            objs.append(make_ellipsoid(
                f"{name}_{sgn}_{is_up}", tuple(Vector(loc) + off),
                (sx * 0.56 * scale, 0.022 * scale, sz * 0.56 * scale),
                (rot_deg[0] + tilt, rot_deg[1] + sgn * 18, rot_deg[2] + sgn * -20),
                6, 5, mat_wing
            ))
    return objs


# ---------------------------------------------------------------------------
# Main Build (faithful to user's reference image!)
# ---------------------------------------------------------------------------
def build_lunar_butterfly_lynx_v2():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tex = generate_textures()

    mat_white = make_solid_material("Mat_SnowWhite", (0.95, 0.92, 0.96), roughness=0.80)
    mat_lavender = make_solid_material("Mat_Lavender", (0.49, 0.41, 0.62), roughness=0.78)
    mat_plum = make_solid_material("Mat_DeepPlum", (0.28, 0.20, 0.40), roughness=0.70)
    mat_ear_pink = make_solid_material("Mat_EarPink", (0.94, 0.72, 0.80), roughness=0.78)
    mat_bow = make_solid_material("Mat_LilacBow", (0.72, 0.54, 0.92), roughness=0.42)
    mat_nose = make_solid_material("Mat_NosePlum", (0.26, 0.16, 0.30), roughness=0.35)
    mat_leg_fur = make_textured_material("Mat_LegTabbyFur", tex["leg_fur"], roughness=0.80)
    mat_body_fur = make_textured_material("Mat_BodyPatchFur", tex["body_fur"], roughness=0.80)
    mat_wing = make_textured_material("Mat_ButterflyWing", tex["wing"], em_img=tex["wing_em"], emit_strength=1.95, roughness=0.26)
    mat_eye = make_textured_material("Mat_AnimeEye", tex["eye"], em_img=tex["eye"], emit_strength=1.15, roughness=0.14)

    parts = []

    # ---- BODY (stylized clean Roblox cat proportions, facing -Y -> -Z in Roblox) ----
    parts.append(make_beveled_block(
        "Torso_Main", (1.42, 2.72, 1.24), (0.0, 0.18, 1.88),
        mat=mat_body_fur, bevel_w=0.16, segs=2, uv_scale=0.36
    ))

    # ---- 4 STURDY CLEAN CAT LEGS (clean stripes on top, snowy white boots on bottom!) ----
    leg_specs = [
        ("FL", -0.44, -0.78),
        ("FR",  0.44, -0.78),
        ("RL", -0.42,  1.12),
        ("RR",  0.42,  1.12),
    ]
    for lname, lx, ly in leg_specs:
        leg = make_beveled_block(
            f"Leg_{lname}", (0.56, 0.62, 1.72), (lx, ly, 0.86),
            mat=mat_leg_fur, bevel_w=0.08, segs=2
        )
        # Force clean vertical UV mapping: 0 = paw (pure white boot!), 1 = shoulder (clean stripes!)
        assign_vertical_uv(leg, z_min=-0.86, z_max=0.86, x_scale=0.55)
        parts.append(leg)
        # Subtle rounded snowy-white paw pad extension with 3 delicate toes
        parts.append(make_beveled_block(
            f"PawFront_{lname}", (0.58, 0.24, 0.28), (lx, ly - 0.34, 0.14),
            mat=mat_white, bevel_w=0.05, segs=2
        ))

    # ---- PLUSH MULTI-LAYERED CHEST MANE (matches reference's wide feathery ruff!) ----
    # Outer broad snowy-white feathery cascade
    white_ruff = [
        (0.0,   2.28, 0.0,  1.32, 0.42),
        (-0.34, 2.34, -0.22, 1.22, 0.38),
        ( 0.34, 2.34,  0.22, 1.22, 0.38),
        (-0.62, 2.46, -0.42, 1.08, 0.35),
        ( 0.62, 2.46,  0.42, 1.08, 0.35),
        (-0.80, 2.66, -0.58, 0.88, 0.32),
        ( 0.80, 2.66,  0.58, 0.88, 0.32),
    ]
    for i, (cx, cz, dx, ln, wd) in enumerate(white_ruff):
        parts.append(make_feather_tuft(
            f"ChestRuffW_{i}", wd, 0.16, ln,
            (cx, -1.06, cz), Vector((dx, -0.34, -1.0)), mat=mat_white,
            curve_vec=Vector((dx * 0.08, -0.06, 0.0))
        ))
    # Upper dusty-lavender inner collar ruff (right around the bowtie!)
    for i, (cx, cz, dx, ln, wd) in enumerate([
        (-0.28, 2.52, -0.20, 0.82, 0.30),
        ( 0.28, 2.52,  0.20, 0.82, 0.30),
        (-0.56, 2.62, -0.38, 0.78, 0.28),
        ( 0.56, 2.62,  0.38, 0.78, 0.28),
        ( 0.0,  2.46,  0.0,  0.80, 0.30),
    ]):
        parts.append(make_feather_tuft(
            f"ChestRuffL_{i}", wd, 0.14, ln,
            (cx, -1.16, cz), Vector((dx, -0.32, -1.0)), mat=mat_lavender
        ))

    # ---- PROMINENT CUTE LILAC RIBBON BOWTIE + BUTTERFLY CHARM ----
    parts.append(make_ellipsoid("BowKnot", (0.0, -1.36, 2.52), (0.11, 0.09, 0.11), mat=mat_bow))
    for sgn in (-1, 1):
        parts.append(make_ellipsoid(
            f"BowLoop_{sgn}", (sgn * 0.26, -1.34, 2.54), (0.21, 0.09, 0.15),
            rot_deg=(0, sgn * -12, sgn * -10), mat=mat_bow
        ))
        parts.append(make_feather_tuft(
            f"BowRibbon_{sgn}", 0.09, 0.03, 0.38,
            (sgn * 0.08, -1.35, 2.44), Vector((sgn * 0.38, -0.10, -1.0)), mat=mat_bow
        ))
    parts.extend(make_mini_butterfly("BowButterfly", (0.0, -1.48, 2.46), (78, 0, 0), 0.92, mat_wing, mat_plum))

    # ---- ADORABLE FLAT STYLIZED ANIME CAT HEAD (NO protruding dog snout!) ----
    # Clean softly-beveled flat-front cube/cushion head matching the Roblox reference aesthetic!
    parts.append(make_beveled_block(
        "Head_Main", (1.42, 1.18, 1.14), (0.0, -1.02, 3.16),
        mat=mat_white, bevel_w=0.14, segs=2
    ))
    # Subtle tiny dark plum nose (NO big snout!)
    parts.append(make_ellipsoid("Head_Nose", (0.0, -1.62, 3.00), (0.072, 0.035, 0.052), mat=mat_nose))
    # Cute delicate cat mouth ticks (`ω` shape)
    for sgn in (-1, 1):
        parts.append(make_beveled_block(
            f"MouthTick_{sgn}", (0.10, 0.025, 0.022),
            (sgn * 0.048, -1.62, 2.91), rot_deg=(0, sgn * -24, 0), mat=mat_nose, bevel_w=0.005, segs=1
        ))

    # ---- CRYSTAL-CLEAR WIDE ANIME VIOLET EYES (completely unobstructed on front face!) ----
    for sgn in (-1, 1):
        parts.append(make_flat_eye(
            f"AnimeEye_{sgn}", (sgn * 0.34, -1.625, 3.14), sgn, mat_eye
        ))

    # ---- DENSE LAYERED LAVENDER ANIME BANGS & TEMPLE HAIR ----
    bang_specs = [
        (0.0,   3.74,  0.0,  0.46, 0.22),
        (-0.22, 3.74, -0.10, 0.48, 0.21),
        ( 0.22, 3.74,  0.10, 0.48, 0.21),
        (-0.44, 3.68, -0.26, 0.56, 0.22),
        ( 0.44, 3.68,  0.26, 0.56, 0.22),
        # Side hair locks framing outside the eyes (keeps eyes 100% open!)
        (-0.68, 3.58, -0.42, 0.72, 0.24),
        ( 0.68, 3.58,  0.42, 0.72, 0.24),
    ]
    for bi, (bx, bz, dx, ln, wd) in enumerate(bang_specs):
        parts.append(make_feather_tuft(
            f"Bang_{bi}", wd, 0.12, ln,
            (bx, -1.56, bz), Vector((dx, -0.22, -1.0)), mat=mat_plum if bi >= 5 else mat_lavender
        ))
    # Fluffy lavender crown tuft behind bangs
    parts.append(make_beveled_block(
        "Head_HairCap", (1.46, 1.12, 0.38), (0.0, -0.98, 3.62),
        mat=mat_lavender, bevel_w=0.10, segs=2
    ))

    # ---- WIDE PLUSH FLARED CHEEK RUFFS (signature fluffy lynx silhouette!) ----
    for sgn in (-1, 1):
        for ci, (cz, dvec, ln, wd, m_t) in enumerate([
            (3.26, Vector((sgn * 1.0,  0.12,  0.08)), 0.74, 0.24, mat_lavender),
            (3.08, Vector((sgn * 1.0,  0.10, -0.06)), 0.88, 0.28, mat_white),
            (2.88, Vector((sgn * 0.96, 0.10, -0.22)), 0.82, 0.26, mat_white),
            (2.70, Vector((sgn * 0.90, 0.12, -0.42)), 0.68, 0.22, mat_white),
        ]):
            parts.append(make_feather_tuft(
                f"CheekRuff_{sgn}_{ci}", wd, 0.14, ln,
                (sgn * 0.62, -1.08, cz), dvec, mat=m_t
            ))

    # ---- TALL WIDE LYNX EARS + PEACH-PINK INNER + WHITE TIP TUFTS ----
    for sgn in (-1, 1):
        eb = Vector((sgn * 0.46, -0.98, 3.66))
        edir = Vector((sgn * 0.24, -0.02, 1.0))
        parts.append(make_feather_tuft(f"EarOuter_{sgn}", 0.36, 0.16, 1.08, tuple(eb), edir, mat=mat_plum))
        parts.append(make_feather_tuft(
            f"EarInner_{sgn}", 0.24, 0.10, 0.82, tuple(eb + Vector((0, -0.08, 0.04))), edir, mat=mat_ear_pink
        ))
        parts.append(make_feather_tuft(
            f"EarWhiteTuft_{sgn}", 0.085, 0.065, 0.38,
            tuple(eb + edir.normalized() * 0.98), Vector((sgn * 0.18, 0.0, 1.0)), mat=mat_white
        ))
    # Cute butterflies perched near the ears (matches reference!)
    parts.extend(make_mini_butterfly("EarButterflyR", (0.56, -1.48, 3.68), (18, -24, 18), 0.95, mat_wing, mat_plum))
    parts.extend(make_mini_butterfly("EarButterflyL", (-0.58, -1.46, 3.62), (20, 26, -18), 0.72, mat_wing, mat_plum))

    # ---- SLEEK GLOWING STAINED-GLASS BUTTERFLY WINGS (Upper + Lower pairs!) ----
    for sgn in (-1, 1):
        side = "L" if sgn < 0 else "R"
        parts.append(make_sleek_butterfly_wing(
            f"WingUpper_{side}", Vector((sgn * 0.62, -0.08, 2.38)), sgn, True, mat_wing
        ))
        parts.append(make_sleek_butterfly_wing(
            f"WingLower_{side}", Vector((sgn * 0.54,  0.14, 1.98)), sgn, False, mat_wing
        ))

    # ---- HUGE PLUSH FEATHERY SWEEPING PLUME TAIL ----
    tail_base = Vector((0.0, 1.48, 1.88))
    tail_feathers = [
        (Vector((0.0,  1.46, 1.88)), Vector((0.36, 0.90, 0.25)), 1.55, 0.54, mat_plum),
        (Vector((0.28, 1.88, 1.92)), Vector((0.52, 0.82, 0.38)), 1.65, 0.58, mat_lavender),
        (Vector((0.62, 2.32, 1.96)), Vector((0.58, 0.72, 0.44)), 1.75, 0.62, mat_white),
        (Vector((0.96, 2.68, 1.98)), Vector((0.64, 0.60, 0.32)), 1.55, 0.54, mat_white),
        (Vector((0.82, 2.52, 1.78)), Vector((0.68, 0.62, 0.14)), 1.45, 0.48, mat_lavender),
        (Vector((1.22, 2.86, 1.90)), Vector((0.72, 0.48, 0.24)), 1.32, 0.46, mat_white),
    ]
    for ti, (tloc, tdir, tlen, twd, tmat) in enumerate(tail_feathers):
        parts.append(make_feather_tuft(f"TailPlume_{ti}", twd, 0.34, tlen, tuple(tloc), tdir, mat=tmat))
    # Cute butterfly resting on the fluffy tail!
    parts.extend(make_mini_butterfly("TailButterfly", (0.94, 2.26, 2.36), (16, 24, -18), 0.92, mat_wing, mat_plum))

    # ---- Join CLEAN creature mesh & ground dead-flush at Z = 0.000 ----
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    hero = bpy.context.active_object
    hero.name = "LunarButterflyLynx_v2"

    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    min_z = min(v.co.z for v in hero.data.vertices)
    if abs(min_z) > 1e-4:
        for v in hero.data.vertices:
            v.co.z -= min_z
        hero.data.update()

    tri_count = sum(max(0, len(p.vertices) - 2) for p in hero.data.polygons)
    print(f"[LYNX v2] Polys={len(hero.data.polygons)} Tris={tri_count} Mats={len(hero.data.materials)} minZ={min(v.co.z for v in hero.data.vertices):.4f}")

    # Export clean FBX & GLB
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
    print(f"[EXPORT] v2 Clean FBX ({os.path.getsize(FBX_CLEAN)} B) + GLB ({os.path.getsize(GLB_CLEAN)} B)")

    # Stage & render dreamy sakura-lavender twilight previews
    setup_stage()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    render_preview(RENDER_HERO, loc=(-5.8, -8.8, 2.75), target=(0.0, 0.2, 2.15), lens=38)
    render_preview(RENDER_SIDE, loc=(7.6, 7.6, 3.6), target=(0.1, 0.6, 2.0), lens=34)


def setup_stage():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("DreamyLavender")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.18, 0.13, 0.34, 1.0)
        bg.inputs["Strength"].default_value = 1.05

    mat_floor = make_solid_material("Mat_StageFloor", (0.28, 0.22, 0.40), roughness=0.35)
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

    add_area("KeySoft", (-5.5, -7.2, 5.8), (0, 0, 2.0), 820, 6.5, (1.0, 0.94, 1.0))
    add_area("RimLilac", (6.5, 5.8, 6.2), (0, 0, 2.0), 700, 7.0, (0.85, 0.62, 1.0))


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
    build_lunar_butterfly_lynx_v2()
