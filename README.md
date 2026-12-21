# Broken Arrow x Civilization VI — modernCIV

Two builds from one data source:

| Build | What it is | Status |
|---|---|---|
| **Android / Netflix edition** | `build/overlay_modified.zip` — a byte-exact rebuilt `overlay.zip` (22,129,130 bytes) layered over the stock OBBs; no APK/OBB patching | Live-tested on phone (OnePlus, Civ VI Netflix v1.2.5) |
| **PC (desktop Civ VI)** | `build/modernCIV/` + `build/modernCIV_pc.zip` — normal Gathering Storm mod folder (`UpdateDatabase` / `UpdateText` / `UpdateIcons` / `UpdateArt` / `ImportFiles`) | Generated + SQLite-validated; awaiting first run on a PC Civ VI install |

## Content (both builds)

* **80 units** (40 USA / 40 Russia) across Modern → Information eras:
  * 3 tank branches: **Heavy Tank**, **Light Tank**, **Armoured Vehicle**
  * Infantry, Special Forces (paradrop/stealth), ATGM teams, **3-tier Ranged machine-gun line** (Range 2, Ranged promotion class)
  * Air defence split: Long-range **SAM** + short-range **SHORAD**
  * **SPG** (shell) and **MLRS** (rocket) artillery chains
  * Recon vehicles, armed drones, attack helicopters, fighters, bombers
  * 6 **conventional (non-nuclear) missile batteries**: ATACMS → HIMARS → HIMARS PrSM / Tochka-U → Iskander-M → Iskander-K
* **Factions by real-life alignment** (`tools/factions.py` / `factions.json`): 27 USA / 15 Russia. Shared traits `TRAIT_FACTION_USA` / `TRAIT_FACTION_RUSSIA` gate every BA unit; vanilla unique units stay factionless.
* **26 → 30 abilities** including combined-arms auras (Armor Support, Infantry Screen), drone-link range tiers (+2/+3/+4 ground, +3/+4/+5 air/missile artillery), US extended aircraft range, Russian Integrated Air Defense & cheaper rockets, ATGM, MG anti-infantry, SAM/SHORAD, info abilities; building refits: Tank Factory +50% XP, JTF Barracks +6 CS & paradrop, Helifactory +2 Move & +12 CS, Advanced Aircraft +1 Range & +12 CS, Radar School +1 Sight, National Command +50% XP for infantry/armour, Robotics Center Exoskeleton promotion.
* **19 buildings** across Aerodrome, Encampment, Industrial Zone, Campus, Commercial Hub, City Center, Harbor and Government Plaza — with **custom building icons** (`ICON_ATLAS_BA_BUILDINGS`) and cloned district building artdefs. Wired effects: era-scoped production discounts toward the actual BA promotion classes, air slots (Drone Control Center +2), trained-unit refits, +1 Oil / +1 Aluminum resource imports, trade-route gold & capacity, city ranged strike, National Command Authority (+1 Military policy slot, +25% BA production).
* **3 buildable field improvements** (`Improvements.xml` + icon + ArtDef): **Launch Pad** (Rocketry, +1 air slot for conventional missiles), **Field Helipad** (Synthetic Materials, +1 air slot, cargo-lift endpoint), **Advanced Field Runway** (Robotics, +4 air slots, cargo-lift endpoint); all built by Military Engineer. Airlift missions / launch-pad-only enforcement are scripted features still pending.
* **SPG / MLRS split**: SPG = single-target heavy shell (Bombard 100 → 116 → 134, can move and fire); MLRS = rocket barrage (Bombard halved to 46 → 52 → 59 and `CLASS_SIEGE_SETUP` so it cannot fire after moving; scripted area burn/reload pending).
* **3-tier Ranged machine-gun line** per faction (`PROMOTION_CLASS_RANGED`, Range 2): M60 → M240 → M250 NGSW-AR and PKM → PKP Pecheneg → Kord.
* **5 dedicated promotion classes + 29 promotions**: Heavy Tank, Light Tank, Armoured Vehicle, Infantry + **Exoskeleton** tree (Assault / Juggernaut / Recon), Conventional Missile Battery.
* **Broken Arrow icons**: 71 silhouettes packed into 5 DDS atlases (12×6 block-aligned grid, fixed DXT sizing) at 80/50/38/32/22 px; **19 custom white-glyph building icons** in 6 DDS atlases (128/80/50/38/32/22 px, 8×4 grid).
* **Unit ArtDefs**: 80 cloned `Units.artdef` elements mapped to differentiated vanilla rigs (heavy tanks → Modern Armor, light tanks → Tank, armoured vehicles → Mechanized Infantry, recon → Supply Convoy, etc.); **19 cloned `Buildings.artdef` elements** give the new buildings themed district models.
* Vanilla modern units (Tank, Modern Armor, Infantry, Mech Infantry, AT Crew, Modern AT, Machine Gun, AA Gun, Mobile SAM, Spec Ops, Artillery, Rocket Artillery, Observation Balloon, Drone, Helicopter, Fighter, Jet Fighter, Bomber, Jet Bomber) are disabled via `CanTrain=false`.

