import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
import numpy as np

# ---------------------------------------------------------------------------
# Output paths
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

BLEND_OUT = os.path.join(SCRIPT_DIR, "MagmaLionDragon.blend")
FBX_OUT = os.path.join(SCRIPT_DIR, "MagmaLionDragon.fbx")
GLB_OUT = os.path.join(SCRIPT_DIR, "MagmaLionDragon.glb")
RENDER_HERO = os.path.join(SCRIPT_DIR, "preview_hero.png")
RENDER_SIDE = os.path.join(SCRIPT_DIR, "preview_back_side.png")

# ---------------------------------------------------------------------------
# Procedural Texture Generation (numpy -> PNG via bpy.data.images)
# ---------------------------------------------------------------------------
def save_rgba_png(arr_rgba: np.ndarray, filepath: str):
    """arr_rgba: (H, W, 4) float32 in [0, 1]."""
    h, w, _ = arr_rgba.shape
    img = bpy.data.images.new(os.path.basename(filepath), width=w, height=h, alpha=True)
    img.pixels.foreach_set(arr_rgba.astype(np.float32).ravel())
    img.filepath_raw = filepath
    img.file_format = "PNG"
    img.save()
    return img


def voronoi_edge_field(res: int, num_pts: int, seed: int, wrap: bool = True):
    """Compute tileable Voronoi edge distance (F2 - F1) and cell id."""
    rng = np.random.default_rng(seed)
    pts = rng.random((num_pts, 2), dtype=np.float32)
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)

    # Distance to all seed points (tileable)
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
        mask1 = dist < d1
        d2 = np.where(mask1, d1, np.minimum(d2, dist))
        d1 = np.where(mask1, dist, d1)
        cell_id = np.where(mask1, i, cell_id)

    edge = d2 - d1
    return edge, cell_id


def generate_textures():
    print("[TEX] Generating stylized magma/obsidian/lava/gold textures...")
    res = 512

    # 1) Obsidian rock with glowing cracked magma veins (tileable, rich dark basalt + deep fiery crimson/orange)
    edge, cid = voronoi_edge_field(res, 38, seed=42, wrap=True)
    rng = np.random.default_rng(7)
    cell_tone = rng.uniform(0.60, 1.30, size=38).astype(np.float32)[cid]
    micro_noise = rng.uniform(0.86, 1.14, size=(res, res)).astype(np.float32)

    # Dark volcanic obsidian rock base
    base_r = np.clip(0.055 * cell_tone * micro_noise, 0.02, 0.12)
    base_g = np.clip(0.024 * cell_tone * micro_noise, 0.01, 0.055)
    base_b = np.clip(0.022 * cell_tone * micro_noise, 0.01, 0.055)

    # Deep fiery crimson glow halo + sharp orange molten core
    crack_halo = np.clip(1.0 - edge / 0.030, 0.0, 1.0) ** 2.6
    crack_core = np.clip(1.0 - edge / 0.010, 0.0, 1.0) ** 1.5

    r = np.clip(base_r + crack_halo * 0.88 + crack_core * 0.35, 0.0, 1.0)
    g = np.clip(base_g + crack_halo * 0.08 + crack_core * 0.38, 0.0, 1.0)
    b = np.clip(base_b + crack_halo * 0.005 + crack_core * 0.03, 0.0, 1.0)
    a = np.ones((res, res), dtype=np.float32)

    magma_col_path = os.path.join(TEX_DIR, "magma_obsidian_color.png")
    img_magma_col = save_rgba_png(np.stack([r, g, b, a], axis=-1), magma_col_path)

    # Emissive map for obsidian cracks
    em_r = np.clip(crack_halo * 0.95 + crack_core * 0.45, 0.0, 1.0)
    em_g = np.clip(crack_halo * 0.07 + crack_core * 0.42, 0.0, 1.0)
    em_b = np.clip(crack_core * 0.03, 0.0, 1.0)
    magma_em_path = os.path.join(TEX_DIR, "magma_obsidian_emit.png")
    img_magma_em = save_rgba_png(np.stack([em_r, em_g, em_b, a], axis=-1), magma_em_path)

    # 2) Glowing lava wing membrane (deep scorched crimson edges -> fiery red veins -> orange hot center)
    edge_w, cid_w = voronoi_edge_field(res, 54, seed=108, wrap=True)
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    glow_band = np.clip(1.0 - np.abs(yy - 0.58) * 1.45, 0.08, 1.0)
    veins = np.clip(1.0 - edge_w / 0.028, 0.0, 1.0) ** 2.0
    hot_core = np.clip(1.0 - edge_w / 0.011, 0.0, 1.0) ** 1.6
    hot = np.clip(glow_band * 0.42 + veins * 0.62 + hot_core * 0.45, 0.0, 1.0)
    noise_w = rng.uniform(0.90, 1.10, size=(res, res)).astype(np.float32)

    wr = np.clip((0.10 + 0.90 * (hot ** 1.15)) * noise_w, 0.0, 1.0)
    wg = np.clip((0.008 + 0.42 * (hot ** 3.1)) * noise_w, 0.0, 1.0)
    wb = np.clip((0.005 + 0.04 * (hot ** 5.0)) * noise_w, 0.0, 1.0)
    scorch = np.clip((edge_w - 0.025) / 0.055, 0.0, 1.0) * (1.0 - glow_band * 0.45)
    wr = wr * (1.0 - scorch * 0.78)
    wg = wg * (1.0 - scorch * 0.90)
    wb = wb * (1.0 - scorch * 0.90)

    wing_col_path = os.path.join(TEX_DIR, "lava_wing_color.png")
    img_wing_col = save_rgba_png(np.stack([wr, wg, wb, a], axis=-1), wing_col_path)

    # 3) Stylized Gold / Amber gradient for mane, claws, spikes, armor
    gy = np.linspace(0.0, 1.0, res, dtype=np.float32)[:, None]
    gx = np.linspace(0.0, 1.0, res, dtype=np.float32)[None, :]
    sheen = 0.94 + 0.06 * np.sin(gx * math.pi * 6.0)
    gr = np.clip((0.88 + 0.12 * gy) * sheen, 0.0, 1.0)
    gg = np.clip((0.50 + 0.30 * gy) * sheen, 0.0, 1.0)
    gb = np.clip((0.06 + 0.14 * gy) * sheen, 0.0, 1.0)
    gold_col_path = os.path.join(TEX_DIR, "stylized_gold_color.png")
    img_gold_col = save_rgba_png(np.stack([gr, gg, gb, a], axis=-1), gold_col_path)

    # Pack images into .blend
    for im in (img_magma_col, img_magma_em, img_wing_col, img_gold_col):
        im.pack()

    return {
        "magma_col": img_magma_col,
        "magma_em": img_magma_em,
        "wing_col": img_wing_col,
        "gold_col": img_gold_col,
    }


