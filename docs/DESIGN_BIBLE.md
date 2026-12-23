# SOUL LEVELING (*Solo Arise*) — Game Design Bible

> **Live Source Audit:** Generated directly from Roblox Studio (`SOUL LEVELING`, Place ID `82735113397931`, Universe ID `10790492548`) and workspace asset pipeline (`c:\Users\pc\OneDrive\Desktop\roblox soul leveling`).  
> **Document Role:** Single source of truth for game vision, architecture, combat, progression, economy, assets, and roadmap.

---

## 1. Game Identity & High Concept

| Field | Value |
| :--- | :--- |
| **Game Title** | **SOUL LEVELING** (internal codename: *Solo Arise*) |
| **Genre** | Action RPG / Gate-Raiding Hunter Simulator (Solo Leveling inspired) |
| **Platform** | Roblox (PC + Mobile ready; Studio Edit verified) |
| **Place / Universe ID** | `82735113397931` / `10790492548` |
| **Local Place File** | `soul leveling v1.rbxl` |
| **Player Fantasy** | Start as an E-Rank Hunter with an iron blade in a twilight Monarch Plaza, raid progressively deadlier Elemental Gates (Lava → Ice → Forest → Water → Void), slay elites/sub-bosses/final bosses, forge iconic Hunter weapons, hatch rare vessels, and duel rivals in the PvP Colosseum. |

### Core Design Pillars
1. **Snappy Anime Action Combat** — Responsive 3-hit M1 combo, directional lunges, `0.045s` hit-stop freeze frames, camera shake, impact sparks, and a `Q` dash with i-frames.
2. **Escalating Gate Progression** — Five elemental realms separated in world space (`1,800` studs apart along X), each with 5 combat zones, Normal/Elite/Sub-Boss enemies, and a gated Final Boss raid.
3. **Deep Multi-Currency Progression** — Coins, Cash, Gems, Shards, 5 Elemental Fragments, 5 Boss Materials, and 11 tiered Dragon Ores powering weapons, upgrades, and future crafting.
4. **High-Contrast Dark Fantasy Visuals** — Locked anime twilight sky, glowing neon rune gates, obsidian ruins, Bloom + `SystemGradeColor` post-processing, and custom Blender-sculpted HD assets.
5. **Social Competition & Co-op** — Solo / Duo / Squad boss raid queues & party invites, plus a full PvP Colosseum with direct challenges, matchmaking queue, and live spectating.

> [!IMPORTANT]
> **Current Build State (Honest Audit):** The Pet/Companion **equip, upgrade, lock, delete, stat-upgrade, and awaken** server handlers are currently disabled in `ServerScriptService.Bootstrap` (`-- Pet system removed`), and `AdminService` mocks `PetService`. However, `PetConfig`, `EggService`, `EggShopUI`, `HatchCinematicController`, 3 HD pet models (`VoidCrystalRhino`, `MagmaLionMonarch`, `LunarButterflyLynx`), and 3 active Coin Eggs remain live in the place. See Section 13 for the recommended unification decision.

---

## 2. Core Gameplay Loop

```mermaid
flowchart TD
    A["Monarch Plaza Hub (Lobby)"] --> B["Farm Coin Nodes (16 nodes) & Starter Chest"]
    A --> C["Egg Shop (Hatch Vessels)"]
    A --> D["Weapon Forge (Buy / Equip / Upgrade)"]
    A --> E["PvP Colosseum (Queue / Challenge / Spectate)"]
    B --> F["Enter Elemental Gate (Lava -> Ice -> Forest -> Water -> Void)"]
    D --> F
    F --> G["Clear World Zones (Normal / Elite / Sub-Bosses)"]
    G --> H["Collect Coins, Cash, Shards, Fragments, Cores & Dragon Ores"]
    G --> I["Raid Final Boss Stage (Solo / Duo / Squad | Easy to Mythical)"]
    I --> J["Boss Drop Chance: Weapons, Bonus Eggs, Boss Materials, Rare Ores"]
    H --> D
    J --> D
    J --> F
    E --> K["Win PvP: 750 Coins, 25 Pts, 0.5% Titan Egg"]
    K --> A
```

---

## 3. Technical Architecture

