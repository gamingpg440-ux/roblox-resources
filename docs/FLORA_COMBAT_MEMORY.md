# Flora Fighting System — Architecture & Integration Memory

> **Place:** `SOUL LEVELING` (`placeId: 82735113397931`, `universeId: 10790492548`)  
> **Reference Source:** `Flora_Kit_Sneak_Peek_20MB.mp4` (UIVERSE Flora Kit — Rose Sword, Ice Twin Blades, Leaves Chain Mine)  
> **Date Finalized:** 2026-12-22

---

## 1. Key Decisions Saved (Explicit User Direction)
1. **3D Enemies & Bosses (Pending Artist Team):**
   - Enemy and boss 3D models are currently being finalized by the 3D artist team (`workspace.WorldEnemies` does not exist yet in Edit mode).
   - **Chosen Architecture:** All 3 Flora weapons, full player animations, and full VFX are **live now**. Enemy/boss hit-reactions are decoupled inside **`ReplicatedStorage.Modules.FloraCombatReactions`** so the system is a **safe no-op today** and **automatically activates with zero rework** once finalized enemy/boss models are placed under `workspace.WorldEnemies.<WorldId>` or `workspace.Stages.<Stage>.ActiveBoss`.
2. **`Q` Dash Removed:**
   - The legacy duplicate `Q` dash keybind was **completely removed** from both `ActionCombatController` and `WeaponController`.
   - The anime speedline Dash is now bound to **`LeftControl`** (gamepad **`B`**) and the HUD `DASH` slot.

---

## 2. The 3 Custom Flora Weapons (`ReplicatedStorage.Assets.Weapons`)
All 3 are generated high-detail textured 3D MeshParts layered with anime Neon trims, verified Creator Store textures, particle emitters, point lights, and `AnimeSlashTrail` trails, and are auto-unlocked in `PlayerDataService` & `WeaponConfig` (`Order = 11..13`).

| # | Weapon ID | Quick Key | Element | Palette | Special Model Features |
| :-: | :--- | :-: | :--- | :--- | :--- |
| 1 | `RoseSword` | `1` | `Rose` | White / Hot Magenta / Crimson / Sakura | Generated greatsword + Neon fuller stripe + Neon crimson diamond guard gem + blossom emitter |
| 2 | `IceTwinBlades` | `2` | `Ice` | White / Frost Cyan / Glacial Blue | Dual-wielded (`IceTwinBlade` cloned into both RightHand & LeftHand via `WeaponModelBuilder.buildOffHandBlade`) + Neon razor edge + 3 crystal spine spikes + snowflake emitter |
| 3 | `LeavesChainMine` | `3` | `Forest` | White / Neon Lime / Emerald / Forest Teal | Wood handle + metal collar + 5 interlocked iron chain links + generated mossy spiked naval mine head + 6 Neon lime prong orbs + leaf emitter |

---

## 3. Controls & Full Movesets (`ReplicatedStorage.Config.FloraKitConfig`)

| Input | Rose Sword | Ice Twin Blades | Leaves Chain Mine |
| :--- | :--- | :--- | :--- |
| `LMB` / `F` | 5-Hit Combo (Rose Bloom finisher) | 5-Hit Combo (Dual X-slash + Vortex finisher) | 5-Hit Combo (Overhead + 360° flail finisher) |
| `Space ×2` | Double Jump (flip + speedlines) | Double Jump (spin + speedlines) | Double Jump (vault + speedlines) |
| `LeftCtrl` / `B` | Rose Dash (speedlines + shock ring) | Frost Dash (speedlines + shock ring) | Chain Mine Dash (speedlines + shock ring) |
| `E` | Dash Kill | Finisher (360° frost ring) | Mine Slam (emerald crystal shatter) |
| `Z` | Heart Beam (vertical rose muzzle shield + 7 rim roses + sleek white laser) | Frost Beam (vertical `IceSnowflake3D` + `FrostNova` shield + 7 rim snowflakes/crystals + sleek white/cyan laser) | Solar Beam (vertical `LotusBlossom3D` + `PetalBloom` shield + 7 rim lotuses/leaves + sleek white/lime laser) |
| `X` | Thorn Rush (6 diagonal crystalline thorn cones + 3D roses) | Ice Spikes (6 diagonal ForceField glacial cones + twin shards + base `IceSnowflake3D` & `IceCrystal3D` clusters) | Root Spikes (6 diagonal ForceField root cones + twin thorns + base `LotusBlossom3D` & `EmeraldLeaf3D` clusters) |
| `C` | Petal Smoke (billowing dome) | Frozen Mist (icy mist dome) | Leaf Cover (emerald leaf dome) |
| `V` or `R` | Rose Tornado (translucent ForceField cyclone + 5 tilted rings + 12 orbiting 3D roses) | Blizzard (translucent ForceField glacial cyclone + 5 tilted rings + 12 orbiting 3D snowflakes & ice crystals) | Leaf Storm (translucent ForceField emerald cyclone + 5 tilted rings + 12 orbiting 3D lotuses & leaves) |

