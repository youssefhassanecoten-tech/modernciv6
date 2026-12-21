# Broken Arrow x Civilization VI (Android / Netflix build) — injected overhaul

Android-friendly data injection of Broken Arrow style modern warfare into
Sid Meier's Civilization VI (Netflix edition, v1.2.5, arm64).
No APK patching, no mod-manager needed: everything ships inside a rebuilt
`overlay.zip` (exact byte size of the original: 22,129,130 bytes) that the
game layers over its OBB data.

## What is live

* **76 units** (38 USA / 38 Russia) across Modern, Atomic and Information eras
  - Tank branches (3 per era per faction): **Heavy Tank** (+12 CS vs tanks),
    **Light Tank** (attacks twice), **Armoured Vehicle** (+10 CS vs infantry)
  - Infantry, Special Forces (para-drop, stealth), MG teams, ATGM teams
  - **Air defence split**: Long-range SAM (Patriot / S-300V4 / S-400) and
    short-range SHORAD (PIVADS / Shilka / Tunguska / MADIS)
  - SPG chain, MLRS chain, recon vehicles + armed drones, helicopters,
    fighters, bombers, and **conventional (non-nuclear) missile batteries**
    (ATACMS / Tochka-U -> HIMARS / Iskander-M -> HIMARS PrSM / Iskander-K),
    based like aircraft at airstrips/aerodromes
* **Factions** by real-life alignment (27 USA / 15 Russia, `tools/factions.py`):
  shared traits `TRAIT_FACTION_USA` / `TRAIT_FACTION_RUSSIA` gate every unit.
  Vanilla unique units (Redcoat, Sea Dog, ...) stay factionless.
* **Abilities / auras**: combined-arms auras (Armor Support, Infantry Screen),
  drone-link range bonuses (+2/+3/+4 ground, +3/+4/+5 air & missile artillery),
  RU "Integrated Air Defense" doctrine, US extended aircraft range
* **19 buildings** in Aerodrome, Encampment, Industrial Zone, Campus,
  Commercial Hub, City Center, Harbor and Government Plaza
  (incl. **National Command Authority**) with costs, upkeep, yields,
  Great Person points and outer-defence values (`docs/ROSTER.md`)
* **Custom Broken Arrow icons**: 71 BA silhouettes in 5 DDS atlases
  (`ICON_ATLAS_BA_UNITS`, 8x9 grid) injected as loose DDS via the overlay
* **Art definitions**: 70+ cloned unit art entries in `Base/ArtDefs/Units.artdef`
* Vanilla Tank/Modern Armor/Infantry/... are removed from the build lists via
  `CanTrain=0` updates; all text in English (Types_Text / Units_Text)

## Layout

```
tools/             generators: factions.py, roster.py, abilities.py, buildings_data.py,
                   build_v2.py (main builder), make_icons.py, extract_ba_icons.py,
                   local_db.py (SQLite validation), progress.py (live status board)
build/             overlay_modified.zip (padded to 22,129,130 bytes), icons/
reference/         extracted Civ VI data, Broken Arrow icons & localisation
mod/               early mod-folder attempt (not used by the Netflix build)
docs/ROSTER.md     auto-generated roster + buildings sheet
status.html/.json  live progress board (auto-refresh)
D:\civ6_phone\     untouched originals pulled from the phone (restore source)
```

## Rebuild

```
python tools/make_icons.py        # silhouettes -> DDS atlases
python tools/build_v2.py          # builds build/overlay_modified.zip
python tools/local_db.py          # optional SQLite schema validation
```

## Deploy / restore

Phone: `192.168.1.170:39669` (wireless adb, paired).

Push build:   `adb -s 192.168.1.170:39669 push build\overlay_modified.zip /sdcard/Android/obb/com.netflix.NGP.Civilization6/overlay.zip`
Restore stock: push `D:\civ6_phone\com.netflix.NGP.Civilization6\overlay.zip` to the same path
(MD5 `59DC2BF8291022FE940C9D3C59AE683B`). The four big OBBs on the phone are untouched.

The overlay reloads only after a force-stop + relaunch of Civ VI.

## Notes & known gaps

* Building special effects that need advanced modifier wiring (production %
  toward unit tags, trained-unit buffs, air slots, airlift, bunker shelter)
  are described in text but not yet wired into modifiers.
* Branch promotion trees / Exoskeleton tree not yet added.
* Advanced Runway / Advanced Field Runway improvements not yet implemented.
* Artdefs are in place and load; visual check requires a BA unit on the map.
* Overlay budget: trimmed unused localized Australia hotfix voice wems and one
  scenario-only fallback art BLP to fit icons (2.8 MB) + artdef.
