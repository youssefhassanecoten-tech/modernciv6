"""Build partial overlay variants for bisecting the 'failed to load content' error.
Usage: python tools/build_variant.py A|B|C|FULL
"""
import json
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_v2 as B
import roster as RO
import buildings_data as BD
import progress as P

variant = (sys.argv[1] if len(sys.argv) > 1 else "FULL").upper()
P.step("Building overlay variant %s" % variant, 20, "patching XML locally (not pushing)")
with open(os.path.join(HERE, "factions.json"), encoding="utf-8") as f:
    factions = json.load(f)["factions"]

patched = {}
with zipfile.ZipFile(B.MAIN_OBB) as mainzip:
    if variant in ("A", "B", "C", "FULL"):
        patched["Base/Assets/Gameplay/Data/Units.xml"] = B.patch_units_xml(mainzip.read("Base/Assets/Gameplay/Data/Units.xml"))
        patched["Base/Assets/Gameplay/Data/Civilizations.xml"] = B.patch_civilizations_xml(mainzip.read("Base/Assets/Gameplay/Data/Civilizations.xml"), factions)
        names_payload, others_payload = B.build_text_rows()
        for base in ("Base/Assets/Text/en_US/Types_Text.xml", "Base/Platforms/Phone/Assets/Text/en_US/Types_Text.xml"):
            patched[base] = B.patch_text_file(mainzip.read(base), names_payload)
        for base in ("Base/Assets/Text/en_US/Units_Text.xml", "Base/Platforms/Phone/Assets/Text/en_US/Units_Text.xml"):
            patched[base] = B.patch_text_file(mainzip.read(base), others_payload)
        _am = json.load(open(os.path.join(B.ROOT, "build", "icons", "atlas_map.json"), encoding="utf-8"))["indices"]
        for base in ("Base/Assets/UI/Icons/Icons_Units.xml", "Base/Platforms/Phone/Assets/UI/Icons/Icons_Units.xml", "Base/Platforms/Tablet/Assets/UI/Icons/Icons_Units.xml"):
            patched[base] = B.patch_icons_units(mainzip.read(base), _am)
    if variant in ("B", "FULL"):
        patched["Base/Assets/Gameplay/Data/UnitAbilities.xml"] = B.patch_unitabilities_xml(mainzip.read("Base/Assets/Gameplay/Data/UnitAbilities.xml"))
    if variant in ("C", "FULL"):
        patched["Base/Assets/Gameplay/Data/Buildings.xml"] = B.patch_buildings_xml(mainzip.read("Base/Assets/Gameplay/Data/Buildings.xml"))
        vanilla_icons = B.load_vanilla_building_icons(mainzip)
        for base in ("Base/Assets/UI/Icons/Icons_Buildings.xml", "Base/Platforms/Phone/Assets/UI/Icons/Icons_Buildings.xml", "Base/Platforms/Tablet/Assets/UI/Icons/Icons_Buildings.xml"):
            if base in mainzip.namelist():
                patched[base] = B.patch_icons_buildings(mainzip.read(base), vanilla_icons)
    # special single-file variants for debugging
    if variant == "U":
        patched["Base/Assets/Gameplay/Data/Units.xml"] = B.patch_units_xml(mainzip.read("Base/Assets/Gameplay/Data/Units.xml"))
    if variant == "CIV":
        patched["Base/Assets/Gameplay/Data/Civilizations.xml"] = B.patch_civilizations_xml(mainzip.read("Base/Assets/Gameplay/Data/Civilizations.xml"), factions)
    if variant == "AB":
        patched["Base/Assets/Gameplay/Data/UnitAbilities.xml"] = B.patch_unitabilities_xml(mainzip.read("Base/Assets/Gameplay/Data/UnitAbilities.xml"))

for k, v in patched.items():
    B.ET.fromstring(v)
B.build_zip(patched, {})
print("variant", variant, "->", sorted(k.split("/")[-1] for k in patched))
P.step("Variant %s built locally" % variant, 45, "ready for a phone test when the phone is free")
