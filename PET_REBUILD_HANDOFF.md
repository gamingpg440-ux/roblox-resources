# HANDOFF: Rebuild All 20 Roblox Pets (SOUL LEVELING — Pro 3D Pipeline)

> Copy everything below the line and paste it into the developer's Antigravity / AI agent chat after cloning this repo and installing `./skills/*` into `~/.gemini/config/skills/`.

---

## Goal
Rebuild all **20 existing pets** in **SOUL LEVELING** (`placeId: 82735113397931`, `universeId: 10790492548`) from their reference images into clean, high-quality, Roblox-ready 3D models matching the references — replacing the current single baked MeshParts (which have floating debris/glitches, e.g. disconnected shard behind `VoidCrystalMammoth`).

## REQUIRED Skills to Load FIRST
Before generating or scripting ANY 3D asset, **read and strictly follow**:
1. **`blender-creature`** (`~/.gemini/config/skills/blender-creature/SKILL.md`, also included in `./skills/blender-creature/`):
   - `scripts/hy3d_shape.py` — local **Hunyuan3D-2 mini-turbo** on RTX 3060 12GB (~2 min/pet, free)
   - `scripts/blender_cleanup.py` — puts model in `COL_<PetId>`, orients front to **`-Y`**, origin at floor center, recalculates normals, decimates to `12000–15000` tris (Roblox limit `20,000` tris/mesh), smooth shades
   - `scripts/export_roblox_fbx.py` — exports clean Roblox-ready FBX
   - *(Optional)* `scripts/roblox_studs.luau` + `assets/studs_overlay.png` if stylized stud textures are requested
2. **`rbx-import-asset`** (built-in Roblox Studio MCP skill) when uploading/importing FBX/GLB into Studio.
3. *(Optional)* **`asset-spec`** and **`asset-audit`** (included in `./skills/`) for per-asset specs and final poly/naming/reference verification.

## Hardware & MCP Prerequisites (Verify First)
- **GPU:** NVIDIA RTX 3060 (12 GB VRAM)
- **Hunyuan3D-2 WinPortable:** `E:\AI\Hunyuan3D2_WinPortable` (or override with `HY3D_ROOT` env var)
- **Blender 4.2+ / 5.3** open with **MCP for Blender** addon updated (`uvx mcp-for-blender install-addon`) and **Start MCP Server** active on `localhost:9876`
- **Reference Images:** Check `./references/blender-pets/` (includes `AquaWhale` turnaround sheet + 3 older GLB drafts) and any client reference sheets provided separately.

> **Reminder (Tencent Hunyuan Community Licence):** Check license terms before commercial release if needed.

## Exact Pipeline Per Pet
1. **Pick best reference view:** Crop a **single clearest full-body view** (front-3/4 preferred, ≥512 px long side). Do NOT feed multi-view turnaround sheets whole.
2. **Generate sculpted base shape locally (~2 min, free):**
   ```powershell
   "%HY3D_ROOT%\python_standalone\python.exe" -s skills/blender-creature/scripts/hy3d_shape.py <ref.png> <out>/<PetId>_raw.glb --seed 1234
   ```
   - Stream `[1/4]..[4/4]` progress.
   - If limbs/horns fuse or face is blobby, rerun with `--seed 7` or `--seed 42` and keep the best mesh.
3. **Clean up in live Blender (`blender_cleanup.py`):**
   ```python
   GLB = r"<out>/<PetId>_raw.glb"
   NAME = "<PetId>"
   HEIGHT = 6.0
   TRIS = 15000
   FLIP = False
   exec(open(r"<skill>/scripts/blender_cleanup.py", encoding="utf-8").read())
   ```
   - **Delete ALL floating/disconnected debris** (e.g. stray crystal shards).
   - Verify **front, side, and 3/4 viewport screenshots** against the reference sheet. Set `FLIP = True` if facing backwards.
4. **Polish & Export for "Pro / Graphics Enhanced" Look:**
   - Export with `export_roblox_fbx.py` (front `-Y`, origin at floor center, ≤15k tris).
   - Where clean & helpful, **split glowing accent parts** (eyes, crystals, flames, wings, runes) so Roblox Studio can assign `Neon` / `Glass` / `ForceField` while keeping body/armor rich matte/textured.
   - Provide the **hex color palette** taken from the reference sheet.