---

## 4. Core Modules & Hookup Guide for When Artist Enemies/Bosses Land
- `ReplicatedStorage.Config.FloraKitConfig` — Palettes, verified texture IDs, combo cadences, skill definitions, cooldowns, and reaction types.
- `ReplicatedStorage.Modules.FloraVFX` — Multi-layer crescent slash beams, shock rings, emblems, 4-point star flares, speedlines, spike rushes, charged helical beams, smoke domes, and 6-ring spinning tornadoes.
- `ReplicatedStorage.Modules.FloraCombatReactions` — Plug-in reaction API:
  - `FloraCombatReactions.findTargetsInRadius(center, radius, excludeModel)` scans `workspace.WorldEnemies.<WorldId>` and `workspace.Stages.<Stage>.ActiveBoss`.
  - `FloraCombatReactions.applyHitReaction(targetModel, { Type, KitId, Direction, Center, Power, Duration })` applies:
    - Colored `FloraHitFlash` (`Highlight`)
    - Model attributes (`FloraReactionType`, `FloraReactionUntil`, `FloraReactionVel`) for anchored AI loops like `WorldCombatService`
    - Direct `LinearVelocity` impulse for unanchored rigs/PvP players (`Stagger`, `Knockback`, `LaunchUp`, `VortexPull`).
- `StarterPlayer.StarterPlayerScripts.Controllers.FloraAnimController` — 60fps full-body R15 + R6 (`AnimationConstraint` + `Motor6D`) procedural keyframe animation engine (`Idle`, `Run`, `DoubleJump`, `Dash`, `Combo1..5`, `SigE..V`).

### Next Step When Artist Team Delivers Models
1. Place finalized enemy models into `workspace.WorldEnemies.<WorldId>` and boss models as `ActiveBoss` inside `workspace.Stages.<Stage>`.
2. In `WorldCombatService`'s anchored AI tick loop, read `enemy.Model:GetAttribute("FloraReactionVel")` & `FloraReactionUntil` to move anchored enemies with knockback/launch/vortex pull (unanchored rigs already move automatically!).
3. Leave `Lighting` (`Bloom`, `Atmosphere`, `SystemGradeColor`, `SunRays`, `AnimeTwilightSky`) untouched — Flora VFX are tuned directly for this dark-fantasy bloom stack.

---

## 5. Verified Image Texture IDs Used (Converted from Decal IDs!)
> All Decal (`AssetTypeId=13`) IDs previously caused `Asset type does not match requested type` errors on `ParticleEmitter`s and were resolved to their underlying Image (`AssetTypeId=1`) asset IDs in both `FloraKitConfig` and the 3 weapon emitters (`RoseSwordGlow`, `IceFrostGlow`, `LeafMineGlow`).
- Blossom / Rose emblem: `rbxassetid://120133240830437` (was Decal `116405368312822`)
- Rose petals: `rbxassetid://12920784192` (was Decal `12920784223`)
- Snowflake: `rbxassetid://342107739` (was Decal `342107741`)
- Emerald leaf: `rbxassetid://17803163323` (was Decal `17803163340`)
- Slash smear: `rbxassetid://15268211593`
- Beam texture: `rbxassetid://15271478606`
- Impact flash: `rbxassetid://124333238916686` (was Decal `88959896831203`)
- Energy ring: `rbxassetid://116028295672898` (was Decal `103627017014190`)
- Wind ring: `rbxassetid://74477980772992` (was Decal `127938684858930`)
- Burst / whirl: `rbxassetid://15268140795`
- Soft glow bloom: `rbxassetid://109951923318660`
- Crisp 4-pt sparkle: `rbxasset://textures/particles/sparkles_main.dds`
- Smoke puff: `rbxasset://textures/particles/smoke_main.dds`

