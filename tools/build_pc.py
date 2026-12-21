"""Build the PC (desktop) Civilization VI mod from the same data modules used for
the Android overlay.

Output:
  build/modernCIV/            <- copy this folder into
                                 Documents/My Games/Sid Meier's Civilization VI/Mods/
  build/modernCIV_pc.zip      <- zipped mod folder (top-level modernCIV/)

The PC mod uses standard UpdateDatabase / UpdateText / UpdateIcons / UpdateArt /
ImportFiles mod actions instead of replacing whole base-game XML files.  All row
definitions are produced by the same generators as the Android build; the XML
action files are created by diffing the already-tested patched base XML against
the original base XML.

Run:  python tools/build_pc.py
"""
import copy
import json
import os
import shutil
import sys
import uuid
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import abilities as AB          # noqa: E402
import build_v2 as B            # noqa: E402
import buildings_data as BD     # noqa: E402
import improvements_data as IM  # noqa: E402
import roster as RO             # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "build", "modernCIV")
ZIP_OUT = os.path.join(ROOT, "build", "modernCIV_pc.zip")
ICON_DIR = os.path.join(ROOT, "build", "icons")

MOD_ID = str(uuid.uuid5(uuid.NAMESPACE_URL, "https://github.com/youssefhassanecoten-tech/modernciv6/pc-mod"))
MOD_VERSION = "1"
MOD_TITLE = "modernCIV: Broken Arrow Warfare"
MOD_TEASER = "Modern combined-arms warfare for Civilization VI: 76 units, 19 buildings, faction doctrines, promotion trees and Broken Arrow icons."
MOD_DESCRIPTION = ("Overhauls modern-era warfare with 38 USA-aligned and 38 Russia-aligned units (tanks, infantry, "
                   "air defence, artillery, helicopters, aircraft, drones and conventional missile batteries), "
                   "19 buildings with wired effects, dedicated promotion trees, and Broken Arrow silhouette icons. "
                   "Designed for the Gathering Storm (Expansion2) ruleset.")
MOD_AUTHOR = "youssefhassanecoten-tech"

# Civilizations that only exist when the matching DLC is installed/owned.  Their
# faction-trait links live in a separate UpdateDatabase action gated by ModInUse
# so the mod loads cleanly even when a DLC is missing.
DLC_TRAITS = {
    "CIVILIZATION_AUSTRALIA": "E3F53C61-371C-440B-96CE-077D318B36C0",
    "CIVILIZATION_AZTEC": "02A8BDDE-67EA-4D38-9540-26E685E3156E",
    "CIVILIZATION_INDONESIA": "1F367231-A040-4793-BDBB-088816853683",
    "CIVILIZATION_KHMER": "1F367231-A040-4793-BDBB-088816853683",
    "CIVILIZATION_MACEDON": "E2749E9A-8056-45CD-901B-C368C8E83DEB",
    "CIVILIZATION_PERSIA": "E2749E9A-8056-45CD-901B-C368C8E83DEB",
    "CIVILIZATION_NUBIA": "643EA320-8E1A-4CF1-A01C-00D88DDD131A",
    "CIVILIZATION_POLAND": "3809975F-263F-40A2-A747-8BFB171D821A",
}
DLC_IDS = sorted(set(DLC_TRAITS.values()))

# Preferred insertion order for the combined UpdateDatabase action.
TABLE_ORDER = [
    "Types", "Tags", "Traits",
    "UnitAbilities", "UnitPromotionClasses", "UnitPromotions", "Buildings", "Improvements", "Units",
    "CivilizationTraits", "UnitAiInfos", "TypeTags", "UnitUpgrades",
    "BuildingPrereqs", "Building_YieldChanges", "Building_GreatPersonPoints",
    "Improvement_ValidTerrains", "Improvement_ValidBuildUnits",
    "UnitPromotionPrereqs",
    "Requirements", "RequirementArguments", "RequirementSets", "RequirementSetRequirements",
    "Modifiers", "ModifierArguments",
    "UnitAbilityModifiers", "BuildingModifiers", "UnitPromotionModifiers",
]