### 3.1 Client–Server Overview
- **Server (`ServerScriptService`)**: Authoritative state, DataStore persistence (`PlayerDataService`), combat validation, damage calculation, economy/currency mutations, queues, PvP state machine, and anti-spam rate limiting (`0.12s` on non-combat actions; unrestricted for `WeaponAttack` and `PlayerDash` which have their own cooldowns).
- **Client (`StarterPlayer.StarterPlayerScripts`)**: UI rendering & modal locking, local VFX/SFX/hit-stop/lunge juice, input handling, world enemy visuals, climate/lighting lock, and sound management.
- **Shared (`ReplicatedStorage`)**: Strict Luau configs (`Config/*`), shared types/helpers (`Shared/*`), VFX/camera/UI juice modules (`Modules/*`), 3D asset folders (`Assets/*`), and centralized `RemoteEvent` registry (`Remotes.lua`).

### 3.2 Server Services (`ServerScriptService.Services`)

| Service | Responsibility |
| :--- | :--- |
| `Bootstrap` (Script) | Initializes `Remotes` + all services in order, routes `RequestAction`, applies `WalkSpeed = 22`. |
| `PlayerDataService` | Profile loading, saving, `markDirty`, `replicate`, auto-save (`60s` interval). |
| `CurrencyService` | Manages `Coins`, `Cash`, `Gems`, `Shards`, `Fragments`, `BossMaterials`, `DragonOres`, and syncs to client. |
| `EggService` | Handles `HatchEgg` rolls with luck scaling and pet granting. |
| `CoinNodeService` | Manages 16 lobby `CoinNodes` (`CoinNode_1`..`CoinNode_16`) harvesting & respawns. |
| `RewardService` | Centralized reward payout calculations & bonus rolls. |
| `StageService` | Boss raid queues (`Solo`/`Duo`/`Squad`), party invites, difficulty/modifier selection, room teleportation. |
| `CombatService` | Instanced Final Boss combat loop, phases, telegraph attacks, `SkipBossIntro`. |
| `WorldService` | Manages the 5 elemental worlds, unlock gates, `EnterWorld`, and `ReturnToHub`. |
| `WorldCombatService` | Open-world enemy spawning, aggro, AI, respawn timers, and zone loot. |
| `PvPService` | 1v1 Colosseum queue, direct challenges, match confirmation, arena cloning (`ServerStorage.ArenaTemplates.PvPArena`), spectating, rewards. |
| `WeaponService` | `BuyWeapon`, `EquipWeapon`, `UpgradeWeapon`, `WeaponAttack`, `PlayerDash` validation & damage. |
| `AdminService` | Owner-only (`CreatorId` or Studio) debug commands via `AdminAction`. |

### 3.3 Client Scripts & Controllers (`StarterPlayer.StarterPlayerScripts`)

**Top-level LocalScripts:**
- `ClientBootstrap` — Initializes all 14 controllers, wires `UITheme.OnModalStateChanged` → `WeaponController.setModalBlocked`, handles `StateSync` (`FullProfile` & `Currencies`).
- `ActionCombatController` — 3-hit M1 combo, `0.045s` hit-stop, directional lunge, `Q` dash with i-frames (`1.35s` CD).
- `UIJuiceBootstrap` — Global UI micro-animations and hover/click juice.
- `CombatJuiceBootstrap` — Combat feedback wiring.
- `NightLightingLock` — Enforces twilight/night atmosphere aesthetic.
- `DmgNumsToggleUI` — Toggle button for floating damage numbers.

**Controllers (`Controllers/`):**
- `UITheme`, `SoundController`, `HudController`, `EggShopController`, `HatchCinematicController`, `MetaPanelsController` (`Upgrades`, `Index`, `Settings`), `RigAnimator`, `ClimateController`, `AdminController`, `WorldCombatController`, `WorldEnemyVisualController`, `PvPController`, `WeaponController`, `WeaponHudController`.

### 3.4 Shared Modules (`ReplicatedStorage`)

- **Config (`Config/`):** `EconomyConfig`, `StageConfig`, `EggConfig`, `PetConfig`, `WeaponConfig`, `WorldConfig`, `RarityConfig`, `AudioConfig`, `CreatureVFXConfig`, `UIAssets`.
- **Shared (`Shared/`):** `Types`, `Formatters`, `RngUtils`, `CreatureProfiles`, `WeaponModelBuilder`.
- **Modules (`Modules/`):** `UIJuice`, `CameraShake`, `CombatVFX`.

