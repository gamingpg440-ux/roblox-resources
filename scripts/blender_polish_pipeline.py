import bpy
import bmesh
import math
import os
import json
from mathutils import Vector

EXPORT_SRC = r"C:\Naabhi_Exports"
OUT_DIR = r"C:\Users\pc\OneDrive\Desktop\roblox soul leveling\exports\polished_v1"
os.makedirs(OUT_DIR, exist_ok=True)

PALETTE_PATH = os.path.join(OUT_DIR, "Master_Anime_Palette.png")
BLEND_PATH = os.path.join(OUT_DIR, "hero_assets_polished.blend")
REPORT_PATH = os.path.join(OUT_DIR, "polish_report.json")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)
    for img in list(bpy.data.images):
        bpy.data.images.remove(img, do_unlink=True)


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def classify_asset(stem):
    low = stem.lower()
    if low.startswith("pet_") or "pet" in low:
        return "Pets"
    if low.startswith("egg_") or "egg" in low:
        return "Eggs"
    if low.startswith("weapon_") or "sword" in low or "blade" in low or "weapon" in low:
        return "Weapons"
    return "Misc"


def tri_count_of_object(obj):
    if obj.type != 'MESH' or not obj.data:
        return 0
    return sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)


def world_bbox(obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    corners = [eval_obj.matrix_world @ Vector(c) for c in eval_obj.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))


