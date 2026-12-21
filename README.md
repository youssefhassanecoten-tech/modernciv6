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
* **26 abilities** including combined-arms auras (Armor Support, Infantry Screen), drone-link range tiers (+2/+3/+4 ground, +3/+4/+5 air/missile artillery), US extended aircraft range, Russian Integrated Air Defense & cheaper rockets, ATGM, MG anti-infantry, SAM/SHORAD, info abilities.
* **19 buildings** across Aerodrome, Encampment, Industrial Zone, Campus, Commercial Hub, City Center, Harbor and Government Plaza — with yields, Great Person points, outer defence, production discounts toward unit classes, air slots (Drone Control Center), trained-unit refits (Tank Factory +50% XP, JTF paradrop, Helifactory +2 Move) and National Command Authority (+1 Military policy slot).
* **5 dedicated promotion classes + 29 promotions**: Heavy Tank, Light Tank, Armoured Vehicle, Infantry + **Exoskeleton** tree (Assault / Juggernaut / Recon), Conventional Missile Battery.
* **Broken Arrow icons**: 71 silhouettes packed into 5 DDS atlases (8×9 grid) for unit icons (and 80px sizes); buildings reuse vanilla icon atlases via new `IconDefinitions`.
* **Unit ArtDefs**: 80 cloned `Units.artdef` elements mapped to fitting vanilla templates (missiles use the rocket-launcher rig, T1 SHORAD the AA-gun rig, etc.).
* Vanilla modern units (Tank, Modern Armor, Infantry, Mech Infantry, AT Crew, Modern AT, Machine Gun, AA Gun, Mobile SAM, Spec Ops, Artillery, Rocket Artillery, Observation Balloon, Drone, Helicopter, Fighter, Jet Fighter, Bomber, Jet Bomber) are disabled via `CanTrain=false`.

## Mobile overlay specifics

* Overlay file must stay **exactly 22,129,130 bytes** (padded with `_overlay_pad.bin`; 16 stock hotfix entries dropped to make room: unused Australia localized hotfix audio + Poland scenario fallback art).
* Injecting files: patched gameplay XML (`Units`, `UnitAbilities`, `UnitPromotions`, `Civilizations`, `Buildings`), 6 text files, 3 icon XMLs per platform, `Base/ArtDefs/Units.artdef`, plus new DDS atlases.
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
python tools\make_icons.py     # Broken Arrow silhouettes -> DDS atlases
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

* **Phone update bundle `v0.3.0-phone-preview`** — `modernCIV_phone_update.zip` (latest `overlay.zip` + ADB installer + Shizuku script), raw `overlay.zip`, `SHA256.txt`:
  https://github.com/youssefhassanecoten-tech/modernciv6/releases/tag/v0.3.0-phone-preview
* **PC mod preview `v0.2.0-pc-preview`** — `modernCIV_pc.zip`:
  https://github.com/youssefhassanecoten-tech/modernciv6/releases/tag/v0.2.0-pc-preview

## Deploy (Android phone, when reachable)

```powershell
adb -s 192.168.1.170:39669 push build\overlay_modified.zip /sdcard/Android/obb/com.netflix.NGP.Civilization6/overlay.zip
adb -s 192.168.1.170:39669 shell chmod 666 /sdcard/Android/obb/com.netflix.NGP.Civilization6/overlay.zip
```
Force-stop and relaunch Civ VI after pushing. Stock rollback is the original
`D:\civ6_phone\com.netflix.NGP.Civilization6\overlay.zip` (MD5 `59DC2BF8291022FE940C9D3C59AE683B`).

## PC install

Copy `build\modernCIV` to `Documents\My Games\Sid Meier's Civilization VI\Mods\`,
enable it in Additional Content, and start/load a Gathering Storm ruleset game.
See `docs/PC_VERSION.md`.

## Known gaps / next work

* **PC mod first-run test** in desktop Civ VI (packaging untested here; data rows validated).
* Airfield/helipad/runway improvements + cargo-lift gameplay scripts, Launch Pad missile basing.
* MLRS/SPG rework: SPG higher single-target Bombard, MLRS half Bombard + scripted area burn, reload, move-and-fire rules.
* Production list collapsible category tabs (phone `ProductionPanel.lua` override).
* Remaining building magnitudes (+45%/+40%/+60%/+20% CS refits, upkeep-free aircraft, Bunker nuclear shelter, Advanced Runway yields/trade).
* Composite attack animation experiments and a full in-game QA pass (BA unit 3D models, promotions, improvements) once the phone is back on ADB.
* `release\modernCIV\` APK/OBB bundle for the Netflix Android build (no phone push) + GitHub Release assets.
