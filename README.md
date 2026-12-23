# SOUL LEVELING — Roblox Pet Rebuild Handoff Resources

Complete resource bundle, local AI/agent skills, existing pet drafts, and developer handoff prompt for rebuilding all **20 existing pets** in **SOUL LEVELING** (`placeId: 82735113397931`, `universeId: 10790492548`) using **RTX 3060 12GB + local Hunyuan3D-2 + Blender**.

> **Start here:** Read [`PET_REBUILD_HANDOFF.md`](./PET_REBUILD_HANDOFF.md) — it contains the full copy-paste prompt for your AI coding agent (Antigravity / Claude Code), exact `PetId` list, scaling specs, and deliverables.

---

## Repository Structure

```text
roblox-resources/
├── PET_REBUILD_HANDOFF.md          # Complete copy-paste AI agent handoff prompt & specs
├── skills/
│   ├── blender-creature/           # REQUIRED: local Hunyuan3D-2 -> Blender cleanup -> Roblox FBX
│   │   ├── SKILL.md
│   │   ├── scripts/
│   │   │   ├── hy3d_shape.py
│   │   │   ├── blender_cleanup.py
│   │   │   ├── export_roblox_fbx.py
│   │   │   └── roblox_studs.luau
│   │   └── assets/
│   │       └── studs_overlay.png
│   ├── asset-spec/SKILL.md         # Optional: per-asset visual specs (claude-code-game-studios)
│   └── asset-audit/SKILL.md        # Optional: naming/poly/reference audit (claude-code-game-studios)
├── docs/
│   ├── DESIGN_BIBLE.md             # Full game design bible
│   ├── FLORA_HANDOFF.md            # Reference doc for Flora combat/VFX suite
│   └── FLORA_COMBAT_MEMORY.md      # Technical notes for Flora combat
├── references/
│   └── blender-pets/               # AquaWhale turnaround sheet + 3 older GLB drafts
├── exports/                        # Existing pet/prop blends, FBX/GLBs, textures & renders
├── scripts/
│   └── blender_polish_pipeline.py  # Existing Blender batch polish helper
└── place/
    └── soul leveling v1.rbxl       # Local backup place file (use Team Create for latest live place)
```

---

## Quick Setup (Developer Machine — RTX 3060 12GB)

### 1. Clone & Install Local Skills into Antigravity
```powershell
git clone https://github.com/gamingpg440-ux/roblox-resources.git
cd roblox-resources

# Copy skills into your global Antigravity skills folder
$dest = "$env:USERPROFILE\.gemini\config\skills"
New-Item -ItemType Directory -Path $dest -Force | Out-Null
Copy-Item -Path ".\skills\*" -Destination $dest -Recurse -Force
```

### 2. Prerequisites (Blender + Hunyuan3D-2)
- **Blender 4.2+ (tested on 5.3)** with **MCP for Blender** addon:
  ```powershell
  uvx mcp-for-blender install-addon
  ```
  Restart Blender → 3D Viewport sidebar (`N`) → **MCP for Blender** → **Start MCP Server** (`localhost:9876`).
- **Hunyuan3D-2 WinPortable** (YanWenKun build, `tencent/Hunyuan3D-2mini` weights) at:
  `E:\AI\Hunyuan3D2_WinPortable` (or set `$env:HY3D_ROOT` to your install folder).
  *(Runs free locally on RTX 3060 12GB — ~2 min per pet mesh.)*

### 3. Add Original Pet Reference Images & Start
- Place any extra client reference images into `references/pet-sheets/` named `<PetId>.png`.
- Note: `references/blender-pets/` currently includes the `AquaWhale` (Secret) turnaround sheet plus 3 earlier `.glb` drafts (`VoidCrystalRhino`, `MagmaLionDragon_v2`, `LunarButterflyLynx`).
- Open Roblox Studio (**Team Create**: `SOUL LEVELING`, `placeId: 82735113397931`) or `place/soul leveling v1.rbxl` for testing.
- Paste the prompt inside [`PET_REBUILD_HANDOFF.md`](./PET_REBUILD_HANDOFF.md) into your Antigravity agent and start with **1 test pet (`VoidCrystalMammoth`)** before batching the remaining 19.

---

## Notes
- Third-party free UI kits (such as *UIverse Steal Egg UI Kit*) are intentionally **not** included here to respect the creator's redistribution terms.
- Do **not** overwrite `EconomyConfig`, `RarityConfig`, or `PetConfig` scaling formulas — see `PET_REBUILD_HANDOFF.md` for details.