5. **Import into Roblox Studio:**
   - Place each imported Model under **`ReplicatedStorage.Assets.Pets`** named **EXACTLY `<PetId>`** (case-sensitive).
   - Ensure no stray far-away floating vertices so `GetBoundingBox()` is accurate.
   - Leave templates clean (no embedded scripts). `PetFollowerController` automatically anchors, disables collision, casts shadows, attaches tier auras, and scales them live.

## DO NOT Break Existing Game Systems / Scaling
- **Keep exact `PetId` model names** inside `ReplicatedStorage.Assets.Pets` — referenced directly by `PetConfig`, `EggConfig`, `PetFollowerController`, `EggPetsSuiteController`, `HatchCinematicController`, and `PvPController`.
- **DO NOT overwrite** `EconomyConfig`, `RarityConfig`, or `PetConfig` scaling formulas:
  - Visual Size is already wired (**Option B: Egg Tier + Pet Level**):
    - `PetBaseHeight = 2.4` studs (`Common Lv.1`)
    - `PetTierHeightGrowth = 1.0826` per tier (`T1 = 2.40` → `T10 = 4.90` → `T18 = 9.25` studs at Lv.1)
    - Level bonus up to **`+30%`** at `Lv.100` (front-loaded `^0.65` curve)
    - Hard visual cap **`PetMaxHeight = 12.0` studs** (`2.4×` player height)
  - Power & Economy already use **`1.5×` exponential scaling per Egg Tier** (`T1 = 28` DMG → `T18 = 27,587` DMG).
  - *Optional tuning note:* Check `place/soul leveling v1.rbxl` vs **Team Create live place (`82735113397931`)** — always import final models into the live Team Create place so recent script updates are preserved!

## Full List of 20 Existing Pets to Rebuild (Exact `PetId`s)

| Tier | Rarity | Exact `PetId`s | Follower Height (`Lv.1 → Lv.100`) |
| :-: | :--- | :--- | :-: |
| T01 | Common | `VoidCrystalRhino`, `FairyButterflyLynx` | `2.40 → 3.12` st |
| T02 | Uncommon | `MagmaLionMonarch`, `PrismCrystalWolf`, `MagmaSabertooth` | `2.60 → 3.38` st |
| T03 | Rare | `VoidCrystalMammoth`, `PrismaticLavaKong` | `2.81 → 3.66` st |
| T04 | Superior | `GoldenMagmaTRex`, `GlacialFrostBear` | `3.05 → 3.96` st |
| T05 | Epic | `LunarButterflyLynx`, `InfernalFrostBehemoth`, `EmeraldCrystalRex` | `3.30 → 4.29` st |
| T06 | Legendary | `SolarEmberWolf`, `MoltenObsidianKaiju` | `3.57 → 4.64` st |
| T07 | Mythic | `VolcanicWyvernBehemoth`, `MagmaCrystalScorpion` | `3.86 → 5.02` st |
| T08 | Relic | `AmethystCrystalTurtle`, `ObsidianCrimsonTitan` | `4.18 → 5.44` st |
| T09 | Abyssal | `AbyssalKrakenTitan`, `InfernalCrystalPhoenix` | `4.53 → 5.89` st |

**Bonus reference already in `./references/blender-pets/`:**
- `AquaWhale` (Secret — full turnaround sheet `a3e6dd0d-7bc0-4b72-9b4d-4130ddeebbaf.png`)

**Existing older drafts (inspect before reusing — only keep if they match reference cleanly):**
- `references/blender-pets/rhino pets/VoidCrystalRhino.glb`
- `references/blender-pets/lion pet/MagmaLionDragon_v2.glb`
- `references/blender-pets/butterfly cat/LunarButterflyLynx.glb`
- Also see `./exports/` (`lunar_butterfly_lynx`, `magma_lion_dragon`, `void_crystal_rhino`, `polished_v1`, `renders`).

## Deliverables & Approval Gate
1. **Test 1 pet FIRST:** Start with **`VoidCrystalMammoth`** (currently has a baked floating shard glitch). Share front/side/3-4 screenshots in **Blender** + **Roblox Studio** for approval **before** batching the remaining 19 pets.
2. **Per pet deliverable:**
   - Clean `.blend` file
   - Exported `.fbx` (`≤15k` tris, front `-Y`, floor pivot)
   - Textures PNG(s) + hex color palette
   - Imported Model placed at `ReplicatedStorage.Assets.Pets.<PetId>` in the live place
3. **Final Play-mode verification in Studio:**
   - Zero floating/detached geometry
   - Correct facing direction while following player
   - Feet grounded cleanly on the floor
   - Correct tier + level size scaling and aura display via `PetFollowerController`
