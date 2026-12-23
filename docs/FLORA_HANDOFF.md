# SOUL LEVELING — Flora VFX Upgrade Handoff (Ice & Leaves Kits)

> **Place:** `SOUL LEVELING` (`placeId: 82735113397931`, `universeId: 10790492548`)  
> **Companion Doc:** [FLORA_COMBAT_MEMORY.md](FLORA_COMBAT_MEMORY.md)  
> **Goal for Next Chat:** Apply the **exact same UIverse-style `ForceField` VFX quality upgrade** already completed for **`RoseSword`** to the other 2 Flora weapons: **`IceTwinBlades`** and **`LeavesChainMine`**.

---

## 1. Already Completed (DO NOT Undo)
1. **Lobby Monarch Twilight Lighting Fix** (`Lighting`, `ClimateController.PRESETS.Lobby`, `Workspace.Lobby.PlazaArchitecture`, `Workspace.Lobby.LobbyLightingRig`):
   - Un-buried `ManaBrazier_1..10` from inside `ObsidianRuinedPillar` shafts up to `Y = 14.0` as floating neon orbs with `ManaFlameEmitter` + `PointLight(b=1.85, r=46)`.
   - Balanced dark obsidian-indigo twilight lighting (`ClockTime = 20.0`, `Brightness = 2.40`, `OutdoorAmbient = 68,76,118`, `Ambient = 46,50,82`, `ExposureCompensation = 0.06`, `Bloom Intensity = 0.50 / Size = 24 / Threshold = 1.05`, `SystemGradeColor Brightness = 0.01 / Contrast = 0.08 / Saturation = 0.14`, `Atmosphere Color = 64,58,122 / Decay = 34,28,72`).
   - Added elemental rune edge strips along `GateAvenue_1..5` and `PlazaWalk_1` (trimmed at `Z = 21..40.5`), boosted all 5 gate lights, and added the missing `DivineEggDisplay` `PointLight`.
2. **3 New Reusable 3D VFX Meshes** added to `ReplicatedStorage.Assets.FloraVFXMeshes` (all `TextureID = ""` so they tint cleanly):
   - `ThornCone` (`rbxassetid://8088306041`) — razor-sharp smooth geometric cone (great for angled ice spires, root thorns, muzzle flare collars).
   - `ThornCrystal` (`rbxassetid://11259688082`) — jagged faceted inner crystal streaks.
   - `RoseBlossom3D` (`rbxassetid://1064648919`) — sculpted 3D layered blossom (already used for Rose; for Ice use `FrostNova` / `CrystalShard`, for Leaves insert/reuse a clean 3D leaf/vine/lotus blossom mesh if needed!).
3. **`RoseSword` Upgraded Moves (`ReplicatedStorage.Modules.FloraVFX`):**
   - **`X` → `THORN RUSH` (`playThornRush`):** 6 escalating diagonal (`28°–34°`) layered `ForceField` `ThornCone` + `ThornCrystal` shards with subtle `Neon` inner spine (`Transparency = 0.40`), lower flared skirt, alternating twin micro-thorns, dual **3D `ForceField` `RoseBlossom3D`** blossoms at every base (zero Neon blowout!), racing ground laser line, subtle shock rings, and `sparkles_main.dds` white 4-point sparkles.
   - **`Z` → `HEART BEAM` (`playHeartBeam`):** Vertical blooming `ForceField` rose muzzle shield (`RoseBlossom3D` + flared `ThornCone` skirt + `TorusRing` rim) dotted with **7 miniature 3D roses** around the rim, smooth `Cylinder` white-hot laser core (`0.98` dia) + tight `ForceField` jacket (`1.62` dia) + outer aura (`2.58` dia), forward-tapered muzzle flare cone (`-90°`), **2 gossamer helical `Beam` threads** strictly from `beamStart` to `endPos`, 3 floating micro-roses, subtle curved `CrescentWave` slash arc, low-opacity mist (`Transparency 0.80→1`), and compact `TorusRing` impact burst.
   - **`V` / `R` → `ROSE TORNADO` (`playRoseTornado`):** Tall translucent `ForceField` cyclone (`SpiralDrill` + `TornadoFunnel` + `AnimeSwirlTall` + inner `TornadoFunnel` eye — zero flat cap, zero Neon milkshake cup, zero blinding white donut!), swirling `DetailedWave` ground seal, **5 graduated tilted `TorusRing` / `HaloRibbon` rings**, **12 orbiting 3D roses** spiraling up the vortex wall, **2 gossamer `Trail` wind-streak arcs**, rising sparkles/motes, and light mist.
   - **`WeaponController.lua` Updated:** Cast animation phase (`SigZ` stomp vs `SigX` beam stance), SFX, and camera shake now dispatch by **`sk.SkillId`** (both locally and for remote players), NOT hardcoded slot letter.
   - **`FloraKitConfig.lua` Updated:** `RoseSword` swapped `Z`↔`X` so **`X = THORN RUSH`**, **`Z = HEART BEAM`**.

---