def canonical(el):
    e = copy.deepcopy(el)
    e.tail = None
    return ET.tostring(e, encoding="unicode")


def diff_sections(orig_bytes, patched_bytes):
    """Return {table_name: [new child elements]} for one patched base XML file."""
    o = ET.fromstring(orig_bytes)
    p = ET.fromstring(patched_bytes)
    orig_by_tag = {}
    for c in o:
        orig_by_tag.setdefault(c.tag, []).append(c)
    seen = Counter()
    new = {}
    for pt in p:
        k = seen[pt.tag]
        seen[pt.tag] += 1
        matching = orig_by_tag.get(pt.tag, [])
        ot = matching[k] if k < len(matching) else None
        counts = Counter(canonical(c) for c in (list(ot) if ot is not None else []))
        for c in pt:
            sig = canonical(c)
            if counts[sig] > 0:
                counts[sig] -= 1
            else:
                new.setdefault(pt.tag, []).append(copy.deepcopy(c))
    return new


def indent(elem, level=0):
    pad = "\n" + "\t" * level
    if len(elem):
        if not elem.text or not elem.text.strip():
            elem.text = pad + "\t"
        for i, c in enumerate(elem):
            indent(c, level + 1)
            if not c.tail or not c.tail.strip():
                c.tail = pad + "\t" if i < len(elem) - 1 else pad
        if not elem[-1].tail or not elem[-1].tail.strip():
            elem[-1].tail = pad
    else:
        if level and (not elem.tail or not elem.tail.strip()):
            elem.tail = pad
    if level == 0 and (not elem.tail or not elem.tail.strip()):
        elem.tail = "\n"