### 3.5 Network Contract (`ReplicatedStorage.Remotes`)

All 11 `RemoteEvent` channels initialized by `Remotes.initServer()`:
`StateSync`, `RequestAction`, `HatchResult`, `CombatEvent`, `WorldCombatEvent`, `StageQueueUpdate`, `ToastNotify`, `EquippedRosterSync`, `PvPEvent`, `WeaponEvent`, `StageInvite`.

**`RequestAction` Active Action Catalog:**

| Category | Actions | Status |
| :--- | :--- | :--- |
| **Combat** | `WeaponAttack`, `PlayerDash`, `SkipBossIntro` | Active |
| **Weapons** | `BuyWeapon`, `EquipWeapon`, `UpgradeWeapon` | Active |
| **Worlds** | `EnterWorld`, `ReturnToHub` | Active |
| **Boss Stages** | `EnterStage`, `DirectEnterStage`, `RespondStageInvite`, `CancelStageInvite`, `LeaveQueue`, `StartQueue`, `ReturnToLobby` | Active |
| **PvP** | `DirectStartPvP`, `JoinPvPQueue`, `LeavePvPQueue`, `ChallengePvP`, `RespondPvPChallenge`, `ConfirmPvPMatch`, `SpectatePvPMatch`, `LeavePvPMatch`, `RequestPvPState` | Active |
| **Eggs** | `HatchEgg` | Active |
| **Admin** | `AdminAction` (Owner / Studio only) | Active |
| **Legacy Pet/Meta** | `EquipPet`, `UnequipPet`, `EquipBest`, `ToggleLockPet`, `DeletePet`, `UpgradePet`, `UpgradePetStat`, `AwakenPet`, `BuyUpgrade`, `UpdateSetting`, `ClaimStarterChest` | **Stubbed / Disabled** in `Bootstrap` |

### 3.6 Player Data Schema (`Shared.Types.PlayerProfile`)
- **Currencies:** `Coins`, `Cash`, `Gems`, `Shards`
- **Material Inventories:** `Fragments`, `BossMaterials`, `DragonOres`, `EggInventory`
- **Combat Gear:** `OwnedWeapons`, `EquippedWeaponId`, `WeaponUpgrades`
- **Progression:** `UnlockedStages`, `UnlockedWorlds`, `WorldMastery`, `BossDefeats`, `IndexDiscovered`
- **Social / PvP:** `PvPStats` (`Wins`, `Losses`, `PvPPoints`, `TitanEggsWon`)
- **Account Upgrades:** `EquipSlots`, `PetStorage`, `LuckLevel`, `CoinBoostLevel`, `DamageBoostLevel`
- **Pets (retained schema):** `Pets`, `EquippedUids`
- **Meta & Settings:** `Settings` (Sound, Music, Lobby/Boss Music, Volumes, `ReducedMotion`, `ShowMyPets`, `ShowOtherPets`), `StarterChestClaimedAt`

---

## 4. Combat & Action System

| Mechanic | Exact Parameters (`ActionCombatController` & `Bootstrap`) |
| :--- | :--- |
| **Default WalkSpeed** | `22` studs/sec |
| **M1 Combo** | 3-hit combo (`comboStep = 1 → 2 → 3` finisher) |
| **Swing Cooldown** | `0.24s` (combo resets after `1.05s` idle) |
| **Directional Lunge** | Step 1: `20` speed (`0.10s`) · Step 2: `24` speed (`0.10s`) · Step 3 Finisher: `38` speed (`0.16s`) |
| **Hit-Stop** | `0.045s` brief anchor freeze for crunchy anime impact feel |
| **Heavy Attack** | `2.5×` damage multiplier · `3.0s` cooldown (per weapon) |
| **Dash / Dodge (`Q` + Mobile)** | `68` speed lunge for `0.18s`, `0.28s` `IsDashing` i-frame window, `1.35s` cooldown, cyan sparks + camera shake (`0.22`, `0.12s`) + whoosh SFX |
| **Slash SFX** | Pitch shifts by combo step (`1.25` → `1.42` → `0.92`) |
| **Modal Lock** | Opening any UI panel automatically blocks weapon swings via `WeaponController.setModalBlocked(true)` |