## 2. Exact Output Standard Required for `IceTwinBlades` & `LeavesChainMine`
Match the **exact visual DNA** of the upgraded `RoseSword` moves — **NOT** the old blown-out `Neon` `GroundSpikes` / `SpiralDrill` balloon / milkshake tornado:

### Visual Quality Rules (Must Follow)
- **Primary material = `Enum.Material.ForceField`** for cones, funnels, rings, shields, and 3D accent flora/crystals — produces crisp translucent anime Fresnel edges with internal detail.
- **Keep `Neon` strictly subtle/thin:** Only razor-thin beam cores (`0.98` dia), slim inner spike spines (`0.14–0.16×` width, `Transparency = 0.40+`), ground guide lines (`0.24` wide), and `Trail` / `Beam` threads (`0.07–0.09` wide).
- **NO giant bloated `SpiralDrill` balloon** wrapping beams (keep beam sleek & straight!).
- **NO solid opaque `Neon` tornado cup** or blinding white top donut ring, and **NO flat-topped inverted cone** inside tornado eyes (use nested `TornadoFunnel` in `ForceField`).
- **3D accent details on every move:** Base accents on spikes, 7 orbiting mini-accents on beam muzzle shield, 12 spiraling mini-accents up the tornado funnel, 3 floating mid-air mini-accents beside the beam.
- **Subtle low-opacity mist** (`Transparency 0.80→1`) and **crisp 4-point sparkles** (`rbxasset://textures/particles/sparkles_main.dds`).

### Target Moves & Palettes

#### Kit 1: `IceTwinBlades` (`kit.Id == "Ice"`)
- **Palette (from `FloraKitConfig`):**
  - Core: `RGB(255, 255, 255)` · Primary: `RGB(64, 218, 255)` · Secondary: `RGB(16, 118, 255)`
  - Soft: `RGB(185, 246, 255)` · Accent: `RGB(24, 72, 195)` · Smoke: `RGB(66, 178, 255)` · Flare: `RGB(215, 252, 255)`
- **3D Accent Mesh:** Use existing `FrostNova` / `CrystalShard` / `ThornCrystal` (or insert a clean free Creator Store snowflake/ice crystal 3D mesh into `FloraVFXMeshes` — clear `TextureID = ""` if tinting, verify zero scripts inside!).
- **Moves to Upgrade in `FloraVFX.lua`:**
  1. **`IceSpikes` → `playIceSpikes`** (same blueprint as `playThornRush`): Racing frost ground guide line + 6 escalating diagonal (`28°–34°`) translucent `ForceField` `ThornCone` + `ThornCrystal` glacial spires + deep royal-blue lower skirts + twin side shards + dual **3D frost crystal / `FrostNova` accents** at every base + subtle frost mist & white sparkles.
  2. **`FrostBeam` → `playFrostBeam`** (same blueprint as `playHeartBeam`): Vertical blooming `FrostNova` + `ThornCone` glacial muzzle shield with **7 orbiting mini ice crystals / snowflakes** around the rim + sleek white-hot `Cylinder` laser (`0.98`) + tight cyan `ForceField` jacket (`1.62`) + soft glacial aura (`2.58`) + forward-tapered flare (`-90°`) + **2 gossamer helical `Beam` threads** + 3 floating ice shards + subtle `CrescentWave` arc + compact `TorusRing` impact burst.
  3. **`Blizzard` → `playBlizzard`** (same blueprint as `playRoseTornado`): Layered `ForceField` cyclone (`SpiralDrill` + `TornadoFunnel` + `AnimeSwirlTall` + inner `TornadoFunnel` eye, glacial blue/cyan/ice-white) + swirling `DetailedWave` frost ground seal + **5 graduated tilted energy rings** + **12 orbiting 3D ice crystals / `FrostNova` shards** spiraling upward + **2 gossamer `Trail` wind-streak arcs** + frost sparkles (`sparkles_main.dds`) & light icy mist.