## 6. Studio 3D VFX & Graphics Upgrade (v2 — 2026-12-22)
- Replaced flat primitive Beams/Wedges in `FloraVFX` with **27 real sculpted double-sided 3D VFX MeshParts** stored in **`ReplicatedStorage.Assets.FloraVFXMeshes`** (sourced from clean, script-free Creator Store packs `124819056069779`, `113001582096484`, `112565725809100`, `15628311225`):
  - Slashes & Rings: `CrescentWave`, `TwinCrossSlash`, `AnimeSwirl`, `HaloRibbon`, `TorusRing`, `DetailedWave`, `MayhemWave1`, `MayhemWave2`, `MayhemHit`, `Shockwave1`, `NewWave`
  - Tornadoes & Beams: `TornadoFunnel`, `AnimeSwirlTall`, `SpiralDrill`, `BeamPillar`, `TailCone`
  - Spikes, Domes & Impacts: `GroundSpikes`, `FrostNova`, `SpikeCrown`, `CrystalShard`, `HexDome`, `SmokeCloud`, `PetalBloom`, `SpikeyBall`, `Star3D`, `MeshFlash`, `WindSplotch`
- Added soft volumetric radial bloom halos using the game's verified glow texture `rbxassetid://109951923318660`.
- Fixed the root cause of flat/washed-out visuals: **`ClimateController`** was resetting `Lighting.Ambient` (`108,118,168`), `OutdoorAmbient` (`138,152,208`), and `Bloom.Intensity` (`0.28`) every frame. Updated Lobby preset to deep contrast (`Ambient 32,34,56`, `OutdoorAmbient 54,62,98`, `Bloom Intensity 0.72 / Size 30 / Threshold 0.80`, `Contrast 0.16`, `Saturation 0.18`, `Exposure 0.04`, `AtmDensity 0.22`).
- Shifted 45 `Lobby.PlazaArchitecture` parts from bright grey `Cobblestone` to dark obsidian `Slate`/`Basalt` (`24,26,38` / `28,30,44`), keeping 100% of geometry/layout intact.
- Reduced weapon `PointLight` brightness (`1.6 → 0.55`, `Range 6`) and slimmed Neon blade trims (`RoseFullerCore`, `IceRazorEdge`, `MineProngGlow_*`) so avatars stop blowing out white.
- Collapsed the 3 stacked HUD rows into one ultra-slim bottom dock (`PCWeaponBar` 72px tall + `1 ROSE | 2 ICE | 3 MINE` strip + `Z | X | C` docked cleanly to the right side) so the character, feet, and ground VFX stay completely unobstructed.
- Temp Creator Store pack folders (`_Pack_*`) were deleted after copying the 27 curated meshes.