**Boss Attack Behaviors Supported (`Shared.Types.BossAttackBehavior`):**
`ClawSwipe`, `Projectile`, `SweepArc`, `TailSweep`, `GroundStomp`, `Shockwave`, `ProjectileRain`, `ArmorPulse`, `HornCharge`, `ConeBreath`, `SpireLine`, `RootSnare`, `SummonWardens`, `VortexPull`, `TidalWave`, `SafeZoneUltimate`.

---

## 5. Weapons Arsenal (10 Weapons)

All weapons support upgrades up to **Rank 20** (`+16%` damage per rank: `BaseDamage × (1 + rank × 0.16)`).  
Upgrade cost scales by `1.42^rank`: base Coin cost `max(200, BaseDamage × 14)`, Cash cost `35%` of Coins, plus Ore requirements starting at Rank 2 (element ore), Rank 6 (`Dragonsteel`), and Rank 12 (`SovereignDragonCore`).

| # | Name | Type | Element | Rarity | Base DMG | Range | Basic CD | Coin Price | Ore Cost | Boss Drop |
| :-: | :--- | :--- | :--- | :--- | :-: | :-: | :-: | :-: | :--- | :--- |
| 1 | **Hunter's Iron Blade** | Sword | Neutral | Common | `18` | `11.0` | `0.60s` | Free | — | Starter |
| 2 | **Ember Cleaver Axe** | Axe | Lava | Rare | `38` | `11.5` | `0.62s` | `1,200` | `3× EmberOre` | Lava (`15%`) |
| 3 | **Magmafang Greatsword** | ElementalSword | Lava | Epic | `68` | `12.5` | `0.60s` | `4,800` | `6× EmberOre` | Lava (`8%`) |
| 4 | **Baruka's Frost Fang** | ElementalSword | Ice | Rare | `95` | `12.0` | `0.58s` | `7,500` | `4× FrostOre` | Ice (`15%`) |
| 5 | **Knight Killer** | Spear | Ice | Epic | `145` | `14.0` | `0.60s` | `18,000` | `7× FrostOre` | Ice (`8%`) |
| 6 | **Kasaka's Venom Fang** | Spear | Forest | Epic | `215` | `14.0` | `0.58s` | `35,000` | `6× NatureOre` | Forest (`14%`) |
| 7 | **Sylvan Monarch Staff** | Staff | Forest | Legendary | `320` | `15.5` | `0.60s` | `75,000` | `4× Dragonsteel` | Forest (`8%`) |
| 8 | **Abyssal Trident** | Spear | Water | Legendary | `480` | `14.5` | `0.58s` | `140,000` | `8× AquaOre` | Water (`12%`) |
| 9 | **Demon King's Daggers** | ElementalSword | Water | Mythic | `720` | `13.0` | `0.56s` | `280,000` | `5× ElementalCrystal` | Water (`7%`) |
| 10 | **Shadow Monarch's Scythe** | Staff | Void | Divine | `1,200` | `16.5` | `0.55s` | `650,000` | `2× SovereignDragonCore` | Void (`8%`) |

---

## 6. Worlds, Gates & Stages (PvE Progression)

Every world sits at `Y = 200, Z = -1800`, spaced `1,800` studs apart on the X axis. Each world features **5 combat zones** (2 Normal zones, 1 Elite stronghold, 2 Sub-Boss sanctums), a Return Portal, and a Final Boss Gate.