- **Check `Z`/`X` Slot Alignment:** Currently `Ice` has `Z = IceSpikes`, `X = FrostBeam` (opposite of `RoseSword`'s `X = ThornRush`, `Z = HeartBeam`). **Ask the user or align to match `RoseSword`** (`X = Spikes`, `Z = Beam`) — `WeaponController.lua` already maps animations/SFX by `SkillId`, so swapping in `FloraKitConfig` works automatically!

#### Kit 2: `LeavesChainMine` (`kit.Id == "Leaves"`)
- **Palette (from `FloraKitConfig`):**
  - Core: `RGB(255, 255, 255)` · Primary: `RGB(118, 255, 58)` · Secondary: `RGB(22, 188, 68)`
  - Soft: `RGB(192, 255, 148)` · Accent: `RGB(28, 128, 82)` · Smoke: `RGB(76, 224, 72)` · Flare: `RGB(218, 255, 92)`
- **3D Accent Mesh:** Search Creator Store for a clean free 3D leaf/lotus/clover/vine blossom mesh (no scripts!) and store in `FloraVFXMeshes` (e.g. `EmeraldLeaf3D` or reuse `PetalBloom` / `RoseBlossom3D` tinted emerald-lime `ForceField`).
- **Moves to Upgrade in `FloraVFX.lua`:**
  1. **`RootSpikes` → `playRootSpikes`** (same blueprint as `playThornRush`): Racing emerald ground guide line + 6 escalating diagonal (`28°–34°`) translucent `ForceField` `ThornCone` + `ThornCrystal` vine/root thorns (deep forest-emerald outer + neon-lime bevels + subtle pale-lime spine) + twin side thorns + dual **3D emerald/lime blossoms or leaves** at every base + subtle sparkles & leaf motes.
  2. **`SolarBeam` → `playSolarBeam`** (same blueprint as `playHeartBeam`): Vertical blooming emerald/lime muzzle shield (`PetalBloom` / 3D leaf collar + `ThornCone` skirt + `TorusRing` rim) with **7 orbiting mini lime/gold-emerald leaves or blossoms** + sleek white-hot `Cylinder` laser (`0.98`) + tight neon-lime `ForceField` jacket (`1.62`) + soft emerald aura (`2.58`) + forward-tapered flare (`-90°`) + **2 gossamer helical `Beam` threads** + 3 floating emerald accents + subtle `CrescentWave` arc + compact `TorusRing` impact burst.
  3. **`LeafStorm` → `playLeafStorm`** (same blueprint as `playRoseTornado`): Layered `ForceField` cyclone (`SpiralDrill` + `TornadoFunnel` + `AnimeSwirlTall` + inner `TornadoFunnel` eye, forest-teal/emerald/neon-lime/pale-lime) + swirling `DetailedWave` leaf seal + **5 graduated tilted wind rings** + **12 orbiting 3D leaves/blossoms** spiraling up the funnel + **2 gossamer `Trail` wind-streak arcs** + emerald/lime sparkles & light mist.
- **Check `Z`/`X` Slot Alignment:** Currently `Leaves` has `Z = RootSpikes`, `X = SolarBeam` — align with `RoseSword` (`X = RootSpikes`, `Z = SolarBeam`) if the user wants consistent controls across all 3 kits.

*(Optional bonus if requested: upgrade `C` smoke domes `PetalSmoke`, `FrozenMist`, `LeafCover` to use crisp `ForceField` swirls + orbiting 3D petals/crystals/leaves instead of flat `HexDome`.)*

---

## 3. Verified Technical Gotchas & Asset Rules (Save Time!)
- **NEVER use Decal IDs in `ParticleEmitter.Texture`** — they log `Asset type does not match requested type`!
  - Known **Decal IDs (DO NOT use in `ParticleEmitter`)**: `17617462081`, `88959896831203`, `116405368312822`, `12920784223`.
  - Known **WORKING Image/Built-in textures (0 errors)**:
    - `rbxasset://textures/particles/sparkles_main.dds` (crisp 4-point white twinkle stars)
    - `rbxasset://textures/particles/smoke_main.dds` (soft mist)
    - `rbxassetid://243098098` (soft glowing mote/orb)
    - Also existing in `ReplicatedStorage`: `rbxassetid://342107741` (snowflake — double-check zero console errors when emitting!), `rbxassetid://17803163340` (leaf — double-check zero console errors when emitting!).
- **`Attachment.WorldPosition`:** Always set **`a.Parent = host` FIRST**, THEN set `a.WorldAxis` and `a.WorldPosition` (setting `WorldPosition` before `Parent` double-adds the parent's position and shoots `Beam`s far off-screen!).
- **`Cylinder` orientation:** Roblox `PartType.Cylinder` points along local **`X`**, so orient downrange with `CFrame.lookAt(midPos, endPos) * CFrame.Angles(0, math.rad(90), 0)` and `Size = Vector3.new(range, diameter, diameter)`.
- **`ThornCone` flare orientation:** For beam muzzle flare, use `CFrame.Angles(math.rad(-90), 0, 0)` so the wide base hugs the muzzle shield and tapers smoothly forward into the laser.
- **Visual verification in Studio:** `Edit` viewport renders reliably after setting `workspace.CurrentCamera.CFrame` + `Focus` + `task.wait(0.4)` before calling `screen_capture` (no camera args). Always build temporary `_Test` folders, inspect screenshots, fix any blown-out meshes or backwards cones, **delete temp folders**, and finish with a live Playtest + `get_console_output` check (must have 0 new errors!).
- **Key Files:**
  - `ReplicatedStorage.Modules.FloraVFX` (all VFX functions + `playSkillVfx` dispatcher at bottom)
  - `ReplicatedStorage.Config.FloraKitConfig` (palettes, skill names, `Z`/`X` slots)
  - `StarterPlayer.StarterPlayerScripts.Controllers.WeaponController` (`triggerFloraSkill` + remote `FloraSkill` handler — already dispatches animations/SFX by `SkillId`!)
  - `ReplicatedStorage.Assets.FloraVFXMeshes` (shared 3D VFX meshes)
  - `FLORA_COMBAT_MEMORY.md` (update moveset table after finishing)