## 7. UIverse ForceField Upgrade — IceTwinBlades & LeavesChainMine (v3 — 2026-12-23)
- Added **4 clean, script-free 3D accent `MeshPart`s** (`TextureID = ""`, `Material = ForceField`, normalized to 7 studs max dimension) to `ReplicatedStorage.Assets.FloraVFXMeshes` (now **34 meshes total**, including Rose's 3 meshes `ThornCone`, `ThornCrystal`, `RoseBlossom3D`):
  - `IceSnowflake3D` (`rbxassetid://524496688`, sourced from Creator Store `524496697`)
  - `IceCrystal3D` (`rbxassetid://434582627`, sourced from Creator Store `434582637`)
  - `LotusBlossom3D` (`rbxassetid://127726781671461`, sourced from Creator Store `106475636776828`)
  - `EmeraldLeaf3D` (`rbxassetid://571009211`, sourced from Creator Store `571009228`)
- Added parameterized UIverse `ForceField` builders (`playFloraSpikes`, `playFloraBeam`, `playFloraTornado`) in `ReplicatedStorage.Modules.FloraVFX` (leaving `RoseSword`'s `playThornRush`, `playHeartBeam`, `playRoseTornado` intact) and wired 6 themed moves:
  - `IceTwinBlades`: `playIceSpikes` (`X`), `playFrostBeam` (`Z`), `playBlizzard` (`V`/`R`)
  - `LeavesChainMine`: `playRootSpikes` (`X`), `playSolarBeam` (`Z`), `playLeafStorm` (`V`/`R`)
- Aligned `Z`/`X` slots across all 3 Flora kits in `FloraKitConfig.lua`: **`Z = Beam`**, **`X = Spikes`** (`WeaponController` & `WeaponService` already dispatch by `SkillId`; updated spike camera shake in `WeaponController` to cover `IceSpikes` and `RootSpikes` at `0.36`).
- Resolved all 7 Decal IDs (`AssetTypeId=13`) to true Image IDs (`AssetTypeId=1`) in `FloraKitConfig` and the 3 weapon `ParticleEmitter`s (`RoseSwordGlow`, `IceFrostGlow`, `LeafMineGlow`), eliminating all `Asset type does not match requested type` errors during playtests.
- Verified all 6 upgraded VFX visually in Edit viewport screenshots and tuned base crystal/leaf Y offsets (`1.65`), `IceSnowflake3D` scale (`2.35`), helical `Beam` `CurveSize` (`±3.4`), `CrescentWave` arc transparency (`0.16`), floating mid-air accents, and softer top tornado rings.
- Verified live playtests across `IceTwinBlades`, `LeavesChainMine`, and `RoseSword` with **zero script/VFX errors**. Pre-existing weapon mesh texture warnings on `IceTwinBlade.guard_geom` (`92728491170670`) and `IceTwinBlade.Handle` (`134050999803804`) remain untouched (`No asset content representation found...`).

## 8. Video-Matched 5-Hit Combos — Rose, Ice & Leaves (v4 — 2026-12-23)
- Extracted frames from `Flora_Kit_Sneak_Peek_20MB.mp4` via `ffmpeg` (`15–22s` Rose, `41–48s` Ice, `58–65s` Leaves) and replaced the generic `playComboSwing` with bespoke per-weapon UIverse `ForceField` 5-hit combos in `ReplicatedStorage.Modules.FloraVFX` (`spawnComboArc`, `spawnFinisherBloomShatter`):
  - **`RoseSword`:** Diagonal slash → reverse low sweep → giant vertical double-arc circular slash → wide horizontal crimson-magenta sweep → twin diagonal rings + **giant vertical 3D `RoseBlossom3D` bloom (`7.6` studs) → 8-piece tumbling rose/petal shatter**.
  - **`IceTwinBlades`:** Right cyan/white slash + star cross-mark → reverse left diagonal slash → 360° dual-blade twin orbital `HaloRibbon` rings → `TwinCrossSlash` + sleek frost lance → **towering overhead `∩` cleave arch + giant vertical 3D `IceSnowflake3D` (`7.6` studs) → 8-piece `IceCrystal3D`/`IceSnowflake3D` shatter**.
  - **`LeavesChainMine`:** Right diagonal chain sweep → giant vertical emerald overhead whip `∩` arch → horizontal neon-lime chain whip lance → jumping overhead whirl wind-up → **towering overhead `∩` crush arch + giant vertical 3D `LotusBlossom3D` (`7.8` studs) → 8-piece `EmeraldLeaf3D`/`LotusBlossom3D` shatter**.
- Updated `Module.spawnShockRing` from blown-out `Neon` to crisp translucent `ForceField` (`TorusRing` `0.14` + `DetailedWave` `0.26`) so ground rings match the glass Fresnel aesthetic across all combos, dashes, and skills.
- Updated `FloraAnimController.lua` `Combo2..5` poses per weapon (Leaves Hit 2 overhead whip, Ice Hit 3 twin orbital spin, Leaves Hit 3 lance thrust, Leaves Hit 4 skyward wind-up lift, Ice/Leaves Hit 5 double-hand overhead crush slam, Rose Hit 3 vertical cleave & Hit 5 lunge).
- Improved combo chaining reliability: `WeaponController.lua` `COMBO_RESET_SECONDS` `1.05 → 1.35`, Hit 5 finisher SFX (`HeavyCleave`) & shake (`0.42`); `WeaponService.lua` lowered server basic cooldown gate for Flora kits (`0.24 → 0.17`) so `IceTwinBlades`'s `0.21s` hits never drop server-side.
- Playtested full `1/5 → 2/5 → 3/5 → 4/5 → 5/5` chains live on all 3 weapons (`RoseSword`, `IceTwinBlades`, `LeavesChainMine`) with zero script/VFX errors and verified Hit 5 finishers visually in live `Client` screenshots.