| Order | Gate / World | Element | Origin (X, Y, Z) | Req. Power | Rec. Power | Final Boss (`BossId`) | Fragment / Boss Material | Normal / Elite HP | Sub-Boss HP |
| :-: | :--- | :--- | :--- | :-: | :-: | :--- | :--- | :--- | :--- |
| **1** | **Red Gate: Volcanic Caldera** | Lava | `(0, 200, -1800)` | `0` | `120` | *Igris, Infernal Titan* (`LavaTitan`) | `Molten` / `InfernalCore` | `420–880` / `3,200` | `12.5k` / `16k` |
| **2** | **Frost Gate: Glacial Cavern** | Ice | `(1800, 200, -1800)` | `200` | `700` | *Baruka, Frost Warden* (`FrostWarden`) | `Frost` / `FrozenCrown` | `2.4k–4.6k` / `15.5k` | `58k` / `72k` |
| **3** | **Demon Gate: Overgrown Sanctum** | Forest | `(3600, 200, -1800)` | `1,100` | `3,200` | *Vulcan, Forest Sovereign* (`ForestSovereign`) | `Nature` / `AncientSeed` | `11.5k–20.5k` / `68k` | `240k` / `310k` |
| **4** | **Abyssal Gate: Sunken Citadel** | Water | `(5400, 200, -1800)` | `5,500` | `15,000` | *Kargalgan, Abyss Leviathan* (`AbyssLeviathan`) | `Abyssal` / `AbyssalHeart` | `52k–92k` / `320k` | `1.15M` / `1.48M` |
| **5** | **Monarch Gate: Dimensional Rift** | Void | `(7200, 200, -1800)` | `18,000` | `45,000` | *Fractured Aetheron* (`FracturedAetheron`) | `Void` / `FracturedCore` | `220k–390k` / `1.35M` | `4.6M` / `5.8M` |

**Boss Raid Options:**
- **Party Modes:** `Solo` · `Duo` · `Squad` (supports direct party invites via `DirectEnterStage` & `StageInvite`).
- **Difficulty Tiers:** `Easy` · `Medium` · `Hard` · `Mythical`.
- **Stage Egg IDs (reserved in `StageConfig`):** `LavaEgg`, `IceEgg`, `ForestEgg`, `WaterEgg`, `TitanEgg`.

---

## 7. Economy, Currencies & Dragon Ores

### Starting Balances (`EconomyConfig`)
- **Coins:** `500` · **Cash:** `0` · **Gems:** `25` · **Shards:** `15`
- **Starter Chest:** `250` Coins (`300s` cooldown) *(note: `ClaimStarterChest` currently stubbed in `Bootstrap`)*

### Dragon Ores (11 Tiers) & Boss Drop Rates

| Tier | Ores |
| :--- | :--- |
| **Common** (Elemental) | `EmberOre` (Lava), `FrostOre` (Ice), `NatureOre` (Forest), `AquaOre` (Water), `VoidOre` (Void/Divine) |
| **Rare** (Universal) | `Dragonsteel`, `ElementalCrystal`, `AncientDragonstone` |
| **Legendary** (Universal) | `SovereignDragonCore`, `PrimordialDragonstone` |
| **Mythical** (Universal) | `EternalDragonCore` |

| Boss Difficulty | Common | Rare | Legendary | Mythical |
| :--- | :-: | :-: | :-: | :-: |
| **Easy** | `60%` | `5%` | `0.5%` | `0.02%` |
| **Medium** | `75%` | `12%` | `1.5%` | `0.05%` |
| **Hard** | `85%` | `25%` | `4.0%` | `0.15%` |
| **Mythical** | `95%` | `40%` | `10.0%` | `0.50%` |

### Account Upgrades (`EconomyConfig.Upgrades`)

| Upgrade | Currency | Base Cost | Mult | Base → Max | Effect |
| :--- | :--- | :-: | :-: | :-: | :--- |
| `EquipSlots` | Gems | `40` | `2.4×` | `3 → 6` | +1 pet battle slot |
| `PetStorage` | Coins | `400` | `2.2×` | `50 → 250` | +25 inventory capacity |
| `LuckLevel` | Gems | `20` | `1.75×` | `0 → 15` | +20% Rare+ egg hatch luck/lvl |
| `CoinBoostLevel` | Coins | `350` | `1.85×` | `0 → 20` | +15% Coins from bosses & nodes/lvl |
| `DamageBoostLevel` | Coins | `500` | `1.9×` | `0 → 20` | +18% Pet Damage/lvl |

---

## 8. Rarity Tiers, Eggs & Pets

### Rarity System (`RarityConfig`)