# ---------------------------------------------------------------------------
# Material helpers
# ---------------------------------------------------------------------------
def make_textured_material(name: str, color_img, emit_img=None, emit_strength=0.0,
                           roughness=0.55, metallic=0.05, uv_scale=(1.0, 1.0)):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
    nt.links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

    tex_col = nt.nodes.new("ShaderNodeTexImage")
    tex_col.image = color_img
    nt.links.new(mapping.outputs["Vector"], tex_col.inputs["Vector"])
    nt.links.new(tex_col.outputs["Color"], bsdf.inputs["Base Color"])

    if emit_img is not None and emit_strength > 0:
        tex_em = nt.nodes.new("ShaderNodeTexImage")
        tex_em.image = emit_img
        nt.links.new(mapping.outputs["Vector"], tex_em.inputs["Vector"])
        nt.links.new(tex_em.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    elif emit_strength > 0:
        nt.links.new(tex_col.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_strength

    return mat


def make_solid_material(name: str, color, roughness=0.45, metallic=0.1,
                        emit_color=None, emit_strength=0.0):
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
# BMesh building helpers (clean stylized Roblox bevels + UVs)
# ---------------------------------------------------------------------------
def add_box_uv(obj: bpy.types.Object, scale: float = 0.55):
    """Assign clean box-projected UVs directly in bmesh (works headless)."""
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


def make_beveled_box(name: str, size: tuple, loc: tuple, rot_deg=(0, 0, 0),
                     mat=None, bevel_width=0.04, segments=1, uv_scale=0.55,
                     taper_top=1.0, taper_bottom=1.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        t = taper_top if v.co.z > 0 else taper_bottom
        v.co.x *= sx * t
        v.co.y *= sy * t
        v.co.z *= sz
    if bevel_width > 0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel_width,
            segments=segments,
            affect="EDGES",
            clamp_overlap=True,
        )
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    bpy.context.collection.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    add_box_uv(obj, uv_scale)
    return obj


def make_spike(name: str, base_rx: float, base_ry: float, length: float,
               sides: int, loc: tuple, direction: Vector, roll_deg=0.0, mat=None,
               curve_vec: Vector = None):
    """Create a crisp faceted golden mane spike / claw / dorsal fin pointing along direction."""
    bm = bmesh.new()
    ring_verts = []
    segs = 3 if curve_vec is not None else 1

    for s in range(segs):
        t = s / float(segs)
        scale = (1.0 - t * 0.75)
        offset = Vector((0, 0, t * length))
        if curve_vec is not None:
            offset += curve_vec * (t * t)
        ring = []
        for i in range(sides):
            ang = (i / float(sides)) * math.pi * 2.0 + math.radians(roll_deg)
            vx = math.cos(ang) * base_rx * scale + offset.x
            vy = math.sin(ang) * base_ry * scale + offset.y
            vz = offset.z
            ring.append(bm.verts.new((vx, vy, vz)))
        ring_verts.append(ring)

    tip_pos = Vector((0, 0, length))
    if curve_vec is not None:
        tip_pos += curve_vec
    tip = bm.verts.new(tip_pos)

    # Base cap
    bm.faces.new(list(reversed(ring_verts[0])))

    # Side quads
    for s in range(segs - 1):
        r0 = ring_verts[s]
        r1 = ring_verts[s + 1]
        for i in range(sides):
            ni = (i + 1) % sides
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    # Tip tris
    last = ring_verts[-1]
    for i in range(sides):
        ni = (i + 1) % sides
        bm.faces.new((last[i], last[ni], tip))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    d = direction.normalized()
    quat = Vector((0, 0, 1)).rotation_difference(d)
    obj.rotation_euler = quat.to_euler()
    bpy.context.collection.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    add_box_uv(obj, 0.7)
    return obj


def make_curved_horn(name: str, points: list, radii: list, sides: int,
                     mat_base, mat_tip=None, split_ratio=0.55):
    """Build a multi-segment sweeping dragon/lion horn along 3D control points."""
    bm = bmesh.new()
    rings = []
    n = len(points)
    for i, (pt, rad) in enumerate(zip(points, radii)):
        p = Vector(pt)
        if i == 0:
            tangent = (Vector(points[1]) - p).normalized()
        elif i == n - 1:
            tangent = (p - Vector(points[i - 1])).normalized()
        else:
            tangent = (Vector(points[i + 1]) - Vector(points[i - 1])).normalized()
        ref = Vector((0, 0, 1)) if abs(tangent.z) < 0.9 else Vector((1, 0, 0))
        u = tangent.cross(ref).normalized()
        v = tangent.cross(u).normalized()
        ring = []
        for s in range(sides):
            ang = (s / float(sides)) * math.pi * 2.0 + math.pi * 0.25
            co = p + (u * math.cos(ang) + v * math.sin(ang)) * rad
            ring.append(bm.verts.new(co))
        rings.append(ring)

    bm.faces.new(list(reversed(rings[0])))
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        mat_idx = 1 if (mat_tip is not None and (i / max(1, n - 2)) >= split_ratio) else 0
        for s in range(sides):
            ns = (s + 1) % sides
            f = bm.faces.new((r0[s], r0[ns], r1[ns], r1[s]))
            f.material_index = mat_idx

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
    add_box_uv(obj, 0.7)
    return obj


def make_wing_membrane(name: str, bone_pts: list, scallop_depth: float, mat):
    """Build a slightly double-sided thin curved fiery membrane between wing bone ribs."""
    bm = bmesh.new()
    # bone_pts: list of lists of Vector points (from root/shoulder to tip for each finger)
    # Build quad grid between adjacent fingers with scalloped trailing edge
    thickness = 0.045
    uv_layer = bm.loops.layers.uv.verify()

    for f_idx in range(len(bone_pts) - 1):
        a_pts = bone_pts[f_idx]
        b_pts = bone_pts[f_idx + 1]
        m = min(len(a_pts), len(b_pts))
        # Also create midpoint scallop curve between the two finger tips
        for seg in range(m - 1):
            t0 = seg / float(m - 1)
            t1 = (seg + 1) / float(m - 1)
            p00 = a_pts[seg]
            p01 = a_pts[seg + 1]
            p10 = b_pts[seg]
            p11 = b_pts[seg + 1]
            # Subtle inward scallop curve on the last segment
            mid0 = (p00 + p10) * 0.5
            mid1 = (p01 + p11) * 0.5
            if seg == m - 2:
                pull_dir = (a_pts[0] - mid1).normalized()
                mid1 = mid1 + pull_dir * scallop_depth

            # Build front and back faces for solid thin membrane (so Roblox single-sided rendering sees both sides!)
            for sign in (1.0, -1.0):
                nrm = (p01 - p00).cross(p10 - p00)
                if nrm.length < 1e-6:
                    nrm = Vector((0, 1, 0))
                nrm.normalize()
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
                else:
                    f1 = bm.faces.new((v01, vm1, vm0, v00))
                    f2 = bm.faces.new((vm1, v11, v10, vm0))

                uvs1 = [(u0, t0), (um, t0), (um, t1), (u0, t1)]
                uvs2 = [(um, t0), (u1, t0), (u1, t1), (um, t1)]
                if sign < 0:
                    uvs1 = list(reversed(uvs1))
                    uvs2 = list(reversed(uvs2))
                for loop, uv in zip(f1.loops, uvs1):
                    loop[uv_layer].uv = uv
                for loop, uv in zip(f2.loops, uvs2):
                    loop[uv_layer].uv = uv

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


# ---------------------------------------------------------------------------
# Clear scene
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ---------------------------------------------------------------------------
# Build the Magma Lion Dragon (facing -Y in Blender -> -Z forward in Roblox)
# ---------------------------------------------------------------------------
def build_magma_lion_dragon():
    clear_scene()
    tex = generate_textures()

    mat_magma = make_textured_material(
        "Mat_MagmaObsidian", tex["magma_col"], tex["magma_em"],
        emit_strength=2.6, roughness=0.55, metallic=0.14, uv_scale=(1.0, 1.0)
    )
    mat_gold = make_textured_material(
        "Mat_StylizedGold", tex["gold_col"], emit_img=None,
        emit_strength=0.14, roughness=0.38, metallic=0.36, uv_scale=(1.0, 1.0)
    )
    mat_wing = make_textured_material(
        "Mat_LavaWingMembrane", tex["wing_col"], emit_img=tex["wing_col"],
        emit_strength=1.95, roughness=0.45, metallic=0.0, uv_scale=(1.0, 1.0)
    )
    mat_eye = make_solid_material(
        "Mat_GlowRedEye", (1.0, 0.06, 0.02), roughness=0.15, metallic=0.0,
        emit_color=(1.0, 0.04, 0.01), emit_strength=4.5
    )
    mat_mouth = make_solid_material(
        "Mat_InnerMouth", (0.28, 0.03, 0.04), roughness=0.65, metallic=0.0
    )
    mat_fang = make_solid_material(
        "Mat_IvoryFang", (0.96, 0.93, 0.86), roughness=0.28, metallic=0.05
    )
    mat_obsidian_dark = make_solid_material(
        "Mat_DarkObsidian", (0.045, 0.025, 0.028), roughness=0.48, metallic=0.22
    )

    parts = []

    # ---- TORSO (muscular faceted chest & waist, facing -Y) ----
    # Front chest block (bigger, proud lion chest)
    parts.append(make_beveled_box(
        "Torso_Chest", (2.15, 2.0, 1.75), (0.0, -0.55, 2.35),
        rot_deg=(-8, 0, 0), mat=mat_magma, bevel_width=0.07, segments=1, uv_scale=0.52
    ))
    # Mid torso / ribs
    parts.append(make_beveled_box(
        "Torso_Mid", (1.82, 1.65, 1.48), (0.0, 0.72, 2.24),
        rot_deg=(4, 0, 0), mat=mat_magma, bevel_width=0.06, segments=1, uv_scale=0.54
    ))
    # Hip / rear block
    parts.append(make_beveled_box(
        "Torso_Hip", (1.76, 1.35, 1.42), (0.0, 1.72, 2.20),
        rot_deg=(8, 0, 0), mat=mat_magma, bevel_width=0.06, segments=1, uv_scale=0.54
    ))

    # Golden ribbed belly/chest armor plates (iconic curved gold bands)
    belly_plates = [
        ((1.22, 0.62, 0.30), (0.0, -1.42, 1.78), (38, 0, 0)),
        ((1.34, 0.65, 0.30), (0.0, -1.26, 2.06), (32, 0, 0)),
        ((1.42, 0.68, 0.30), (0.0, -1.02, 2.32), (24, 0, 0)),
        ((1.38, 0.65, 0.28), (0.0, -0.74, 2.52), (16, 0, 0)),
        ((1.16, 0.68, 0.26), (0.0, -1.16, 1.56), (52, 0, 0)),
        ((1.06, 0.72, 0.24), (0.0, -0.68, 1.44), (72, 0, 0)),
    ]
    for idx, (sz, lc, rt) in enumerate(belly_plates):
        parts.append(make_beveled_box(
            f"ChestPlate_{idx}", sz, lc, rot_deg=rt, mat=mat_gold, bevel_width=0.035, segments=1
        ))

    # ---- 4 LEGS + GOLDEN SHIN GUARDS + PAWS + 3 GOLDEN CLAWS ----
    leg_specs = [
        # (name, side_sign, is_front, hip_x, hip_y, paw_x, paw_y)
        ("FL", -1, True,  -1.08, -0.92, -1.18, -1.18),
        ("FR",  1, True,   1.08, -0.92,  1.18, -1.18),
        ("RL", -1, False, -0.94,  1.62, -1.02,  1.72),
        ("RR",  1, False,  0.94,  1.62,  1.02,  1.72),
    ]
    for lname, sgn, is_front, hx, hy, px, py in leg_specs:
        # Upper thigh / shoulder
        upper_z = 1.65 if is_front else 1.62
        upper_w = 0.88 if is_front else 0.84
        upper_d = 0.96 if is_front else 1.02
        tilt_x = -12 if is_front else 10
        parts.append(make_beveled_box(
            f"LegUpper_{lname}", (upper_w, upper_d, 1.38),
            (hx, hy, upper_z), rot_deg=(tilt_x, sgn * -5, 0),
            mat=mat_magma, bevel_width=0.055, uv_scale=0.55
        ))
        # Lower forearm / shin
        parts.append(make_beveled_box(
            f"LegLower_{lname}", (0.76, 0.82, 1.15),
            (px, py, 0.72), rot_deg=(5 if is_front else -4, 0, 0),
            mat=mat_magma, bevel_width=0.05, uv_scale=0.58
        ))
        # Golden shin armor plate on outer front/side edge
        parts.append(make_beveled_box(
            f"ShinGuard_{lname}", (0.34, 0.48, 0.88),
            (px + sgn * 0.28, py + (0.20 if not is_front else -0.18), 0.62),
            rot_deg=(0, sgn * 8, 0), mat=mat_gold, bevel_width=0.03
        ))
        parts.append(make_beveled_box(
            f"ShinGuardLow_{lname}", (0.38, 0.56, 0.34),
            (px + sgn * 0.26, py + (0.22 if not is_front else -0.22), 0.28),
            rot_deg=(0, 0, 0), mat=mat_gold, bevel_width=0.025
        ))
        # Paw base (grounded firmly on Z = 0!)
        parts.append(make_beveled_box(
            f"Paw_{lname}", (0.98, 1.08, 0.46),
            (px, py - 0.16, 0.23), mat=mat_obsidian_dark, bevel_width=0.04
        ))
        # 3 sharp curved golden claws per paw
        for c_i, c_off in enumerate((-0.30, 0.0, 0.30)):
            parts.append(make_spike(
                f"Claw_{lname}_{c_i}", 0.11, 0.14, 0.58, 4,
                (px + c_off, py - 0.62, 0.22),
                Vector((0.0, -0.82, -0.58)),
                roll_deg=45, mat=mat_gold,
                curve_vec=Vector((0.0, 0.08, -0.16))
            ))

    # ---- HEAD & ROARING LION FACE (center at ~ (0, -1.65, 3.65)) ----
    head_c = Vector((0.0, -1.62, 3.68))

    # Skull / cranium
    parts.append(make_beveled_box(
        "Head_Skull", (1.36, 1.32, 1.18), tuple(head_c),
        rot_deg=(-6, 0, 0), mat=mat_gold, bevel_width=0.06
    ))
    # Dark forehead / brow mask band
    parts.append(make_beveled_box(
        "Head_BrowBand", (1.42, 0.68, 0.46),
        (0.0, -2.06, 3.92), rot_deg=(12, 0, 0), mat=mat_obsidian_dark, bevel_width=0.04
    ))
    # Upper snout / muzzle (golden)
    parts.append(make_beveled_box(
        "Head_Snout", (0.92, 0.88, 0.46),
        (0.0, -2.38, 3.55), rot_deg=(-4, 0, 0), mat=mat_gold, bevel_width=0.045
    ))
    # Dark triangular nose tip
    parts.append(make_beveled_box(
        "Head_Nose", (0.34, 0.24, 0.20),
        (0.0, -2.82, 3.66), rot_deg=(18, 0, 0), mat=mat_obsidian_dark, bevel_width=0.03
    ))
    # Open lower jaw (roaring downward!)
    parts.append(make_beveled_box(
        "Head_LowerJaw", (0.76, 0.78, 0.28),
        (0.0, -2.26, 3.04), rot_deg=(28, 0, 0), mat=mat_gold, bevel_width=0.035
    ))
    # Dark crimson inner mouth cavity
    parts.append(make_beveled_box(
        "Head_InnerMouth", (0.64, 0.66, 0.34),
        (0.0, -2.24, 3.30), rot_deg=(14, 0, 0), mat=mat_mouth, bevel_width=0.02
    ))
    # Fangs (upper + lower canines & small incisors)
    for sgn in (-1, 1):
        # Upper large canine
        parts.append(make_spike(
            f"Fang_Upper_{sgn}", 0.065, 0.065, 0.28, 4,
            (sgn * 0.28, -2.62, 3.40), Vector((0, -0.08, -1.0)), mat=mat_fang
        ))
        # Lower large canine
        parts.append(make_spike(
            f"Fang_Lower_{sgn}", 0.055, 0.055, 0.22, 4,
            (sgn * 0.22, -2.48, 3.12), Vector((0, -0.18, 1.0)), mat=mat_fang
        ))
    # Center tiny incisors
    for ix in (-0.11, 0.0, 0.11):
        parts.append(make_spike(
            f"Incisor_{ix:.2f}", 0.032, 0.032, 0.10, 4,
            (ix, -2.68, 3.41), Vector((0, -0.1, -1.0)), mat=mat_fang
        ))

    # Fierce glowing red eyes (pushed forward clearly outside the dark brow band!)
    for sgn in (-1, 1):
        parts.append(make_beveled_box(
            f"EyeGlow_{sgn}", (0.42, 0.18, 0.22),
            (sgn * 0.44, -2.44, 3.84), rot_deg=(-4, sgn * 16, sgn * -16),
            mat=mat_eye, bevel_width=0.03
        ))
        # Aggressive dark brow plate angled sharply above the glowing eye
        parts.append(make_beveled_box(
            f"BrowPlate_{sgn}", (0.52, 0.36, 0.14),
            (sgn * 0.46, -2.32, 4.04), rot_deg=(12, sgn * 22, sgn * -18),
            mat=mat_obsidian_dark, bevel_width=0.02
        ))

    # ---- ICONIC LAYERED GOLDEN SPIKE MANE ----
    # 3 dense overlapping radial rings of crisp faceted golden spikes
    mane_rings = [
        # (center_y, center_z, radius_x, radius_z, count, len_base, base_r, tilt_back)
        (-1.72, 3.42, 0.88, 0.82, 14, 1.15, 0.30, 0.55),
        (-1.26, 3.32, 1.18, 1.14, 16, 1.38, 0.36, 0.72),
        (-0.82, 3.12, 1.36, 1.24, 14, 1.32, 0.38, 0.88),
    ]
    spike_idx = 0
    rng = random.Random(99)
    for r_idx, (cy, cz, rx, rz, count, slen, br, tilt_back) in enumerate(mane_rings):
        for i in range(count):
            ang = (i / float(count)) * math.pi * 2.0 + (r_idx * 0.21)
            # Keep the face front clear (skip nothing around front-center jaw, instead push slightly outward)
            dx = math.cos(ang)
            dz = math.sin(ang)
            loc = (dx * rx, cy, cz + dz * rz)
            # Point outward radially and sweep backward (+Y)
            length = slen * rng.uniform(0.86, 1.16)
            if dz < -0.3:
                # Chest-draping spikes point more downward & slightly forward for dramatic silhouette
                dir_v = Vector((dx * 0.72, -0.05 + r_idx * 0.12, dz * 1.15))
                length *= 1.18
            else:
                dir_v = Vector((dx * 0.95, tilt_back, dz * 0.92))
            parts.append(make_spike(
                f"ManeSpike_{spike_idx}", br * rng.uniform(0.92, 1.12),
                br * 0.76, length, 5, loc, dir_v,
                roll_deg=rng.uniform(0, 45), mat=mat_gold
            ))
            spike_idx += 1

    # Extra lower beard / chest mane cascade spikes filling between front legs
    for i, (cx, cy, cz, dvec, ln) in enumerate([
        (0.0, -1.62, 2.48, Vector((0.0, -0.35, -1.0)), 1.05),
        (-0.46, -1.56, 2.55, Vector((-0.38, -0.32, -1.0)), 0.98),
        (0.46, -1.56, 2.55, Vector((0.38, -0.32, -1.0)), 0.98),
        (-0.84, -1.42, 2.68, Vector((-0.65, -0.22, -0.92)), 0.92),
        (0.84, -1.42, 2.68, Vector((0.65, -0.22, -0.92)), 0.92),
    ]):
        parts.append(make_spike(
            f"ManeChest_{i}", 0.30, 0.24, ln, 5, (cx, cy, cz), dvec, roll_deg=18, mat=mat_gold
        ))

    # ---- SWEEPING SEGMENTED HORNS (2 pairs + crown spikes) ----
    for sgn in (-1, 1):
        # Outer main sweeping horns (dark obsidian base -> gold tip!)
        outer_pts = [
            (sgn * 0.56, -1.65, 4.18),
            (sgn * 0.88, -1.32, 4.62),
            (sgn * 1.18, -0.90, 4.92),
            (sgn * 1.38, -0.52, 5.26),
            (sgn * 1.48, -0.36, 5.62),
        ]
        outer_rad = [0.19, 0.16, 0.13, 0.09, 0.04]
        parts.append(make_curved_horn(
            f"HornOuter_{sgn}", outer_pts, outer_rad, 6, mat_obsidian_dark, mat_gold, split_ratio=0.5
        ))
        # Inner golden crown horns
        inner_pts = [
            (sgn * 0.28, -1.78, 4.22),
            (sgn * 0.42, -1.42, 4.74),
            (sgn * 0.56, -1.08, 5.14),
            (sgn * 0.62, -0.82, 5.52),
        ]
        inner_rad = [0.15, 0.12, 0.09, 0.04]
        parts.append(make_curved_horn(
            f"HornInner_{sgn}", inner_pts, inner_rad, 6, mat_gold
        ))

    # ---- MASSIVE DRAGON WINGS (obsidian bones + glowing fiery lava membrane) ----
    for sgn in (-1, 1):
        side = "L" if sgn < 0 else "R"
        shoulder = Vector((sgn * 0.92, -0.18, 3.05))
        elbow = Vector((sgn * 2.15, 0.55, 3.55))
        wrist = Vector((sgn * 3.15, 0.35, 5.12))

        # Arm bones
        parts.append(make_curved_horn(
            f"WingArm_{side}",
            [shoulder, (shoulder + elbow) * 0.5 + Vector((0, 0, -0.15)), elbow, wrist],
            [0.24, 0.20, 0.19, 0.22], 6, mat_magma
        ))
        # Golden armored wrist knuckle cap + spike
        parts.append(make_beveled_box(
            f"WingWristCap_{side}", (0.48, 0.52, 0.44),
            tuple(wrist + Vector((0, 0, 0.12))), rot_deg=(0, sgn * -24, 0),
            mat=mat_gold, bevel_width=0.04
        ))
        parts.append(make_spike(
            f"WingThumbSpike_{side}", 0.14, 0.14, 0.68, 4,
            tuple(wrist + Vector((sgn * 0.08, -0.12, 0.28))),
            Vector((sgn * 0.22, -0.25, 1.0)), mat=mat_gold
        ))

        # 4 radiating wing fingers (obsidian-magma ribs)
        finger_defs = [
            [wrist, Vector((sgn * 4.55, 0.95, 4.65)), Vector((sgn * 5.65, 1.38, 3.72))],
            [wrist, Vector((sgn * 4.25, 1.12, 3.72)), Vector((sgn * 4.95, 1.48, 2.38))],
            [wrist, Vector((sgn * 3.45, 1.15, 3.12)), Vector((sgn * 3.85, 1.42, 1.85))],
            [elbow, Vector((sgn * 2.38, 1.08, 2.65)), Vector((sgn * 2.48, 1.32, 1.65))],
            [shoulder, Vector((sgn * 1.45, 0.72, 2.35)), Vector((sgn * 1.55, 1.05, 1.92))],
        ]
        for fi, fpts in enumerate(finger_defs):
            parts.append(make_curved_horn(
                f"WingFinger_{side}_{fi}", fpts, [0.11, 0.08, 0.04], 5,
                mat_obsidian_dark, mat_gold, split_ratio=0.72
            ))
            # Sharp golden claw tip on outer fingers
            if fi < 3:
                tip_dir = (fpts[-1] - fpts[-2]).normalized()
                parts.append(make_spike(
                    f"WingTipClaw_{side}_{fi}", 0.075, 0.075, 0.34, 4,
                    tuple(fpts[-1]), tip_dir, mat=mat_gold
                ))

        # Glowing lava wing membrane spanning all fingers
        parts.append(make_wing_membrane(
            f"WingMembrane_{side}", finger_defs, scallop_depth=0.45, mat=mat_wing
        ))

    # ---- DORSAL GOLDEN SPINE SPIKES (along back) ----
    back_spikes = [
        ((0.0, 0.45, 3.04), Vector((0, 0.42, 1.0)), 0.72, 0.20),
        ((0.0, 0.92, 2.98), Vector((0, 0.48, 1.0)), 0.68, 0.19),
        ((0.0, 1.38, 2.92), Vector((0, 0.54, 1.0)), 0.64, 0.18),
        ((0.0, 1.84, 2.86), Vector((0, 0.60, 0.95)), 0.60, 0.17),
        ((0.0, 2.24, 2.74), Vector((0, 0.72, 0.85)), 0.56, 0.16),
    ]
    for si, (sloc, sdir, slen, srad) in enumerate(back_spikes):
        parts.append(make_spike(
            f"BackSpike_{si}", srad, srad * 0.68, slen, 4, sloc, sdir, mat=mat_gold
        ))

    # ---- LONG CURLING DRAGON TAIL + GOLDEN SPIKES ----
    tail_pts = [
        Vector((0.0, 2.25, 2.38)),
        Vector((0.28, 3.02, 2.02)),
        Vector((0.88, 3.55, 1.48)),
        Vector((1.48, 3.68, 0.88)),
        Vector((1.62, 3.12, 0.52)),
        Vector((1.15, 2.46, 0.62)),
        Vector((0.52, 2.18, 0.98)),
        Vector((0.12, 2.32, 1.42)),
    ]
    tail_rad = [0.46, 0.39, 0.33, 0.28, 0.23, 0.19, 0.14, 0.08]
    parts.append(make_curved_horn(
        "Tail_Body", [tuple(p) for p in tail_pts], tail_rad, 6, mat_magma
    ))
    # Tail golden dorsal spikes along the curve
    for ti in range(len(tail_pts) - 1):
        p = (tail_pts[ti] + tail_pts[ti + 1]) * 0.5
        tang = (tail_pts[ti + 1] - tail_pts[ti]).normalized()
        up = Vector((0, 0, 1))
        out_dir = (up + tang * 0.35).normalized()
        parts.append(make_spike(
            f"TailSpike_{ti}", 0.12 * (1.0 - ti * 0.07), 0.08,
            0.44 * (1.0 - ti * 0.06), 4, tuple(p + up * tail_rad[ti] * 0.68),
            out_dir, mat=mat_gold
        ))
    # Tail tip spade spike
    tip_t = (tail_pts[-1] - tail_pts[-2]).normalized()
    parts.append(make_spike(
        "TailTipSpike", 0.16, 0.09, 0.52, 4, tuple(tail_pts[-1]), tip_t, mat=mat_gold
    ))

    # ---- Ensure crisp faceted/stylized shading (Roblox low-poly aesthetic) ----
    for obj in parts:
        bpy.context.view_layer.objects.active = obj
        for poly in obj.data.polygons:
            poly.use_smooth = False

    # ---- Join into single Roblox-ready MeshPart (under 10k tris!) ----
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    hero = bpy.context.active_object
    hero.name = "MagmaLionDragon"

    # Center origin cleanly so bottom of paws rests dead-flush on Z = 0.000
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    min_z = min(v.co.z for v in hero.data.vertices)
    if abs(min_z) > 1e-4:
        for v in hero.data.vertices:
            v.co.z -= min_z
        hero.data.update()

    tri_count = sum(max(0, len(p.vertices) - 2) for p in hero.data.polygons)
    print(f"[MODEL] MagmaLionDragon built! Polys={len(hero.data.polygons)} Tris={tri_count} Mats={len(hero.data.materials)}")
    bb = [Vector(c) for c in hero.bound_box]
    dims = (
        max(v.x for v in bb) - min(v.x for v in bb),
        max(v.y for v in bb) - min(v.y for v in bb),
        max(v.z for v in bb) - min(v.z for v in bb),
    )
    print(f"[BOUNDS] Size X={dims[0]:.2f} Y={dims[1]:.2f} Z={dims[2]:.2f} | minZ={min(v.z for v in bb):.3f}")

    # ---- Export .fbx & .glb (BEFORE adding stage/lights/cameras!) ----
    bpy.ops.object.select_all(action="DESELECT")
    hero.select_set(True)
    bpy.context.view_layer.objects.active = hero

    bpy.ops.export_scene.fbx(
        filepath=FBX_OUT,
        use_selection=True,
        axis_forward="-Z",
        axis_up="Y",
        path_mode="COPY",
        embed_textures=True,
        mesh_smooth_type="FACE",
        add_leaf_bones=False,
    )
    print(f"[EXPORT] FBX -> {FBX_OUT} ({os.path.getsize(FBX_OUT)} bytes)")

    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_materials="EXPORT",
    )
    print(f"[EXPORT] GLB -> {GLB_OUT} ({os.path.getsize(GLB_OUT)} bytes)")

    # Save clean .blend with hero asset + studio lighting stage
    setup_render_stage(hero)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print(f"[EXPORT] BLEND -> {BLEND_OUT}")

    # Render hero 3/4 view (full wings + horns framed cleanly!) and rear/side 3/4 view
    render_preview(RENDER_HERO, loc=(-8.6, -12.6, 4.1), target=(0.0, 0.2, 2.55), lens=34)
    render_preview(RENDER_SIDE, loc=(9.6, 8.8, 4.6), target=(0.0, 0.6, 2.45), lens=32)


def setup_render_stage(hero):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"

    # Dark moody night sky background
    world = bpy.data.worlds.new("NightVolcanic")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.015, 0.02, 0.055, 1.0)
        bg.inputs["Strength"].default_value = 0.9

    # Stone pedestal floor
    mat_floor = make_solid_material("Mat_StageFloor", (0.08, 0.08, 0.11), roughness=0.78, metallic=0.1)
    floor = make_beveled_box("Stage_Floor", (24.0, 24.0, 0.5), (0.0, 0.0, -0.25), mat=mat_floor, bevel_width=0.05)

    # Key light (warm sunset gold from front-left)
    key = bpy.data.lights.new("KeyLight", "AREA")
    key.energy = 850
    key.size = 6.0
    key.color = (1.0, 0.78, 0.48)
    key_obj = bpy.data.objects.new("KeyLight", key)
    key_obj.location = (-6.5, -7.5, 6.8)
    key_obj.rotation_euler = (Vector((0, 0, 2.5)) - key_obj.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(key_obj)

    # Cool blue-moon rim light from behind-right (contrasts magma!)
    rim = bpy.data.lights.new("RimLight", "AREA")
    rim.energy = 620
    rim.size = 7.0
    rim.color = (0.55, 0.72, 1.0)
    rim_obj = bpy.data.objects.new("RimLight", rim)
    rim_obj.location = (6.8, 6.2, 7.2)
    rim_obj.rotation_euler = (Vector((0, 0, 2.5)) - rim_obj.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(rim_obj)

    # Lava underglow bounce light near ground
    lava_l = bpy.data.lights.new("LavaBounce", "POINT")
    lava_l.energy = 260
    lava_l.color = (1.0, 0.22, 0.04)
    lava_obj = bpy.data.objects.new("LavaBounce", lava_l)
    lava_obj.location = (0.0, -1.2, 0.65)
    bpy.context.collection.objects.link(lava_obj)


def render_preview(out_path: str, loc: tuple, target: tuple, lens: float = 35.0):
    scene = bpy.context.scene
    cam = scene.camera
    if cam is None:
        cam_data = bpy.data.cameras.new("PreviewCam")
        cam = bpy.data.objects.new("PreviewCam", cam_data)
        bpy.context.collection.objects.link(cam)
        scene.camera = cam
    cam.data.lens = lens
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER] Saved -> {out_path}")


if __name__ == "__main__":
    build_magma_lion_dragon()
