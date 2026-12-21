# modernCIV — PC (desktop Civilization VI) mod

Built by `tools/build_pc.py` from the same data modules as the Android overlay
(`roster.py`, `abilities.py`, `buildings_data.py`).

## Outputs

| Path | What it is |
|---|---|
| `build/modernCIV/` | Ready-to-copy mod folder |
| `build/modernCIV_pc.zip` | Zip of the folder (top-level `modernCIV/`) |

## Install (Sid Meier's Civilization VI on Windows)

1. Run `python tools/build_pc.py` (or use the prebuilt `build/modernCIV_pc.zip`).
2. Copy the **`modernCIV`** folder into:
   `Documents\My Games\Sid Meier's Civilization VI\Mods\`
   (so the path is `...\Mods\modernCIV\modernCIV.modinfo`).
3. Launch Civ VI → **Additional Content** → enable **modernCIV: Broken Arrow Warfare**.
4. Start or load a **Gathering Storm (Expansion 2)** ruleset game.

The mod's ActionCriteria targets `RULESET_EXPANSION_2` only because the roster
uses Gathering Storm resources (Aluminum) and techs. DLC-civilization faction
links (Australia, Aztec, Indonesia/Khmer, Macedon/Persia, Nubia, Poland) are in
a separate `UpdateDatabase` action gated by `ModInUse` so the mod still loads
without those DLCs.

## What is inside

| File | Contents |
|---|---|
| `modernCIV.modinfo` | Mod manifest, actions, criteria, mod text |
| `Data/BA_Database.xml` | 2,529 rows: 80 units, 19 buildings, 3 improvements, 30 abilities, 5 promotion classes + 29 promotions, traits, modifier/requirement wiring, vanilla-unit disable updates |
| `Data/BA_DLC_CivTraits.xml` | Faction trait links for DLC civilizations (gated) |
| `Data/BA_Text.xml` | 331 English text rows (`BaseGameText`) |
| `Data/BA_Icons.xml` | Icon atlas rows for 5 BA unit DDS atlases + 6 custom building icon atlases + definitions |
| `Icons/BA_Units{80,50,38,32,22}.dds` | Broken Arrow silhouette icon atlases (12×6 block-aligned grid) |
| `Icons/BA_Buildings{128,80,50,38,32,22}.dds` | 19 custom modernCIV building glyph icons (8×4 grid) |
| `Scripts/ModernCIV.lua` | Experimental gameplay script: MLRS rocket-barrage area burn/splash + reload property (wired via `AddGameplayScripts`; PC in-game test pending) |
| `ArtDefs/Units.artdef` + `ArtDefs/Buildings.artdef` + `ArtDefs/Improvements.artdef` + `modernCIV.dep` | 80 unit + 19 building + 3 improvement ArtDef elements (differentiated vanilla rigs/buildings/improvements) loaded via `UpdateArt` |
| `Text/BA_Text.xml` | Localized names/descriptions of units, abilities, buildings, promotions, traits |

## Roster changes in this build

* 80 units (40 USA / 40 Russia): added a proper 3-tier **Ranged** promotion-class
  machine-gun line per faction (Range 2, RangedCombat 78 → 88 → 98):
  * USA: M60 Machine Gun Team → M240 Machine Gun Team → M250 NGSW-AR Team
  * Russia: PKM Machine Gun Team → PKP Pecheneg Team → Kord Machine Gun Team
  These replace the earlier single Support-class MG team; vanilla Machine Gun
  stays disabled via `CanTrain=false`.

## Validation done on the build machine (no Civ VI PC installed here)

* `python tools/local_db.py --pc` loads the base game XML into the SQLite
  schema harness and applies `Data/BA_Database.xml` + `Data/BA_DLC_CivTraits.xml`:
  **0 new SQL errors** on our rows.
* Every generated file parses as XML.
* The same row data is live-tested on Android (overlay build); the PC packaging
  itself (modinfo actions, ArtDefs/`.dep`, icon import paths) still needs a
  first run in desktop Civ VI — report any loading-screen / database errors and
  they can be fixed quickly.

## Not yet ported to PC

* Airfield/helipad/runway improvements + cargo-lift gameplay scripts
* MLRS/SPG barrage rework script
* Production-panel collapsible category tabs (UI Lua)
* Loading-screen unique-unit filter (`Civ6Common.lua` overlay patch on Android;
  PC UI file differs from the Android copy, so it is left out until tested)
* Composite attack animation experiments