## Mobile overlay specifics

* Overlay file must stay **exactly 22,129,130 bytes** (padded with `_overlay_pad.bin`; 16 stock hotfix entries dropped to make room: unused Australia localized hotfix audio + Poland scenario fallback art).
* Injecting files: patched gameplay XML (`Units`, `UnitAbilities`, `UnitPromotions`, `Civilizations`, `Buildings`), 6 text files, 3 icon XMLs per platform, `Base/ArtDefs/Units.artdef`, `Base/ArtDefs/Buildings.artdef`, plus 11 new DDS atlases (5 unit + 6 building icons).
* `Civ6Common.lua` (Base/Phone/Tablet) patched so loading screens only list each civ's own exclusive units, not all 40 faction units.
* Validation: `python tools/local_db.py` → **0 row-level SQL errors** on our rows.

## Layout

```
tools/          generators: roster.py, abilities.py, buildings_data.py, factions.py,
                build_v2.py (Android overlay), build_pc.py (PC mod), make_icons.py,
                gen_doc.py, local_db.py (SQLite validation), progress.py, ts_proxy.py (local Tailscale forwarder)
build/          overlay_modified.zip, modernCIV/ (PC mod folder), modernCIV_pc.zip, icons/
reference/      extracted Civ VI data, Broken Arrow icons & localisation (git-ignored, not redistributed)
docs/           ROSTER.md, PC_VERSION.md
status.html/json live progress board
D:\civ6_phone\  pristine OBB/overlay originals pulled from the phone (restore source)
```

## Rebuild

```powershell
python tools\make_icons.py          # unit silhouettes -> DDS atlases (12x6 grid)
python tools\make_building_icons.py # 19 custom building glyph icons -> DDS atlases (8x4 grid)
python tools\build_v2.py       # Android overlay -> build\overlay_modified.zip
python tools\build_pc.py       # PC mod -> build\modernCIV\ + build\modernCIV_pc.zip
python tools\gen_doc.py        # docs\ROSTER.md
python tools\local_db.py       # validate overlay rows
python tools\local_db.py --pc  # validate PC mod UpdateDatabase action
```