def sample_average_color(obj):
    """Estimate representative RGB color for a mesh object from its active material or texture."""
    # Check material node tree
    for mat in obj.data.materials:
        if not mat:
            continue
        if mat.use_nodes and mat.node_tree:
            # First check linked image texture
            for node in mat.node_tree.nodes:
                if node.type == 'TEX_IMAGE' and node.image:
                    img = node.image
                    try:
                        pixels = list(img.pixels)
                        w, h = img.size[0], img.size[1]
                        if w > 0 and h > 0 and len(pixels) >= 4:
                            step = max(1, (w * h) // 256)
                            r_sum = g_sum = b_sum = count = 0.0
                            for idx in range(0, w * h, step):
                                base = idx * 4
                                a = pixels[base + 3]
                                if a < 0.2:
                                    continue
                                r_sum += pixels[base]
                                g_sum += pixels[base + 1]
                                b_sum += pixels[base + 2]
                                count += 1.0
                            if count > 0:
                                return (r_sum / count, g_sum / count, b_sum / count)
                    except Exception:
                        pass
            # Fall back to Principled BSDF Base Color
            for node in mat.node_tree.nodes:
                if node.type == 'BSDF_PRINCIPLED':
                    bc = node.inputs.get("Base Color")
                    if bc:
                        c = bc.default_value
                        return (float(c[0]), float(c[1]), float(c[2]))
        c = mat.diffuse_color
        return (float(c[0]), float(c[1]), float(c[2]))
    return (0.72, 0.72, 0.78)


def color_distance(c1, c2):
    return (c1[0] - c2[0]) ** 2 + (c1[1] - c2[1]) ** 2 + (c1[2] - c2[2]) ** 2


def build_master_anime_palette(collected_colors, path):
    """Build a 16x16 (512x512) shared Master_Anime_Palette.png atlas."""
    grid = 16
    cell = 32
    size = grid * cell
    total_slots = grid * grid

    # Base curated Solo Leveling / Anime palette swatches
    base_swatches = [
        # Neutrals / Ink / Steel
        (0.03, 0.03, 0.05), (0.08, 0.08, 0.12), (0.16, 0.17, 0.22), (0.28, 0.30, 0.38),
        (0.45, 0.48, 0.56), (0.65, 0.68, 0.76), (0.82, 0.85, 0.90), (0.96, 0.97, 0.99),
        # Shadow Violet / Void
        (0.14, 0.05, 0.26), (0.26, 0.09, 0.48), (0.44, 0.16, 0.76), (0.64, 0.32, 0.95),
        (0.80, 0.56, 1.00), (0.92, 0.78, 1.00), (0.36, 0.08, 0.38), (0.58, 0.14, 0.56),
        # Ice / Celestial Cyan / Azure
        (0.04, 0.14, 0.30), (0.07, 0.28, 0.56), (0.10, 0.48, 0.82), (0.18, 0.70, 0.96),
        (0.42, 0.86, 1.00), (0.74, 0.95, 1.00), (0.08, 0.58, 0.68), (0.22, 0.84, 0.88),
        # Sylvan Emerald / Jade
        (0.04, 0.18, 0.10), (0.08, 0.34, 0.18), (0.14, 0.56, 0.28), (0.28, 0.76, 0.38),
        (0.54, 0.90, 0.52), (0.78, 0.98, 0.72), (0.26, 0.46, 0.16), (0.48, 0.68, 0.22),
        # Infernal Ember / Crimson / Gold
        (0.24, 0.04, 0.04), (0.48, 0.08, 0.06), (0.76, 0.16, 0.10), (0.96, 0.32, 0.14),
        (1.00, 0.56, 0.16), (1.00, 0.78, 0.22), (1.00, 0.92, 0.48), (0.86, 0.62, 0.18),
    ]

    palette = list(base_swatches)
    # Add deduplicated colors sampled from imported Roblox textures/materials
    for c in collected_colors:
        c = (max(0.0, min(1.0, c[0])), max(0.0, min(1.0, c[1])), max(0.0, min(1.0, c[2])))
        if len(palette) >= total_slots:
            break
        if all(color_distance(c, existing) > 0.008 for existing in palette):
            palette.append(c)

    # Pad remaining slots with a subtle warm/cool ramp
    while len(palette) < total_slots:
        t = (len(palette) - len(base_swatches)) / max(1, total_slots - len(base_swatches))
        palette.append((t, 0.5 * (1.0 - t) + 0.25, 0.85 - 0.5 * t))

    img = bpy.data.images.new("Master_Anime_Palette", width=size, height=size, alpha=False)
    pixels = [1.0] * (size * size * 4)

    for idx, (r, g, b) in enumerate(palette):
        gx = idx % grid
        gy = idx // grid
        x0, x1 = gx * cell, (gx + 1) * cell
        y0, y1 = gy * cell, (gy + 1) * cell
        for y in range(y0, y1):
            row_off = y * size * 4
            for x in range(x0, x1):
                off = row_off + x * 4
                pixels[off] = r
                pixels[off + 1] = g
                pixels[off + 2] = b
                pixels[off + 3] = 1.0

    img.pixels.foreach_set(pixels)
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    return img, palette, grid


def create_master_material(palette_img):
    mat = bpy.data.materials.new("M_Anime_Master")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (400, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 0)
    bsdf.inputs["Roughness"].default_value = 0.65
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-260, 0)
    tex.image = palette_img
    tex.interpolation = 'Closest'
    tex.extension = 'EXTEND'

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_outline_material():
    mat = bpy.data.materials.new("M_Outline_Black")
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (300, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    bsdf.inputs["Base Color"].default_value = (0.015, 0.015, 0.025, 1.0)
    bsdf.inputs["Roughness"].default_value = 1.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def remap_object_uvs_to_palette(obj, mat_color_map, palette, grid):
    """Map every polygon's UVs to the center of the nearest swatch cell in Master_Anime_Palette.png."""
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active.data

    def find_uv(rgb):
        best_idx = 0
        best_d = 1e9
        for idx, sw in enumerate(palette):
            d = color_distance(rgb, sw)
            if d < best_d:
                best_d = d
                best_idx = idx
        gx = best_idx % grid
        gy = best_idx // grid
        return ((gx + 0.5) / grid, (gy + 0.5) / grid)

    slot_uvs = {}
    for s_idx, slot in enumerate(obj.material_slots):
        mname = slot.material.name if slot.material else "__default__"
        rgb = mat_color_map.get(mname, (0.72, 0.72, 0.78))
        slot_uvs[s_idx] = find_uv(rgb)

    default_uv = find_uv((0.72, 0.72, 0.78))
    for poly in mesh.polygons:
        u, v = slot_uvs.get(poly.material_index, default_uv)
        for loop_idx in poly.loop_indices:
            uv_layer[loop_idx].uv = (u, v)


def main():
    clear_scene()

    col_pets = get_or_create_collection("Pets")
    col_eggs = get_or_create_collection("Eggs")
    col_weapons = get_or_create_collection("Weapons")
    col_map = {"Pets": col_pets, "Eggs": col_eggs, "Weapons": col_weapons}

    obj_files = sorted(
        f for f in os.listdir(EXPORT_SRC)
        if f.lower().endswith(".obj")
    )
    print(f"[Pipeline] Found {len(obj_files)} OBJ files in {EXPORT_SRC}")

    imported_assets = []
    collected_colors = []
    asset_mat_colors = {}

    # Import each OBJ separately, join its parts into one clean mesh per hero asset
    for fname in obj_files:
        stem = os.path.splitext(fname)[0]
        fpath = os.path.join(EXPORT_SRC, fname)
        category = classify_asset(stem)
        target_col = col_map.get(category, bpy.context.scene.collection)

        before = set(bpy.data.objects)
        bpy.ops.wm.obj_import(filepath=fpath)
        after = set(bpy.data.objects)
        new_objs = [o for o in (after - before) if o.type == 'MESH']
        # Remove any non-mesh empties if created
        for o in (after - before):
            if o.type != 'MESH':
                bpy.data.objects.remove(o, do_unlink=True)

        if not new_objs:
            print(f"[Pipeline] WARNING: No meshes imported from {fname}")
            continue

        # Sample colors per material before joining/overwriting
        mat_colors = {}
        for o in new_objs:
            for mat in o.data.materials:
                if mat and mat.name not in mat_colors:
                    temp_col = sample_average_color(o)
                    # Try exact material node color if possible
                    if mat.use_nodes and mat.node_tree:
                        found = False
                        for node in mat.node_tree.nodes:
                            if node.type == 'TEX_IMAGE' and node.image:
                                img = node.image
                                try:
                                    pixels = list(img.pixels)
                                    w, h = img.size[0], img.size[1]
                                    if w > 0 and h > 0 and len(pixels) >= 4:
                                        step = max(1, (w * h) // 256)
                                        r_s = g_s = b_s = cnt = 0.0
                                        for idx in range(0, w * h, step):
                                            b = idx * 4
                                            if pixels[b + 3] < 0.2:
                                                continue
                                            r_s += pixels[b]
                                            g_s += pixels[b + 1]
                                            b_s += pixels[b + 2]
                                            cnt += 1.0
                                        if cnt > 0:
                                            temp_col = (r_s / cnt, g_s / cnt, b_s / cnt)
                                            found = True
                                            break
                                except Exception:
                                    pass
                        if not found:
                            for node in mat.node_tree.nodes:
                                if node.type == 'BSDF_PRINCIPLED':
                                    bc = node.inputs.get("Base Color")
                                    if bc:
                                        c = bc.default_value
                                        temp_col = (float(c[0]), float(c[1]), float(c[2]))
                                        break
                    mat_colors[mat.name] = temp_col
                    collected_colors.append(temp_col)

        # Join all mesh parts of this hero asset into one object
        bpy.ops.object.select_all(action='DESELECT')
        for o in new_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = new_objs[0]
        if len(new_objs) > 1:
            bpy.ops.object.join()

        hero = bpy.context.view_layer.objects.active
        hero.name = stem
        hero.data.name = stem + "_Mesh"

        # Move strictly into categorized collection
        for c in list(hero.users_collection):
            c.objects.unlink(hero)
        target_col.objects.link(hero)

        # Center origin at bottom-center and normalize position along X for clean inspection
        bpy.ops.object.select_all(action='DESELECT')
        hero.select_set(True)
        bpy.context.view_layer.objects.active = hero
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

        bmin, bmax = world_bbox(hero)
        center_x = 0.5 * (bmin.x + bmax.x)
        center_y = 0.5 * (bmin.y + bmax.y)
        min_z = bmin.z
        hero.location -= Vector((center_x, center_y, min_z))
        bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

        asset_mat_colors[stem] = mat_colors
        imported_assets.append((hero, category))

    # Build Phase 2 shared Master_Anime_Palette.png & materials
    palette_img, palette, grid = build_master_anime_palette(collected_colors, PALETTE_PATH)
    mat_master = create_master_material(palette_img)
    mat_outline = create_outline_material()

    report = {
        "source_dir": EXPORT_SRC,
        "output_dir": OUT_DIR,
        "palette_path": PALETTE_PATH,
        "palette_size": [512, 512],
        "assets": []
    }

    # Layout spacing for clean scene overview
    spacing_x = 4.0
    row_y = {"Eggs": 0.0, "Pets": 4.5, "Weapons": -4.0}
    row_counts = {"Eggs": 0, "Pets": 0, "Weapons": 0}

    for hero, category in imported_assets:
        stem = hero.name
        bpy.ops.object.select_all(action='DESELECT')
        hero.select_set(True)
        bpy.context.view_layer.objects.active = hero

        tris_before = tri_count_of_object(hero)

        # --- PHASE 1: Cleanup, < 5,000 tris Decimation & Scale ---
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.remove_doubles(threshold=0.0005)
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode='OBJECT')

        # Normalize scale to clean game-ready height (Eggs ~1.8m, Pets ~2.2m, Weapons ~1.8m)
        bmin, bmax = world_bbox(hero)
        dims = bmax - bmin
        max_dim = max(dims.x, dims.y, dims.z, 0.001)
        target_size = 2.2 if category == "Pets" else 1.8
        scale_factor = target_size / max_dim
        hero.scale = (scale_factor, scale_factor, scale_factor)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

        tris_after_clean = tri_count_of_object(hero)
        target_tris = 4500  # Keep base mesh comfortably under 5,000 tris
        decimated = False
        if tris_after_clean > target_tris:
            ratio = max(0.05, min(0.98, target_tris / float(tris_after_clean)))
            dec = hero.modifiers.new(name="Phase1_Decimate", type='DECIMATE')
            dec.decimate_type = 'COLLAPSE'
            dec.ratio = ratio
            bpy.ops.object.modifier_apply(modifier=dec.name)
            decimated = True

        tris_after_phase1 = tri_count_of_object(hero)

        # --- PHASE 2: Shared Master_Anime_Palette.png UV Atlas ---
        remap_object_uvs_to_palette(hero, asset_mat_colors.get(stem, {}), palette, grid)
        hero.data.materials.clear()
        hero.data.materials.append(mat_master)
        hero.data.materials.append(mat_outline)
        for poly in hero.data.polygons:
            poly.material_index = 0
            poly.use_smooth = False  # Crisp faceted anime shading

        # --- PHASE 3: Inverted Hull Solidify Outline ---
        outline = hero.modifiers.new(name="Phase3_InvertedHullOutline", type='SOLIDIFY')
        outline.thickness = -0.022
        outline.offset = -1.0
        outline.use_flip_normals = True
        outline.use_rim = False
        outline.material_offset = 1

        # Arrange neatly in scene for inspection before export (export at origin per asset)
        saved_loc = Vector((0.0, 0.0, 0.0))
        hero.location = saved_loc

        fbx_path = os.path.join(OUT_DIR, f"{stem}.fbx")
        bpy.ops.object.select_all(action='DESELECT')
        hero.select_set(True)
        bpy.context.view_layer.objects.active = hero
        bpy.ops.export_scene.fbx(
            filepath=fbx_path,
            use_selection=True,
            use_mesh_modifiers=True,
            apply_scale_options='FBX_SCALE_ALL',
            path_mode='COPY',
            embed_textures=True,
            add_leaf_bones=False,
        )

        # Place in lineup for saved .blend scene
        idx = row_counts.get(category, 0)
        row_counts[category] = idx + 1
        hero.location = Vector((idx * spacing_x, row_y.get(category, 0.0), 0.0))

        # Evaluated tri count (with solidify outline)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        eval_obj = hero.evaluated_get(depsgraph)
        eval_mesh = eval_obj.to_mesh()
        tris_with_outline = sum(max(0, len(p.vertices) - 2) for p in eval_mesh.polygons)
        eval_obj.to_mesh_clear()

        report["assets"].append({
            "name": stem,
            "category": category,
            "tris_before": tris_before,
            "tris_after_phase1": tris_after_phase1,
            "tris_with_outline": tris_with_outline,
            "decimated": decimated,
            "scale_factor": round(scale_factor, 4),
            "fbx_path": fbx_path,
            "fbx_bytes": os.path.getsize(fbx_path) if os.path.exists(fbx_path) else 0,
        })
        print(
            f"[Pipeline] {stem} ({category}): {tris_before} -> {tris_after_phase1} base tris "
            f"({tris_with_outline} w/ outline) -> {fbx_path}"
        )

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"[Pipeline] DONE. Saved {BLEND_PATH} and {REPORT_PATH}")


if __name__ == "__main__":
    main()