def xml_bytes(root):
    indent(root)
    return ('<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n").encode("utf-8")


def build_database(mainzip, factions):
    dlc_rows = {c: f for c, f in factions.items() if c in DLC_TRAITS}
    base_factions = {c: f for c, f in factions.items() if c not in DLC_TRAITS}
    files = [
        ("Base/Assets/Gameplay/Data/Units.xml", lambda raw: B.patch_units_xml(raw)),
        ("Base/Assets/Gameplay/Data/UnitAbilities.xml", lambda raw: B.patch_unitabilities_xml(raw)),
        ("Base/Assets/Gameplay/Data/UnitPromotions.xml", lambda raw: B.patch_unitpromotions_xml(raw)),
        ("Base/Assets/Gameplay/Data/Buildings.xml", lambda raw: B.patch_buildings_xml(raw)),
        ("Base/Assets/Gameplay/Data/Improvements.xml", lambda raw: B.patch_improvements_xml(raw)),
        ("Base/Assets/Gameplay/Data/Civilizations.xml", lambda raw: B.patch_civilizations_xml(raw, base_factions)),
    ]
    merged = {}
    for path, patch_fn in files:
        raw = mainzip.read(path)
        patched = patch_fn(raw)
        secs = diff_sections(raw, patched)
        print("  %-14s new rows: %s" % (os.path.basename(path),
                                        ", ".join("%s=%d" % (k, len(v)) for k, v in secs.items())))
        for table, rows in secs.items():
            merged.setdefault(table, []).extend(rows)
    unused = set(merged) - set(TABLE_ORDER)
    assert not unused, "unhandled tables in TABLE_ORDER: %s" % unused
    root = ET.Element("GameData")
    for table in TABLE_ORDER:
        rows = merged.get(table)
        if not rows:
            continue
        sec = ET.SubElement(root, table)
        for r in rows:
            sec.append(r)
    # DLC civ trait links (separate gated action)
    droot = ET.Element("GameData")
    dct = ET.SubElement(droot, "CivilizationTraits")
    for civ, fac in sorted(dlc_rows.items()):
        tr = B.TRAIT_US if fac == "USA" else B.TRAIT_RU
        ET.SubElement(dct, "Row", {"CivilizationType": civ, "TraitType": tr})
    return xml_bytes(root), xml_bytes(droot), len(dlc_rows), {k: len(v) for k, v in merged.items()}


def build_text():
    names, others = B.build_text_rows()
    xml = ('<?xml version="1.0" encoding="utf-8"?>\n'
           '<GameData>\n\t<BaseGameText>\n%s%s\t</BaseGameText>\n</GameData>\n'
           % (others, names)).encode("utf-8")
    return xml, names.count("<Row ") + others.count("<Row ")


def build_icons(mainzip):
    atlas = json.load(open(os.path.join(ICON_DIR, "atlas_map.json"), encoding="utf-8"))
    icon_index = atlas["indices"]
    bmap = json.load(open(os.path.join(ICON_DIR, "building_atlas_map.json"), encoding="utf-8"))
    root = ET.Element("GameData")
    atl = ET.SubElement(root, "IconTextureAtlases")
    for size in (80, 50, 38, 32, 22):
        ET.SubElement(atl, "Row", {
            "Name": "ICON_ATLAS_BA_UNITS", "IconSize": str(size), "IconsPerRow": str(atlas["columns"]),
            "IconsPerColumn": str(atlas["rows"]), "Filename": "BA_Units%d.dds" % size})
    for size in (128, 80, 50, 38, 32, 22):
        ET.SubElement(atl, "Row", {
            "Name": "ICON_ATLAS_BA_BUILDINGS", "IconSize": str(size), "IconsPerRow": str(bmap["columns"]),
            "IconsPerColumn": str(bmap["rows"]), "Filename": "BA_Buildings%d.dds" % size})
    defs = ET.SubElement(root, "IconDefinitions")
    for u in RO.UNITS:
        idx = icon_index[u["icon"]]
        ET.SubElement(defs, "Row", {"Name": "ICON_%s" % u["id"], "Atlas": "ICON_ATLAS_BA_UNITS", "Index": str(idx)})
        ET.SubElement(defs, "Row", {"Name": "ICON_%s_FOW" % u["id"], "Atlas": "ICON_ATLAS_BA_UNITS", "Index": str(idx)})
    for b in BD.BUILDINGS:
        ET.SubElement(defs, "Row", {"Name": "ICON_%s" % b["id"], "Atlas": "ICON_ATLAS_BA_BUILDINGS",
                                    "Index": str(bmap["indices"][b["id"]])})
    for imp in IM.IMPROVEMENTS:
        ET.SubElement(defs, "Row", {"Name": imp["icon"], "Atlas": "ICON_ATLAS_BA_BUILDINGS",
                                    "Index": str(imp["icon_atlas_index"])})
    return xml_bytes(root)


def build_artdef(mainzip):
    template_map = {u["id"]: u["art"] for u in RO.UNITS}
    exp_art = os.path.join(ROOT, "reference", "civ6", "patch", "DLC", "Expansion2", "ArtDefs", "Units.artdef")
    orig_art = mainzip.read("Base/ArtDefs/Units.artdef")
    patched, added = B.patch_artdef(orig_art, template_map, exp_art)
    assert added == len(RO.UNITS), "artdef cloned %d of %d units" % (added, len(RO.UNITS))
    base_root = ET.fromstring(orig_art)
    patched_root = ET.fromstring(patched)
    ids = set(template_map)
    base_col = next(c for c in base_root.find("m_RootCollections").findall("Element")
                    if c.find("m_CollectionName") is not None and c.find("m_CollectionName").get("text") == "Units")
    patched_col = next(c for c in patched_root.find("m_RootCollections").findall("Element")
                       if c.find("m_CollectionName") is not None and c.find("m_CollectionName").get("text") == "Units")
    new_elems = []
    for e in patched_col.findall("Element"):
        nm = e.find("m_Name")
        if nm is not None and nm.get("text") in ids:
            new_elems.append(copy.deepcopy(e))
    assert len(new_elems) == len(RO.UNITS), "artdef extracted %d elements" % len(new_elems)
    new_col = copy.deepcopy(base_col)
    for ch in list(new_col):
        new_col.remove(ch)
    new_col.append(copy.deepcopy(base_col.find("m_CollectionName")))
    rmc = base_col.find("m_ReplaceMergedCollectionElements")
    if rmc is not None:
        new_col.append(copy.deepcopy(rmc))
    for e in new_elems:
        new_col.append(e)
    root = copy.deepcopy(base_root)
    rc = root.find("m_RootCollections")
    for ch in list(rc):
        rc.remove(ch)
    rc.append(new_col)
    body = ET.tostring(root, encoding="unicode")
    return ('<?xml version="1.0" encoding="UTF-8" ?>\n' + body + "\n").encode("utf-8"), len(new_elems)


def build_building_artdef(mainzip):
    """Standalone Buildings.artdef with cloned elements for the 19 BA buildings."""
    orig = mainzip.read("Base/ArtDefs/Buildings.artdef")
    base_root = ET.fromstring(orig)
    patched_root, new_elems, added = B.clone_building_elements(orig, B.BUILDING_ART_TEMPLATES)
    assert added == len(BD.BUILDINGS), "building artdef cloned %d of %d" % (added, len(BD.BUILDINGS))
    base_col = next(c for c in base_root.find("m_RootCollections").findall("Element")
                    if c.find("m_CollectionName") is not None and c.find("m_CollectionName").get("text") == "Building")
    new_col = ET.Element("Element")
    new_col.append(copy.deepcopy(base_col.find("m_CollectionName")))
    rmc = base_col.find("m_ReplaceMergedCollectionElements")
    if rmc is not None:
        new_col.append(copy.deepcopy(rmc))
    for e in new_elems:
        new_col.append(copy.deepcopy(e))
    out_root = copy.deepcopy(base_root)
    rc = out_root.find("m_RootCollections")
    for ch in list(rc):
        rc.remove(ch)
    rc.append(new_col)
    return ('<?xml version="1.0" encoding="UTF-8" ?>\n' + ET.tostring(out_root, encoding="unicode") + "\n").encode("utf-8"), len(new_elems)


def build_improvements_artdef(mainzip):
    orig = mainzip.read("Base/ArtDefs/Improvements.artdef")
    base_root = ET.fromstring(orig)
    patched_root, new_elems, added = B.clone_artdef_collection(orig, "Improvement", B.IMPROVEMENT_ART_TEMPLATES)
    assert added == len(IM.IMPROVEMENTS), "improvement artdef cloned %d of %d" % (added, len(IM.IMPROVEMENTS))
    base_col = next(c for c in base_root.find("m_RootCollections").findall("Element")
                    if c.find("m_CollectionName") is not None and c.find("m_CollectionName").get("text") == "Improvement")
    new_col = ET.Element("Element")
    new_col.append(copy.deepcopy(base_col.find("m_CollectionName")))
    rmc = base_col.find("m_ReplaceMergedCollectionElements")
    if rmc is not None:
        new_col.append(copy.deepcopy(rmc))
    for e in new_elems:
        new_col.append(copy.deepcopy(e))
    out_root = copy.deepcopy(base_root)
    rc = out_root.find("m_RootCollections")
    for ch in list(rc):
        rc.remove(ch)
    rc.append(new_col)
    return ('<?xml version="1.0" encoding="UTF-8" ?>\n' + ET.tostring(out_root, encoding="unicode") + "\n").encode("utf-8"), len(new_elems)


def build_dep():
    t = """<?xml version="1.0" encoding="UTF-8" ?>
<AssetObjects..GameDependencyData>
\t<ID>
\t\t<name text="modernCIV"/>
\t\t<id text="{mod_id}"/>
\t</ID>
\t<RequiredGameArtIDs/>
\t<SystemDependencies>
\t\t<Element>
\t\t\t<ConsumerName text="Units"/>
\t\t\t<ArtDefDependencyPaths>
\t\t\t\t<Element text="Units.artdef"/>
\t\t\t\t<Element text="Buildings.artdef"/>
\t\t\t\t<Element text="Improvements.artdef"/>
\t\t\t</ArtDefDependencyPaths>
\t\t\t<LibraryDependencies>
\t\t\t\t<Element text="Unit"/>
\t\t\t\t<Element text="VFX"/>
\t\t\t\t<Element text="Light"/>
\t\t\t</LibraryDependencies>
\t\t\t<LoadsLibraries>true</LoadsLibraries>
\t\t</Element>
\t</SystemDependencies>
</AssetObjects..GameDependencyData>
"""
    return t.format(mod_id=MOD_ID).encode("utf-8")


def build_modinfo():
    dd = ["Icons/BA_Units%d.dds" % s for s in (80, 50, 38, 32, 22)]
    dd += ["Icons/BA_Buildings%d.dds" % s for s in (128, 80, 50, 38, 32, 22)]
    dd_xml = "\n".join("\t\t\t<File>%s</File>" % p for p in dd)
    files = ["Data/BA_Database.xml", "Data/BA_DLC_CivTraits.xml", "Data/BA_Icons.xml", "Text/BA_Text.xml",
             "ArtDefs/Units.artdef", "ArtDefs/Buildings.artdef", "ArtDefs/Improvements.artdef",
             "Scripts/ModernCIV.lua", "modernCIV.dep"] + dd
    files_xml = "\n".join("\t\t<File>%s</File>" % p for p in files)
    dlc_criteria = "\n".join('\t\t\t<ModInUse>%s</ModInUse>' % i for i in DLC_IDS)
    crit = 'criteria="ModernCIV_Standard"'
    t = f"""<?xml version="1.0" encoding="utf-8"?>
<Mod id="{MOD_ID}" version="{MOD_VERSION}">
\t<Properties>
\t\t<Name>LOC_MODERN_CIV_MOD_TITLE</Name>
\t\t<Teaser>LOC_MODERN_CIV_MOD_TEASER</Teaser>
\t\t<Description>LOC_MODERN_CIV_MOD_DESCRIPTION</Description>
\t\t<Authors>{MOD_AUTHOR}</Authors>
\t\t<CompatibleVersions>2.0</CompatibleVersions>
\t</Properties>
\t<ActionCriteria>
\t\t<Criteria id="ModernCIV_Standard" any="1">
\t\t\t<RuleSetInUse>RULESET_EXPANSION_2</RuleSetInUse>
\t\t</Criteria>
\t\t<Criteria id="ModernCIV_DLC" any="1">
{dlc_criteria}
\t\t</Criteria>
\t</ActionCriteria>
\t<FrontEndActions>
\t\t<UpdateText id="ModernCIV_FrontEndText" {crit}>
\t\t\t<File>Text/BA_Text.xml</File>
\t\t</UpdateText>
\t\t<UpdateIcons id="ModernCIV_FrontEndIcons" {crit}>
\t\t\t<File>Data/BA_Icons.xml</File>
\t\t</UpdateIcons>
\t\t<UpdateArt id="ModernCIV_FrontEndArt" {crit}>
\t\t\t<File>modernCIV.dep</File>
\t\t</UpdateArt>
\t\t<ImportFiles id="ModernCIV_FrontEndImports" {crit}>
{dd_xml}
\t\t</ImportFiles>
\t</FrontEndActions>
\t<InGameActions>
\t\t<UpdateDatabase id="ModernCIV_Database" {crit}>
\t\t\t<File>Data/BA_Database.xml</File>
\t\t</UpdateDatabase>
\t\t<UpdateDatabase id="ModernCIV_DatabaseDLC" criteria="ModernCIV_DLC">
\t\t\t<File>Data/BA_DLC_CivTraits.xml</File>
\t\t</UpdateDatabase>
\t\t<UpdateText id="ModernCIV_Text" {crit}>
\t\t\t<File>Text/BA_Text.xml</File>
\t\t</UpdateText>
\t\t<UpdateIcons id="ModernCIV_Icons" {crit}>
\t\t\t<File>Data/BA_Icons.xml</File>
\t\t</UpdateIcons>
\t\t<UpdateArt id="ModernCIV_Art" {crit}>
\t\t\t<File>modernCIV.dep</File>
\t\t</UpdateArt>
\t\t<ImportFiles id="ModernCIV_Imports" {crit}>
{dd_xml}
\t\t</ImportFiles>
\t\t<AddGameplayScripts id="ModernCIV_GameplayScripts" {crit}>
\t\t\t<File>Scripts/ModernCIV.lua</File>
\t\t</AddGameplayScripts>
\t</InGameActions>
\t<LocalizedText>
\t\t<Text id="LOC_MODERN_CIV_MOD_TITLE"><en_US>{MOD_TITLE}</en_US></Text>
\t\t<Text id="LOC_MODERN_CIV_MOD_TEASER"><en_US>{MOD_TEASER}</en_US></Text>
\t\t<Text id="LOC_MODERN_CIV_MOD_DESCRIPTION"><en_US>{MOD_DESCRIPTION}</en_US></Text>
\t</LocalizedText>
\t<Files>
{files_xml}
\t</Files>
</Mod>
"""
    return t.encode("utf-8")


def main():
    with open(os.path.join(HERE, "factions.json"), encoding="utf-8") as f:
        factions = json.load(f)["factions"]
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    for d in ("Data", "Text", "Icons", "ArtDefs"):
        os.makedirs(os.path.join(OUT, d), exist_ok=True)
    with zipfile.ZipFile(B.MAIN_OBB) as mainzip:
        db_xml, dlc_xml, n_dlc, counts = build_database(mainzip, factions)
        text_xml, n_text = build_text()
        icons_xml = build_icons(mainzip)
        artdef_xml, n_art = build_artdef(mainzip)
        b_artdef_xml, n_b_art = build_building_artdef(mainzip)
        i_artdef_xml, n_i_art = build_improvements_artdef(mainzip)
    files = {
        "Data/BA_Database.xml": db_xml,
        "Data/BA_DLC_CivTraits.xml": dlc_xml,
        "Data/BA_Icons.xml": icons_xml,
        "Text/BA_Text.xml": text_xml,
        "ArtDefs/Units.artdef": artdef_xml,
        "ArtDefs/Buildings.artdef": b_artdef_xml,
        "ArtDefs/Improvements.artdef": i_artdef_xml,
        "modernCIV.dep": build_dep(),
        "modernCIV.modinfo": build_modinfo(),
    }
    with open(os.path.join(HERE, "pc_scripts", "ModernCIV.lua"), "rb") as f:
        files["Scripts/ModernCIV.lua"] = f.read()
    for p, data in files.items():
        full = os.path.join(OUT, p)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as f:
            f.write(data)
    for size in (80, 50, 38, 32, 22):
        shutil.copyfile(os.path.join(ICON_DIR, "BA_Units%d.dds" % size),
                        os.path.join(OUT, "Icons", "BA_Units%d.dds" % size))
    for size in (128, 80, 50, 38, 32, 22):
        shutil.copyfile(os.path.join(ICON_DIR, "BA_Buildings%d.dds" % size),
                        os.path.join(OUT, "Icons", "BA_Buildings%d.dds" % size))
    # sanity: every XML file parses
    for p in ("Data/BA_Database.xml", "Data/BA_DLC_CivTraits.xml", "Data/BA_Icons.xml", "Text/BA_Text.xml",
              "ArtDefs/Units.artdef", "ArtDefs/Buildings.artdef", "ArtDefs/Improvements.artdef",
              "modernCIV.dep", "modernCIV.modinfo"):
        ET.fromstring(open(os.path.join(OUT, p), "rb").read())
    # zip (top-level folder modernCIV/)
    if os.path.exists(ZIP_OUT):
        os.remove(ZIP_OUT)
    with zipfile.ZipFile(ZIP_OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for dp, dn, fns in os.walk(OUT):
            for fn in fns:
                full = os.path.join(dp, fn)
                rel = os.path.relpath(full, os.path.dirname(OUT))
                z.write(full, rel)
    total_rows = sum(counts.values())
    print("PC mod built:", OUT)
    print("  database rows:", total_rows, counts, "| DLC civ trait links:", n_dlc)
    print("  text rows:", n_text, " artdef unit/building/improvement elements:", n_art, n_b_art, n_i_art, " mod id:", MOD_ID)
    print("  zip:", ZIP_OUT, os.path.getsize(ZIP_OUT), "bytes")


if __name__ == "__main__":
    main()