Note: `build_v2.py`, `build_pc.py`, icon extraction and `local_db.py` read the
reference data from `reference/civ6/` and the phone OBB backup at
`D:\civ6_phone\com.netflix.NGP.Civilization6\`; those folders are not in git.

## GitHub Releases

* **Phone update bundle `v0.4.1-phone-preview`** / **PC mod preview `v0.3.1-pc-preview`** — latest icon fixes, custom building/improvement icons & artdefs, SPG/MLRS rework, full building refits:
  https://github.com/youssefhassanecoten-tech/modernciv6/releases
* Earlier: `v0.4.0-phone-preview`, `v0.3.0-pc-preview`, `v0.3.0-phone-preview`, `v0.2.0-pc-preview`.

## Deploy (Android phone, when reachable)

```powershell
adb -s 192.168.1.170:39669 push build\overlay_modified.zip /sdcard/Android/obb/com.netflix.NGP.Civilization6/overlay.zip
adb -s 192.168.1.170:39669 shell chmod 666 /sdcard/Android/obb/com.netflix.NGP.Civilization6/overlay.zip
```
Force-stop and relaunch Civ VI after pushing. Stock rollback is the original
`D:\civ6_phone\com.netflix.NGP.Civilization6\overlay.zip` (MD5 `59DC2BF8291022FE940C9D3C59AE683B`).

## Custom 3D model pipeline (in progress)

Proof-of-concept pipeline is working on the build PC:

1. **FreeCAD 1.1.3** (`FreeCADCmd.exe`, Python) builds parametric low-poly hard-surface models via `tools/cad/build_models.py` → `build/cad/*.FCStd` + `.stl` + `.glb`.
2. **Blender 5.3.1** + **Civ6ModelTool** add-on (bundled Firaxis/Granny DLLs) imports the mesh, adds UVs/armature/material/texture, and exports Civ VI assets:
   - **Unit:** `HIMARS_Geo.fgx` (447 KB) + `.geo`, `HIMARS_Ast.ast`, `HIMARS_Mat.mtl`, `himars_basecolor.dds` + `.tex` — `tools/cad/blender_export_full.py`
   - **Unit animations:** `himars_ast_idle_a`, `himars_ast_run_a`, `himars_ast_death_a` → `.anm` + `.fgx` in `Animations/`, bound into a complete `HIMARS_Ast.ast` (5 KB) — `tools/cad/blender_export_anim.py`
   - **Buildings (static LandmarkModel):** Bunker + Helipad `.fgx`, `.ast` (`Landmark` / `Standard_Landmark`), `.mtl`, `.dds` + `.tex` — `tools/cad/blender_export_building.py`
   - Outputs live in `build/civ6_export/{HIMARS,Bunker,Helipad}_Test/` (generated, git-ignored).
3. Remaining stages: Landmarks/Units ArtDef entries, cooking/packaging into a mod asset library (`AssetEditor`), and in-game verification on PC Civ VI.

First concept models (`docs/previews/`):

| HIMARS launcher truck | Command bunker | Forward helipad |
|---|---|---|
| ![HIMARS](docs/previews/himars_preview.png) | ![Bunker](docs/previews/bunker_preview.png) | ![Helipad](docs/previews/helipad_preview.png) |

| Main battle tank | IFV | Attack helicopter | Fighter jet |
|---|---|---|---|
| ![MBT](docs/previews/mbt_preview.png) | ![IFV](docs/previews/ifv_preview.png) | ![Attack helicopter](docs/previews/attack_heli_preview.png) | ![Fighter](docs/previews/fighter_preview.png) |

All 5 unit concept models export with `tools/cad/blender_export_unit.py` (geometry + material + DDS + IDLE/RUN/DEATH animations + `.ast`).

Rebuild CAD models:
```powershell
& "C:\Users\yousef\AppData\Local\Programs\FreeCAD 1.1\bin\FreeCADCmd.exe" tools\cad\build_models.py
python tools\cad\stl_preview.py build\cad
& "C:\Users\yousef\AppData\Local\Programs\FreeCAD 1.1\bin\FreeCADCmd.exe" tools\cad\build_models_extra.py
python tools\cad\stl_preview.py build\cad
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python tools\cad\blender_export_unit.py -- mbt mbt_basecolor.png MBT
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python tools\cad\blender_export_building.py -- helipad
```

## Standalone `modernCIV` bundle (local, `release\modernCIV\`)

* `modernCIV.apk` — rebranded + re-signed APK (app label **modernCIV**, new launcher icons; same package id `com.netflix.NGP.Civilization6` v1.2.5-netflix; signed with the new `modernCIV` key). Built from the original `Civ VI.apk` with apktool 3.0.3 + zipalign + apksigner.
* `overlay.zip` — latest modded overlay (22,129,130 bytes); `modernCIV_obb.zip` — complete OBB bundle (5.52 GB: four original OBBs + overlay.zip under `com.netflix.NGP.Civilization6/`).
* `SHA256.txt`, `INSTALL.txt` (must uninstall the original Netflix Civ VI first because of the signature change; OBB folder + overlay.zip required; Netflix SDK signature check on the re-signed build is NOT device-tested yet).
* Kept local only (not uploaded to public GitHub; contains the full game APK).

## PC install

Copy `build\modernCIV` to `Documents\My Games\Sid Meier's Civilization VI\Mods\`,
enable it in Additional Content, and start/load a Gathering Storm ruleset game.
See `docs/PC_VERSION.md`.

## Known gaps / next work

* **PC mod first-run test** in desktop Civ VI (packaging untested here; data rows validated).
* New authored 3D meshes (beyond re-mapping the closest vanilla rigs) require a Granny `.gr2` art pipeline and are not produced by the data generator.
* Airfield/helipad/runway improvements + cargo-lift gameplay scripts, Launch Pad missile basing.
* MLRS/SPG rework: SPG higher single-target Bombard, MLRS half Bombard + scripted area burn, reload, move-and-fire rules.
* Production list collapsible category tabs (phone `ProductionPanel.lua` override).
* Remaining building magnitudes (+45%/+40%/+60%/+20% CS refits, upkeep-free aircraft, Bunker nuclear shelter, Advanced Runway yields/trade).
* Composite attack animation experiments and a full in-game QA pass (BA unit 3D models, promotions, improvements) once the phone is back on ADB.
* `release\modernCIV\` APK/OBB bundle for the Netflix Android build (no phone push) + GitHub Release assets.