| Rarity | Order | Scale | Coin Mult | Hatch Tier | Hatch Duration | Luck Exp |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: |
| **Common** | 1 | `4.1` | `1.0×` | 1 | `1.4s` | `0.00` |
| **Uncommon** | 2 | `4.35` | `1.35×` | 1 | `1.6s` | `0.25` |
| **Rare** | 3 | `4.7` | `2.0×` | 2 | `2.0s` | `0.65` |
| **Epic** | 4 | `5.2` | `3.2×` | 2 | `2.4s` | `0.90` |
| **Legendary** | 5 | `6.0` | `6.0×` | 3 | `3.0s` | `1.15` |
| **Mythic** | 6 | `7.0` | `12.0×` | 4 | `3.6s` | `1.35` |
| **Divine** | 7 | `8.2` | `28.0×` | 5 | `4.3s` | `1.55` |
| **Secret** | 8 | `9.2` | `65.0×` | 6 | `5.0s` | `1.75` |

### Active Eggs (`EggConfig`) & HD Pets (`PetConfig`)

| Egg | Price (Coins) | Element | Guaranteed Pet | Rarity | DMG | HP | ATK SPD | Skill | Coin Mult |
| :--- | :-: | :--- | :--- | :--- | :-: | :-: | :-: | :--- | :-: |
| **Common Egg** | `100` | Void | **Void Crystal Rhino** | Common | `28` | `180` | `1.0` | `VoidBeam` | `1.5×` |
| **Uncommon Egg** | `500` | Lava | **Magma Lion Monarch** | Uncommon | `65` | `260` | `1.2` | `FlameBlast` | `2.6×` |
| **Epic Egg** | `2,500` | Void | **Lunar Butterfly Lynx** | Epic | `195` | `420` | `1.45` | `VoidBeam` | `6.0×` |

> **Pet Stat Progression (defined in `EconomyConfig`):** `Damage` (max 25), `Vitality` (max 20), `AttackSpeed` (max 15), `CritDamage` (max 15), `ElementalMastery` (max 20), `BossSlayer` (max 20), `SkillUpgrade` (max 20), plus **Awakening** up to Tier `5` (`+45%` DMG per tier) and Pet Level up to `100`.

---

## 9. PvP Colosseum

- **Arena Template:** `ServerStorage.ArenaTemplates.PvPArena` (Colosseum floor with `SideAFloor`/`SideBFloor`, 12 rune segments, 6 `ObsidianRuinedPillar`s, 2 `MonarchDungeonGate`s, 6 `ColosseumLight`s, tiered spectator stands, `ReturnPortal`).
- **Match Timing:** `3s` countdown · `90s` match duration.
- **Rewards (`EconomyConfig.PvP`):**
  - **Win:** `750` Coins + `25` PvP Points
  - **Loss:** `200` Coins + `8` PvP Points
  - **Jackpot Drop:** `0.5%` chance for a **Titan Egg**
- **Modes:** Matchmaking Queue (`JoinPvPQueue`), Direct Challenge (`ChallengePvP`), Instant Start (`DirectStartPvP`), Live Spectating (`SpectatePvPMatch`).

---

## 10. UI/UX, Visuals & Lighting

- **ScreenGuis (`StarterGui`):** `MainHUD`, `EggShopUI`, `SettingsUI`.
- **Lighting Stack (`Lighting`):** `AnimeTwilightSky`, `Atmosphere`, `Bloom`, `SunRays`, `SystemGradeColor` (locked via `NightLightingLock`).
- **Accessibility:** `Settings.ReducedMotion` disables/softens motion across `ClimateController`, `HatchCinematicController`, and `RigAnimator`. `DmgNumsToggleUI` lets players toggle damage popups.
- **Audio:** Dedicated `LobbyMusicEnabled`, `BossMusicEnabled`, `MusicVolume`, `SfxVolume`, plus world-specific tracks (`LavaGate`, `IceGate`, `ForestGate`, `WaterGate`, `VoidGate`).

---

## 11. Asset Inventory

### In-Game (`ReplicatedStorage.Assets`)
- **Eggs (14):** `CommonEgg`, `UncommonEgg`, `EpicEgg`, `LavaEgg`, `IceEgg`, `ForestEgg`, `WaterEgg`, `TitanEgg`, `LavaPrimalEgg`, `IcePrimalEgg`, `ForestPrimalEgg`, `WaterPrimalEgg`, `VoidPrimalEgg`, `DivineEgg`.
- **Weapons (10):** `StarterIronBlade`, `EmberCleaverAxe`, `MagmafangGreatsword`, `BarukaFrostDagger`, `KnightKillerBlade`, `KasakaVenomDagger`, `SylvanOathStaff`, `AbyssalTrident`, `DemonKingDaggers`, `ShadowMonarchScythe`.
- **Pets (3):** `VoidCrystalRhino`, `MagmaLionMonarch`, `LunarButterflyLynx`.
- **Environment (10):** `VolcanicBasaltSpire`, `AncientRunestone`, `GlacialMonolith`, `RiftCrystalCluster`, `ManaCrystalVein`, `AbyssalObelisk`, `ShadowExtractionAltar`, `HunterForgeAnvil`, `MonarchDungeonGate`, `ObsidianRuinedPillar`.

### Local Workspace Pipeline (`exports/` & `publish_assets/`)
- Blender source & polished exports: `blender_polish_pipeline.py`, `exports/lunar_butterfly_lynx/`, `exports/magma_lion_dragon/`, `exports/void_crystal_rhino/`, `exports/polished_v1/` (includes `Pet_CelestialFrostSeraph`, `Pet_InfernalTriDragon`, `Pet_SylvanSpiritHydra`, `Pet_VoidKrakenSovereign`, `Egg_DivineEgg`, `Egg_VoidPrimalEgg`, `Weapon_StarterIronBlade`), `exports/renders/` (11 environment prop renders).
- Publish assets: `publish_assets/soul_leveling_icon_512x512.png`, `soul_leveling_thumbnail_1920x1080.{png,jpg}`.

---

## 12. Admin & Debug Commands (`AdminService`)
- Owner-gated (`game.CreatorId`, or any player in Roblox Studio).
- Implemented commands observed: `GrantCurrency` (`+50M` Coins, `+5M` Cash, `+100K` Gems, `+50K` Shards, `+2.5K` all Fragments, `+50` all Boss Cores), `UnlockAllStages`, `UnlockAllPets`, `SpawnAllPets`.

---

## 13. Roadmap & Recommended Next Steps

1. **Resolve Pet System Split:** Decide whether to **(A)** re-enable `PetService` (wiring `EquipPet`, `UpgradePetStat`, `AwakenPet`, and the 4 extra Blender pets in `exports/polished_v1/`), or **(B)** keep combat purely weapon/hunter-focused and cleanly repurpose Eggs/Pets as cosmetic/aura companions or Shadow Extractions (fitting *Solo Leveling* lore!).
2. **Wire Unused Assets:** `11` extra Egg models (`LavaEgg`..`DivineEgg`) exist in `ReplicatedStorage.Assets.Eggs` but only 3 are currently in `EggConfig`. Connect Elemental & Primal Eggs to Gate Boss drops and shops.
3. **Custom Weapon Animations:** All 10 weapons in `WeaponConfig` currently use `EMPTY_ANIMS` (`""`). Author & bind unique R15 `Idle`, `Basic`, `Heavy`, `Equip`, and `Victory` animation IDs.
4. **Re-enable Utility Actions:** Restore `BuyUpgrade`, `UpdateSetting`, and `ClaimStarterChest` in `ServerScriptService.Bootstrap` (they were accidentally bundled into the `-- Pet system removed` early return line!).
5. **Cleanup Legacy Backups:** Once verified, archive/remove `ReplicatedStorage._OLD_ASSETS_BACKUP` to reduce place file bloat and memory usage.
6. **Live Playtest & Balancing Pass:** Validate progression pacing from Red Gate (`0` Req. Power) through Monarch Gate (`18k` Req. Power) and PvP Colosseum edge cases with 2+ players.

---

## 14. Flora Fighting System Update (2026-12-22)
- Added **3 custom Flora Kit weapons** (`RoseSword`, `IceTwinBlades` dual-wield, `LeavesChainMine`) with unique 5-hit combos, Double Jump, anime speedline Dash (`LeftControl` — legacy `Q` dash completely removed), and 5 active skills per weapon (`E`, `Z`, `X`, `C`, `V`/`R`).
- Enemy/boss reactions are wired through the decoupled plug-in **`ReplicatedStorage.Modules.FloraCombatReactions`** so everything stays clean while the 3D artist team finalizes enemy/boss models and activates automatically once they land.
- See [FLORA_COMBAT_MEMORY.md](FLORA_COMBAT_MEMORY.md) for the full architecture, controls, texture IDs, and artist-team handoff checklist.
