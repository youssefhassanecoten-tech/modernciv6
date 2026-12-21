"""Build overlay_modified.zip - v2: Broken Arrow units, faction traits, abilities,
buildings (data stage; custom icons/artdefs are added by later stages).

Reads the original OBBs / overlay from D:\\civ6_phone and writes build/overlay_modified.zip
padded to the exact original overlay.zip byte size (22,129,130).
"""
import copy
import datetime
import json
import os
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import abilities as AB          # noqa: E402
import buildings_data as BD     # noqa: E402
import improvements_data as IM  # noqa: E402
import roster as RO             # noqa: E402

ROOT = os.path.dirname(HERE)
PHONE = r"D:\civ6_phone\com.netflix.NGP.Civilization6"
MAIN_OBB = os.path.join(PHONE, "main.com.netflix.NGP.Civilization6.obb")
ORIG_OVERLAY = os.path.join(PHONE, "overlay.zip")
OUT = os.path.join(ROOT, "build", "overlay_modified.zip")
TARGET_SIZE = os.path.getsize(ORIG_OVERLAY)

TRAIT_US = "TRAIT_FACTION_USA"
TRAIT_RU = "TRAIT_FACTION_RUSSIA"

ROLE_LABEL = {
    "heavy_tank": "Heavy Tank", "light_tank": "Light Tank", "armored": "Armoured Vehicle",
    "infantry": "Infantry", "specops": "Special Forces", "mg": "Machine Gun Team (Ranged)",
    "atgm": "Anti-Tank Team", "shorad": "Short-Range Air Defense", "sam": "Long-Range SAM System",
    "spg": "Self-Propelled Gun", "mlrs": "Rocket Artillery", "recon": "Recon Vehicle",
    "drone": "Armed Recon Drone", "heli": "Attack Helicopter", "fighter": "Fighter", "bomber": "Bomber",
    "missile": "Conventional Missile Battery",
}
ROLE_FLAVOR = {
    "heavy_tank": "Main battle tank - the armoured fist of the army.",
    "light_tank": "Fast, lightly armoured tank hunter built for mobility and double strikes.",
    "armored": "Infantry fighting vehicle that shreds enemy foot soldiers.",
    "infantry": "Standard line infantry squad.",
    "specops": "Elite special forces - stealthy, paradrop-capable raiders.",
    "mg": "Modern ranged infantry team (Ranged promotion class) - fires from 2 tiles away and pins down enemy infantry.",
    "atgm": "Anti-tank guided missile team - deadly against armour.",
    "shorad": "Short-range air defense vehicle that shreds helicopters and drones.",
    "sam": "Long-range surface-to-air missile system that guards the skies.",
    "spg": "Single-target tube artillery - full Bombard damage and can move and fire.",
    "mlrs": "Rocket artillery barrage - half Bombard damage per hit (area burn scripted), cannot fire after moving.",
    "recon": "Reconnaissance vehicle that reveals hidden enemies.",
    "drone": "Armed reconnaissance drone - low firepower, cannot penetrate heavy tank armour.",
    "heli": "Attack helicopter that ignores terrain and hunts armour.",
    "fighter": "Air superiority fighter.",
    "bomber": "Strategic bomber.",
    "missile": "Conventional long-range missile battery - based at an Airstrip or Aerodrome, no nuclear warhead and no fallout.",
}
# Temporary vanilla icon aliases until the custom Broken Arrow icon atlas is built
ROLE_ICON = {
    "heavy_tank": ("ICON_ATLAS_UNITS", 95, 29, 95), "light_tank": ("ICON_ATLAS_UNITS", 95, 29, 95),
    "armored": ("ICON_ATLAS_UNITS", 95, 29, 95), "infantry": ("ICON_ATLAS_UNITS", 88, 13, 88),
    "specops": ("ICON_ATLAS_UNITS", 88, 33, 88), "mg": ("ICON_ATLAS_UNITS", 83, 20, 83),
    "atgm": ("ICON_ATLAS_UNITS", 77, 16, 77), "shorad": ("ICON_ATLAS_UNITS", 90, 18, 90),
    "sam": ("ICON_ATLAS_UNITS", 90, 18, 90), "spg": ("ICON_ATLAS_UNITS", 72, 27, 72),
    "mlrs": ("ICON_ATLAS_UNITS", 89, 25, 89), "recon": ("ICON_ATLAS_UNITS", 69, 7, 69),
    "drone": ("ICON_ATLAS_UNITS", 69, 5, 69), "heli": ("ICON_ATLAS_UNITS", 86, 30, 86),
    "fighter": ("ICON_ATLAS_UNITS", 91, 34, 91), "bomber": ("ICON_ATLAS_UNITS", 92, 31, 92),
}


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def insert_before_last(text, closing_tag, payload):
    idx = text.rfind(closing_tag)
    if idx < 0:
        raise ValueError("closing tag not found: " + closing_tag)
    return text[:idx] + payload + text[idx:]


def insert_after_open(text, open_tag, payload):
    idx = text.find(open_tag)
    if idx < 0:
        raise ValueError("open tag not found: " + open_tag)
    idx += len(open_tag)
    return text[:idx] + payload + text[idx:]


def attrs_xml(attrs):
    return " ".join('%s="%s"' % (k, esc(str(v))) for k, v in attrs.items() if v is not None)


# ======================================================================= UNITS
def unit_description(u):
    parts = [ROLE_LABEL[u["role"]] + " - " + ROLE_FLAVOR[u["role"]]]
    for aid in u["abilities"]:
        ab = AB.ABILITIES_BY_ID.get(aid)
        if ab:
            parts.append("%s: %s" % (ab["name"], ab["desc"]))
    if u["role"] == "light_tank":
        pass
    stats = []
    if u.get("cs"):
        stats.append("%d [ICON_Strength] Combat Strength" % u["cs"])
    if u.get("rc"):
        stats.append("%d [ICON_Ranged] Ranged Strength" % u["rc"])
    if u.get("bombard"):
        stats.append("%d [ICON_Bombard] Bombard Strength" % u["bombard"])
    if u.get("aa"):
        stats.append("%d Anti-Air Strength" % u["aa"])
    parts.append(", ".join(stats) + ".")
    return " ".join(parts)


def patch_units_xml(orig_bytes):
    t = orig_bytes.decode("utf-8")
    types_rows, unit_rows, ai_rows, tag_rows, vocab_rows, upgrade_rows, update_blocks = [], [], [], [], [], [], []

    trait_of = {RO.USA: TRAIT_US, RO.RU: TRAIT_RU}
    role_tags = {
        "heavy_tank": ["CLASS_HEAVY_CAVALRY", "CLASS_HEAVY_CHARIOT", "CLASS_BA_TANK", "CLASS_BA_HEAVY_TANK"],
        "light_tank": ["CLASS_LIGHT_CAVALRY", "CLASS_BA_TANK", "CLASS_BA_LIGHT_TANK"],
        "armored": ["CLASS_HEAVY_CAVALRY", "CLASS_BA_TANK", "CLASS_BA_ARMORED_VEHICLE"],
        "infantry": ["CLASS_MELEE", "CLASS_BA_INFANTRY"],
        "specops": ["CLASS_RECON", "CLASS_PARADROP", "CLASS_SNIPER", "CLASS_STEALTH", "CLASS_REVEAL_STEALTH",
                    "CLASS_BA_INFANTRY", "CLASS_BA_RECON"],
        "mg": ["CLASS_RANGED", "CLASS_BA_INFANTRY"],
        "atgm": ["CLASS_BA_INFANTRY"],
        "shorad": ["CLASS_ANTI_AIR", "CLASS_SUPPORT"],
        "sam": ["CLASS_ANTI_AIR", "CLASS_SUPPORT"],
        "spg": ["CLASS_SIEGE", "CLASS_BA_ARTILLERY"],
        "mlrs": ["CLASS_SIEGE", "CLASS_BA_ARTILLERY"],
        "recon": ["CLASS_RECON", "CLASS_REVEAL_STEALTH", "CLASS_BA_RECON", "CLASS_BA_DRONE_T1"],
        "drone": ["CLASS_RECON", "CLASS_REVEAL_STEALTH", "CLASS_BA_RECON", "CLASS_BA_DRONE"],
        "heli": ["CLASS_HELICOPTER", "CLASS_LIGHT_CAVALRY", "CLASS_BA_HELI"],
        "fighter": ["CLASS_AIRCRAFT", "CLASS_AIR_FIGHTER"],
        "bomber": ["CLASS_AIRCRAFT", "CLASS_AIR_BOMBER"],
        "missile": ["CLASS_BA_MISSILE"],
    }
    zoc_true = {"heavy_tank", "light_tank", "armored", "infantry", "specops", "mg", "atgm", "heli"}

    all_tags = set()
    for u in RO.UNITS:
        uid = u["id"]
        types_rows.append('\t\t<Row Type="%s" Kind="KIND_UNIT"/>' % uid)
        a = {
            "UnitType": uid,
            "Cost": u["cost"], "Maintenance": u["maint"], "BaseMoves": u["moves"],
            "BaseSightRange": u["sight"], "ZoneOfControl": "true" if u["role"] in zoc_true else "false",
            "Domain": u["domain"], "Combat": u.get("cs", 0), "FormationClass": u["form"],
            "PromotionClass": u["promo"], "AdvisorType": "ADVISOR_CONQUEST",
            "Name": "LOC_%s_NAME" % uid, "Description": "LOC_%s_DESCRIPTION" % uid,
            "PurchaseYield": "YIELD_GOLD", "PrereqTech": u["tech"],
            "StrategicResource": "RESOURCE_" + u["res"], "TraitType": trait_of[u["faction"]],
        }
        if u.get("rc"):
            a["RangedCombat"] = u["rc"]
        if u.get("range"):
            a["Range"] = u["range"]
        if u.get("bombard"):
            a["Bombard"] = u["bombard"]
        if u.get("aa"):
            a["AntiAirCombat"] = u["aa"]
        if u.get("target_air"):
            a["CanTargetAir"] = "true"
        if u.get("district"):
            a["PrereqDistrict"] = u["district"]
        if u.get("stackable"):
            a["Stackable"] = "true"
        if u["domain"] == "DOMAIN_AIR":
            a["IgnoreMoves"] = "true"
            a["CanCapture"] = "false"
            a["PseudoYieldType"] = "PSEUDOYIELD_UNIT_AIR_COMBAT"
        unit_rows.append("\t\t<Row %s/>" % attrs_xml(a))

        for ai in u["ai"]:
            ai_rows.append('\t\t<Row UnitType="%s" AiType="%s"/>' % (uid, ai))
        tags = list(role_tags[u["role"]])
        if u["role"] == "drone":
            tags.append("CLASS_BA_DRONE_T%d" % u["tier"])
        for aid in u["abilities"]:
            tags.append(AB.ability_class_tag(aid))
        for tg in tags:
            tag_rows.append('\t\t<Row Type="%s" Tag="%s"/>' % (uid, tg))
            all_tags.add(tg)
        if u.get("upgrade"):
            upgrade_rows.append('\t\t<Row Unit="%s" UpgradeUnit="%s"/>' % (uid, u["upgrade"]))

    # Only declare tags that don't already exist somewhere in the game data
    # (re-declaring an existing Tag row breaks the content configure).
    existing_tags = set()
    ref_civ6 = os.path.join(ROOT, "reference", "civ6")
    import re as _re
    for dp, dn, fns in os.walk(ref_civ6):
        for fn in fns:
            if fn.endswith(".xml") and os.path.basename(dp) == "Data":
                try:
                    txt = open(os.path.join(dp, fn), encoding="utf-8", errors="ignore").read()
                except Exception:
                    continue
                existing_tags.update(_re.findall(r'<Row Tag="([A-Za-z0-9_]+)" Vocabulary="[A-Za-z_]+"', txt))
    # every ability (also those granted by buildings, not attached to units) needs its class tag declared
    for ab in AB.ABILITIES:
        all_tags.add(AB.ability_class_tag(ab["id"]))
    new_tags = sorted(t for t in all_tags if t not in existing_tags)
    print("tags: %d total, %d already exist in base data, %d new" % (len(all_tags), len(all_tags) - len(new_tags), len(new_tags)))
    for tg in new_tags:
        vocab_rows.append('\t\t<Row Tag="%s" Vocabulary="ABILITY_CLASS"/>' % tg)

    t = insert_before_last(t, "</Types>", "\n".join(types_rows) + "\n\t")
    t = insert_before_last(t, "</Tags>", "\n".join(vocab_rows) + "\n\t")
    t = insert_before_last(t, "</Units>", "\n".join(unit_rows) + "\n\t")
    t = insert_before_last(t, "</UnitAiInfos>", "\n".join(ai_rows) + "\n\t")
    t = insert_before_last(t, "</TypeTags>", "\n".join(tag_rows) + "\n\t")
    t = insert_before_last(t, "</UnitUpgrades>", "\n".join(upgrade_rows) + "\n\t")

    for v in RO.DISABLED_VANILLA:
        update_blocks.append('\t\t<Update>\n\t\t\t<Where UnitType="%s"/>\n\t\t\t<Set>\n\t\t\t\t<CanTrain>false</CanTrain>\n\t\t\t</Set>\n\t\t</Update>' % v)
    # Civ VI update blocks live INSIDE the table section they modify
    t = insert_before_last(t, "</Units>", "\n".join(update_blocks) + "\n\t")
    return t.encode("utf-8")


# ======================================================================= ABILITIES
def patch_unitabilities_xml(orig_bytes):
    t = orig_bytes.decode("utf-8")
    types, tags, ability_rows, uam, mods, margs, reqsets, rsreqs, reqs, rargs = ([] for _ in range(10))
    for ab in AB.ABILITIES:
        aid = ab["id"]
        types.append('\t\t<Row Type="%s" Kind="KIND_ABILITY"/>' % aid)
        tags.append('\t\t<Row Type="%s" Tag="%s"/>' % (aid, AB.ability_class_tag(aid)))
        ability_rows.append('\t\t<Row UnitAbilityType="%s" Name="LOC_%s_NAME" Description="LOC_%s_DESCRIPTION"/>' % (aid, aid, aid))
        for i, m in enumerate(ab["mods"]):
            mid = "%s_MOD%d" % (aid, i)
            uam.append('\t\t<Row>\n\t\t\t<UnitAbilityType>%s</UnitAbilityType>\n\t\t\t<ModifierId>%s</ModifierId>\n\t\t</Row>' % (aid, mid))
            req = m.get("req")
            rsid = None
            if req:
                kind, payload = req
                rsid = "%s_RS" % mid
                if kind == "opp_tag":
                    req_id = "%s_RQ" % mid
                    rsreqs.append("\t\t<Row>\n\t\t\t<RequirementSetId>%s</RequirementSetId>\n\t\t\t<RequirementId>%s</RequirementId>\n\t\t</Row>" % (rsid, req_id))
                    reqsets.append("\t\t<Row>\n\t\t\t<RequirementSetId>%s</RequirementSetId>\n\t\t\t<RequirementSetType>REQUIREMENTSET_TEST_ALL</RequirementSetType>\n\t\t</Row>" % rsid)
                    reqs.append("\t\t<Row>\n\t\t\t<RequirementId>%s</RequirementId>\n\t\t\t<RequirementType>REQUIREMENT_OPPONENT_UNIT_TAG_MATCHES</RequirementType>\n\t\t</Row>" % req_id)
                    rargs.append("\t\t<Row>\n\t\t\t<RequirementId>%s</RequirementId>\n\t\t\t<Name>Tag</Name>\n\t\t\t<Value>%s</Value>\n\t\t</Row>" % (req_id, payload[0]))
                elif kind == "opp_any":
                    reqsets.append("\t\t<Row>\n\t\t\t<RequirementSetId>%s</RequirementSetId>\n\t\t\t<RequirementSetType>REQUIREMENTSET_TEST_ANY</RequirementSetType>\n\t\t</Row>" % rsid)
                    for j, tg in enumerate(payload):
                        req_id = "%s_RQ%d" % (mid, j)
                        rsreqs.append("\t\t<Row>\n\t\t\t<RequirementSetId>%s</RequirementSetId>\n\t\t\t<RequirementId>%s</RequirementId>\n\t\t</Row>" % (rsid, req_id))
                        reqs.append("\t\t<Row>\n\t\t\t<RequirementId>%s</RequirementId>\n\t\t\t<RequirementType>REQUIREMENT_OPPONENT_UNIT_TAG_MATCHES</RequirementType>\n\t\t</Row>" % req_id)
                        rargs.append("\t\t<Row>\n\t\t\t<RequirementId>%s</RequirementId>\n\t\t\t<Name>Tag</Name>\n\t\t\t<Value>%s</Value>\n\t\t</Row>" % (req_id, tg))
                elif kind == "near_tag":
                    reqsets.append("\t\t<Row>\n\t\t\t<RequirementSetId>%s</RequirementSetId>\n\t\t\t<RequirementSetType>REQUIREMENTSET_TEST_ALL</RequirementSetType>\n\t\t</Row>" % rsid)
                    for j, (tg, dist) in enumerate(payload):
                        req_id = "%s_RQ%d" % (mid, j)
                        rsreqs.append("\t\t<Row>\n\t\t\t<RequirementSetId>%s</RequirementSetId>\n\t\t\t<RequirementId>%s</RequirementId>\n\t\t</Row>" % (rsid, req_id))
                        reqs.append("\t\t<Row>\n\t\t\t<RequirementId>%s</RequirementId>\n\t\t\t<RequirementType>REQUIREMENT_PLOT_NEARBY_UNIT_TAG_MATCHES</RequirementType>\n\t\t</Row>" % req_id)
                        for nm, val in (("Tag", tg), ("MinDistance", 0), ("MaxDistance", dist)):
                            rargs.append("\t\t<Row>\n\t\t\t<RequirementId>%s</RequirementId>\n\t\t\t<Name>%s</Name>\n\t\t\t<Value>%s</Value>\n\t\t</Row>" % (req_id, nm, val))
                elif kind == "unit_tag":
                    reqsets.append("\t\t<Row>\n\t\t\t<RequirementSetId>%s</RequirementSetId>\n\t\t\t<RequirementSetType>REQUIREMENTSET_TEST_ALL</RequirementSetType>\n\t\t</Row>" % rsid)
                    for j, tg in enumerate(payload):
                        req_id = "%s_RQ%d" % (mid, j)
                        rsreqs.append("\t\t<Row>\n\t\t\t<RequirementSetId>%s</RequirementSetId>\n\t\t\t<RequirementId>%s</RequirementId>\n\t\t</Row>" % (rsid, req_id))
                        reqs.append("\t\t<Row>\n\t\t\t<RequirementId>%s</RequirementId>\n\t\t\t<RequirementType>REQUIREMENT_UNIT_TAG_MATCHES</RequirementType>\n\t\t</Row>" % req_id)
                        rargs.append("\t\t<Row>\n\t\t\t<RequirementId>%s</RequirementId>\n\t\t\t<Name>Tag</Name>\n\t\t\t<Value>%s</Value>\n\t\t</Row>" % (req_id, tg))
                elif kind == "unit_tag_any":
                    reqsets.append("\t\t<Row>\n\t\t\t<RequirementSetId>%s</RequirementSetId>\n\t\t\t<RequirementSetType>REQUIREMENTSET_TEST_ANY</RequirementSetType>\n\t\t</Row>" % rsid)
                    for j, tg in enumerate(payload):
                        req_id = "%s_RQ%d" % (mid, j)
                        rsreqs.append("\t\t<Row>\n\t\t\t<RequirementSetId>%s</RequirementSetId>\n\t\t\t<RequirementId>%s</RequirementId>\n\t\t</Row>" % (rsid, req_id))
                        reqs.append("\t\t<Row>\n\t\t\t<RequirementId>%s</RequirementId>\n\t\t\t<RequirementType>REQUIREMENT_UNIT_TAG_MATCHES</RequirementType>\n\t\t</Row>" % req_id)
                        rargs.append("\t\t<Row>\n\t\t\t<RequirementId>%s</RequirementId>\n\t\t\t<Name>Tag</Name>\n\t\t\t<Value>%s</Value>\n\t\t</Row>" % (req_id, tg))
            perm = "\n\t\t\t<Permanent>true</Permanent>" if m.get("permanent") else ""
            mods.append("\t\t<Row>\n\t\t\t<ModifierId>%s</ModifierId>\n\t\t\t<ModifierType>%s</ModifierType>%s%s\n\t\t</Row>" % (
                mid, m["type"], ("\n\t\t\t<SubjectRequirementSetId>%s</SubjectRequirementSetId>" % rsid) if rsid else "", perm))
            argname = m.get("argname", "Amount")
            argval = m.get("argvalue", m.get("amount"))
            margs.append("\t\t<Row>\n\t\t\t<ModifierId>%s</ModifierId>\n\t\t\t<Name>%s</Name>\n\t\t\t<Value>%s</Value>\n\t\t</Row>" % (mid, argname, argval))

    t = insert_before_last(t, "</Types>", "\n".join(types) + "\n\t")
    t = insert_before_last(t, "</TypeTags>", "\n".join(tags) + "\n\t")
    t = insert_before_last(t, "</UnitAbilities>", "\n".join(ability_rows) + "\n\t")
    t = insert_before_last(t, "</UnitAbilityModifiers>", "\n".join(uam) + "\n\t")
    t = insert_before_last(t, "</Modifiers>", "\n".join(mods) + "\n\t")
    t = insert_before_last(t, "</ModifierArguments>", "\n".join(margs) + "\n\t")
    t = insert_before_last(t, "</RequirementSets>", "\n".join(reqsets) + "\n\t")
    t = insert_before_last(t, "</RequirementSetRequirements>", "\n".join(rsreqs) + "\n\t")
    t = insert_before_last(t, "</Requirements>", "\n".join(reqs) + "\n\t")
    t = insert_before_last(t, "</RequirementArguments>", "\n".join(rargs) + "\n\t")
    return t.encode("utf-8")


# ======================================================================= CIVILIZATIONS (traits)
def patch_civilizations_xml(orig_bytes, factions):
    t = orig_bytes.decode("utf-8")
    trait_types = (
        '\t\t<Row Type="%s" Kind="KIND_TRAIT"/>\n\t\t<Row Type="%s" Kind="KIND_TRAIT"/>' % (TRAIT_US, TRAIT_RU))
    t = insert_before_last(t, "</Types>", trait_types + "\n\t")
    traits = (
        '\t\t<Row TraitType="%s" Name="LOC_%s_NAME" Description="LOC_%s_DESCRIPTION"/>\n'
        '\t\t<Row TraitType="%s" Name="LOC_%s_NAME" Description="LOC_%s_DESCRIPTION"/>'
        % (TRAIT_US, TRAIT_US, TRAIT_US, TRAIT_RU, TRAIT_RU, TRAIT_RU))
    t = insert_before_last(t, "</Traits>", traits + "\n\t")
    rows = []
    for civ, fac in sorted(factions.items()):
        tr = TRAIT_US if fac == "USA" else TRAIT_RU
        rows.append('\t\t<Row CivilizationType="%s" TraitType="%s"/>' % (civ, tr))
    t = insert_before_last(t, "</CivilizationTraits>", "\n".join(rows) + "\n\t")
    return t.encode("utf-8")


# ======================================================================= BUILDINGS
def patch_buildings_xml(orig_bytes):
    t = orig_bytes.decode("utf-8")
    rows, prereqs, yc, gpp, types = [], [], [], [], []
    for b in BD.BUILDINGS:
        types.append('\t\t<Row Type="%s" Kind="KIND_BUILDING"/>' % b["id"])
        a = {"BuildingType": b["id"], "Name": "LOC_%s_NAME" % b["id"], "Description": "LOC_%s_DESCRIPTION" % b["id"],
             "PrereqTech": b["tech"], "PrereqDistrict": b["district"], "PurchaseYield": "YIELD_GOLD",
             "Cost": b["cost"], "Maintenance": b["maint"], "AdvisorType": "ADVISOR_CONQUEST"}
        if b["outer_str"]:
            a["OuterDefenseStrength"] = b["outer_str"]
        if b["outer_hp"]:
            a["OuterDefenseHitPoints"] = b["outer_hp"]
        rows.append("\t\t<Row %s/>" % attrs_xml(a))
        if b["prereq"]:
            prereqs.append('\t\t<Row Building="%s" PrereqBuilding="%s"/>' % (b["id"], b["prereq"]))
        for y, amt in b["yields"].items():
            yc.append('\t\t<Row BuildingType="%s" YieldType="%s" YieldChange="%s"/>' % (b["id"], y, amt))
        for gp, amt in b["gp"].items():
            gpp.append('\t\t<Row BuildingType="%s" GreatPersonClassType="%s" PointsPerTurn="%s"/>' % (b["id"], gp, amt))
    t = insert_before_last(t, "</Types>", "\n".join(types) + "\n\t")
    t = insert_before_last(t, "</Buildings>", "\n".join(rows) + "\n\t")
    if prereqs:
        t = insert_before_last(t, "</BuildingPrereqs>", "\n".join(prereqs) + "\n\t")
    if yc:
        t = insert_before_last(t, "</Building_YieldChanges>", "\n".join(yc) + "\n\t")
    if gpp:
        t = insert_before_last(t, "</Building_GreatPersonPoints>", "\n".join(gpp) + "\n\t")
    # --- building modifiers --------------------------------------------------
    mods, margs, bmods = [], [], []

    def add_mod(btype, mid, mtype, args, permanent=True):
        mods.append('\t\t<Row>\n\t\t\t<ModifierId>%s</ModifierId>\n\t\t\t<ModifierType>%s</ModifierType>%s\n\t\t</Row>'
                    % (mid, mtype, '\n\t\t\t<Permanent>true</Permanent>' if permanent else ''))
        for nm, val in args:
            margs.append('\t\t<Row>\n\t\t\t<ModifierId>%s</ModifierId>\n\t\t\t<Name>%s</Name>\n\t\t\t<Value>%s</Value>\n\t\t</Row>'
                         % (mid, nm, val))
        bmods.append('\t\t<Row>\n\t\t\t<BuildingType>%s</BuildingType>\n\t\t\t<ModifierId>%s</ModifierId>\n\t\t</Row>'
                     % (btype, mid))

    # air slots for Drone Control Center
    add_mod("BUILDING_BA_DRONE_CONTROL", "BA_DRONE_CONTROL_AIR_SLOTS",
            "MODIFIER_PLAYER_DISTRICT_GRANT_AIR_SLOTS", [("Amount", 2)])

    # trained-unit refit abilities granted by buildings
    grants = {
        "BUILDING_BA_TANK_FACTORY": "ABILITY_BA_TANK_FACTORY_REFIT",
        "BUILDING_BA_JTF_BARRACKS": "ABILITY_BA_JTF_AIRBORNE",
        "BUILDING_BA_HELIFACTORY": "ABILITY_BA_HELIFACTORY_REFIT",
        "BUILDING_BA_ADV_AIRCRAFT_FACTORY": "ABILITY_BA_ADV_AIRCRAFT_REFIT",
        "BUILDING_BA_RADAR_SCHOOL": "ABILITY_BA_RADAR_SCHOOL_REFIT",
        "BUILDING_BA_NATIONAL_COMMAND": "ABILITY_BA_NCA_REFIT",
        "BUILDING_BA_ROBOTICS_CENTER": "ABILITY_BA_ROBOTICS_EXOSKELETON",
    }
    for btype, ability in grants.items():
        gid = btype.replace("BUILDING_", "") + "_GRANT"
        add_mod(btype, gid, "MODIFIER_SINGLE_CITY_GRANT_ABILITY_FOR_TRAINED_UNITS", [("AbilityType", ability)])

    # production discounts toward unit promotion classes, scoped to the eras those classes exist in
    class_eras = {}
    for u in RO.UNITS:
        class_eras.setdefault(u["promo"], set()).add(RO.TECH_ERA[u["tech"]])
    ALL_BA = sorted(class_eras)
    ALL_UNIT_ERAS = ["ERA_ANCIENT", "ERA_CLASSICAL", "ERA_MEDIEVAL", "ERA_RENAISSANCE", "ERA_INDUSTRIAL",
                     "ERA_MODERN", "ERA_ATOMIC", "ERA_INFORMATION", "ERA_FUTURE"]
    tank_classes = ["PROMOTION_CLASS_BA_HEAVY_TANK", "PROMOTION_CLASS_BA_LIGHT_TANK", "PROMOTION_CLASS_BA_ARMORED"]
    air_classes = ["PROMOTION_CLASS_AIR_FIGHTER", "PROMOTION_CLASS_AIR_BOMBER"]
    heli_classes = ["PROMOTION_CLASS_LIGHT_CAVALRY"]
    naval_classes = ["PROMOTION_CLASS_NAVAL_MELEE", "PROMOTION_CLASS_NAVAL_RANGED",
                     "PROMOTION_CLASS_NAVAL_RAIDER", "PROMOTION_CLASS_NAVAL_CARRIER"]
    prod = {
        "BUILDING_BA_TANK_FACTORY": (tank_classes, 100),
        "BUILDING_BA_JTF_BARRACKS": (["PROMOTION_CLASS_BA_INFANTRY", "PROMOTION_CLASS_RANGED"], 43),
        "BUILDING_BA_ADV_AIRCRAFT_FACTORY": (air_classes, 233),
        "BUILDING_BA_HELIFACTORY": (heli_classes, 100),
        "BUILDING_BA_RADAR_SCHOOL": (["PROMOTION_CLASS_SUPPORT"], 15),
        "BUILDING_BA_DEFENSE_PLANT": (tank_classes + ["PROMOTION_CLASS_SIEGE", "PROMOTION_CLASS_SUPPORT", "PROMOTION_CLASS_RECON"], 15),
        "BUILDING_BA_MUNITIONS_COMPLEX": (air_classes + heli_classes, 15),
        "BUILDING_BA_ARMS_CONSORTIUM": (ALL_BA, 25),
        "BUILDING_BA_NATIONAL_COMMAND": (ALL_BA, 25),
        "BUILDING_BA_DRONE_CONTROL": (["PROMOTION_CLASS_RECON"], 15),
        "BUILDING_BA_NAVAL_BASE": (naval_classes, 67),  # +67% production speed = ~40% lower cost
    }
    n = 0
    for btype, (classes, amt) in prod.items():
        for cls in classes:
            eras = sorted(class_eras[cls]) if cls in class_eras else ALL_UNIT_ERAS
            for era in eras:
                n += 1
                mid = "BA_PROD_%s_%d" % (btype.replace("BUILDING_BA_", ""), n)
                add_mod(btype, mid, "MODIFIER_PLAYER_CITIES_ADJUST_UNIT_TAG_ERA_PRODUCTION",
                        [("UnitPromotionClass", cls), ("EraType", era), ("Amount", amt)])

    # strategic resources per turn
    for btype, mid, res in (
        ("BUILDING_BA_DEFENSE_PLANT", "BA_DEFENSE_PLANT_OIL", "RESOURCE_OIL"),
        ("BUILDING_BA_MUNITIONS_COMPLEX", "BA_MUNITIONS_ALUMINUM", "RESOURCE_ALUMINUM"),
        ("BUILDING_BA_ARMS_CONSORTIUM", "BA_ARMS_OIL", "RESOURCE_OIL"),
        ("BUILDING_BA_ARMS_CONSORTIUM", "BA_ARMS_ALUMINUM", "RESOURCE_ALUMINUM"),
    ):
        add_mod(btype, mid, "MODIFIER_PLAYER_ADJUST_FREE_RESOURCE_IMPORT",
                [("ResourceType", res), ("Amount", 1)])

    # trade routes from this city / capacity
    for btype, mid, mtype, n_gold in (
        ("BUILDING_BA_TRADE_HUB", "BA_TRADE_HUB_INTL_GOLD", "MODIFIER_SINGLE_CITY_ADJUST_TRADE_ROUTE_YIELD_FOR_INTERNATIONAL", 2),
        ("BUILDING_BA_TRADE_HUB", "BA_TRADE_HUB_DOM_GOLD", "MODIFIER_SINGLE_CITY_ADJUST_TRADE_ROUTE_YIELD_FOR_DOMESTIC", 2),
        ("BUILDING_BA_FINANCIAL_CENTER", "BA_FIN_CENTER_INTL_GOLD", "MODIFIER_SINGLE_CITY_ADJUST_TRADE_ROUTE_YIELD_FOR_INTERNATIONAL", 3),
        ("BUILDING_BA_FINANCIAL_CENTER", "BA_FIN_CENTER_DOM_GOLD", "MODIFIER_SINGLE_CITY_ADJUST_TRADE_ROUTE_YIELD_FOR_DOMESTIC", 3),
        ("BUILDING_BA_ECONOMIC_HUB", "BA_ECON_HUB_INTL_GOLD", "MODIFIER_SINGLE_CITY_ADJUST_TRADE_ROUTE_YIELD_FOR_INTERNATIONAL", 4),
        ("BUILDING_BA_ECONOMIC_HUB", "BA_ECON_HUB_DOM_GOLD", "MODIFIER_SINGLE_CITY_ADJUST_TRADE_ROUTE_YIELD_FOR_DOMESTIC", 4),
        ("BUILDING_BA_ADV_RUNWAY", "BA_ADV_RUNWAY_INTL_GOLD", "MODIFIER_SINGLE_CITY_ADJUST_TRADE_ROUTE_YIELD_FOR_INTERNATIONAL", 4),
        ("BUILDING_BA_ADV_RUNWAY", "BA_ADV_RUNWAY_DOM_GOLD", "MODIFIER_SINGLE_CITY_ADJUST_TRADE_ROUTE_YIELD_FOR_DOMESTIC", 4),
    ):
        add_mod(btype, mid, mtype, [("YieldType", "YIELD_GOLD"), ("Amount", n_gold)])
    for btype, mid in (("BUILDING_BA_FINANCIAL_CENTER", "BA_FIN_CENTER_TRADE_ROUTE"),
                       ("BUILDING_BA_ECONOMIC_HUB", "BA_ECON_HUB_TRADE_ROUTE")):
        add_mod(btype, mid, "MODIFIER_PLAYER_ADJUST_TRADE_ROUTE_CAPACITY", [("Amount", 1)])

    # civil defense HQ: +5 city ranged strike strength
    add_mod("BUILDING_BA_CIVIL_DEFENSE_HQ", "BA_CIV_DEFENSE_RANGED_STRIKE",
            "MODIFIER_PLAYER_CITIES_ADJUST_RANGED_STRIKE", [("Amount", 5)])

    # National Command Authority: +1 Military policy slot
    add_mod("BUILDING_BA_NATIONAL_COMMAND", "BA_NATIONAL_COMMAND_MIL_SLOT",
            "MODIFIER_PLAYER_CULTURE_ADJUST_GOVERNMENT_SLOTS_MODIFIER", [("GovernmentSlotType", "SLOT_MILITARY")])

    t = insert_before_last(t, "</Modifiers>", "\n".join(mods) + "\n\t")
    t = insert_before_last(t, "</ModifierArguments>", "\n".join(margs) + "\n\t")
    t = insert_before_last(t, "</BuildingModifiers>", "\n".join(bmods) + "\n\t")
    return t.encode("utf-8")


def patch_improvements_xml(orig_bytes):
    t = orig_bytes.decode("utf-8")
    types, rows, terrains, builders = [], [], [], []
    for imp in IM.IMPROVEMENTS:
        iid = imp["id"]
        types.append('\t\t<Row Type="%s" Kind="KIND_IMPROVEMENT"/>' % iid)
        a = {"ImprovementType": iid, "Name": "LOC_%s_NAME" % iid, "Description": "LOC_%s_DESCRIPTION" % iid,
             "Icon": imp["icon"], "PlunderType": "NO_PLUNDER", "Buildable": "true",
             "PrereqTech": imp["tech"],
             "CanBuildOutsideTerritory": "true" if imp["can_build_outside"] else "false",
             "AirSlots": imp["air_slots"], "Appeal": imp["appeal"]}
        if imp.get("weapon_slots"):
            a["WeaponSlots"] = imp["weapon_slots"]
        rows.append("\t\t<Row %s/>" % attrs_xml(a))
        for terr in imp["terrains"]:
            terrains.append('\t\t<Row ImprovementType="%s" TerrainType="%s"/>' % (iid, terr))
        builders.append('\t\t<Row ImprovementType="%s" UnitType="UNIT_MILITARY_ENGINEER"/>' % iid)
    t = insert_before_last(t, "</Types>", "\n".join(types) + "\n\t")
    t = insert_before_last(t, "</Improvements>", "\n".join(rows) + "\n\t")
    t = insert_before_last(t, "</Improvement_ValidTerrains>", "\n".join(terrains) + "\n\t")
    t = insert_before_last(t, "</Improvement_ValidBuildUnits>", "\n".join(builders) + "\n\t")
    return t.encode("utf-8")


# ======================================================================= PROMOTION TREES
_CS = "MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH"
_RNG = "MODIFIER_UNIT_ADJUST_ATTACK_RANGE"
_ATK = "MODIFIER_UNIT_ADJUST_NUM_ATTACKS"
_MOV = "MODIFIER_PLAYER_UNIT_ADJUST_MOVEMENT"
_SGT = "MODIFIER_PLAYER_UNIT_ADJUST_SIGHT"
_PH = "PROMOTION_CLASS_BA_HEAVY_TANK"
_PL = "PROMOTION_CLASS_BA_LIGHT_TANK"
_PA = "PROMOTION_CLASS_BA_ARMORED"
_PI = "PROMOTION_CLASS_BA_INFANTRY"
BA_PROMO_CLASSES = [(_PH, "Heavy Tank"), (_PL, "Light Tank"), (_PA, "Armoured Vehicle"),
                    ("PROMOTION_CLASS_BA_INFANTRY", "Infantry"),
                    ("PROMOTION_CLASS_BA_MISSILE", "Conventional Missile Battery")]
# (type, name, desc, level, col, class, [prereqs], [(modtype, amount)])
BA_PROMOTIONS = [
    ("PROMOTION_BA_HT_REACTIVE_ARMOR", "Reactive Armor", "+6 [ICON_Strength] Combat Strength.", 1, 1, _PH, [], [(_CS, 6)]),
    ("PROMOTION_BA_HT_STABILIZER", "Stabilizer", "+1 Attack Range.", 1, 3, _PH, [], [(_RNG, 1)]),
    ("PROMOTION_BA_HT_HUNTER_KILLER", "Hunter-Killer", "+10 [ICON_Strength] Combat Strength.", 2, 1, _PH, ["PROMOTION_BA_HT_REACTIVE_ARMOR"], [(_CS, 10)]),
    ("PROMOTION_BA_HT_OPTICS", "Thermal Optics", "+1 Sight.", 2, 3, _PH, ["PROMOTION_BA_HT_STABILIZER"], [(_SGT, 1)]),
    ("PROMOTION_BA_HT_AUTOLOADER", "Autoloader", "Can attack twice per turn.", 3, 1, _PH, ["PROMOTION_BA_HT_HUNTER_KILLER"], [(_ATK, 1)]),
    ("PROMOTION_BA_HT_EXT_RANGE", "Extended Range", "+1 Attack Range.", 3, 3, _PH, ["PROMOTION_BA_HT_OPTICS"], [(_RNG, 1)]),
    ("PROMOTION_BA_HT_ACE_CREW", "Ace Crew", "+12 [ICON_Strength] Combat Strength.", 4, 2, _PH, ["PROMOTION_BA_HT_AUTOLOADER", "PROMOTION_BA_HT_EXT_RANGE"], [(_CS, 12)]),
    ("PROMOTION_BA_LT_SLIPSTREAM", "Slipstream", "+1 Movement.", 1, 1, _PL, [], [(_MOV, 1)]),
    ("PROMOTION_BA_LT_SHARPSHOOTER", "Sharpshooter", "+5 [ICON_Strength] Combat Strength.", 1, 3, _PL, [], [(_CS, 5)]),
    ("PROMOTION_BA_LT_HIT_AND_RUN", "Hit and Run", "+1 Movement.", 2, 1, _PL, ["PROMOTION_BA_LT_SLIPSTREAM"], [(_MOV, 1)]),
    ("PROMOTION_BA_LT_TWIN_FEED", "Twin Feed", "Can attack twice per turn.", 2, 3, _PL, ["PROMOTION_BA_LT_SHARPSHOOTER"], [(_ATK, 1)]),
    ("PROMOTION_BA_LT_GHOST", "Ghost Cavalry", "+8 [ICON_Strength] Combat Strength.", 3, 1, _PL, ["PROMOTION_BA_LT_HIT_AND_RUN"], [(_CS, 8)]),
    ("PROMOTION_BA_LT_OUTFLANK", "Outflank", "+8 [ICON_Strength] Combat Strength.", 3, 3, _PL, ["PROMOTION_BA_LT_TWIN_FEED"], [(_CS, 8)]),
    ("PROMOTION_BA_LT_APEX", "Apex Predator", "+10 [ICON_Strength] Combat Strength and +1 Movement.", 4, 2, _PL, ["PROMOTION_BA_LT_GHOST", "PROMOTION_BA_LT_OUTFLANK"], [(_CS, 10), (_MOV, 1)]),
    ("PROMOTION_BA_AV_SLAT_ARMOR", "Slat Armor", "+6 [ICON_Strength] Combat Strength.", 1, 1, _PA, [], [(_CS, 6)]),
    ("PROMOTION_BA_AV_BUSHMASTER", "Bushmaster", "+6 [ICON_Strength] Combat Strength.", 1, 3, _PA, [], [(_CS, 6)]),
    ("PROMOTION_BA_AV_MECH_ASSAULT", "Mechanized Assault", "+1 Movement.", 2, 1, _PA, ["PROMOTION_BA_AV_SLAT_ARMOR"], [(_MOV, 1)]),
    ("PROMOTION_BA_AV_GRENADIERS", "Grenadiers", "+8 [ICON_Strength] Combat Strength.", 2, 3, _PA, ["PROMOTION_BA_AV_BUSHMASTER"], [(_CS, 8)]),
    ("PROMOTION_BA_AV_IRON_SCREEN", "Iron Screen", "+10 [ICON_Strength] Combat Strength.", 3, 1, _PA, ["PROMOTION_BA_AV_MECH_ASSAULT"], [(_CS, 10)]),
    ("PROMOTION_BA_AV_SUPPRESSION", "Suppression", "+10 [ICON_Strength] Combat Strength.", 3, 3, _PA, ["PROMOTION_BA_AV_GRENADIERS"], [(_CS, 10)]),
    ("PROMOTION_BA_AV_SPEARHEAD", "Spearhead", "+10 [ICON_Strength] Combat Strength and +1 Movement.", 4, 2, _PA, ["PROMOTION_BA_AV_IRON_SCREEN", "PROMOTION_BA_AV_SUPPRESSION"], [(_CS, 10), (_MOV, 1)]),
    # --- BA infantry: field training -> EXOSKELETON -> three specialised exo branches
    ("PROMOTION_BA_INF_DRILL", "Drill", "+4 [ICON_Strength] Combat Strength.", 1, 1, _PI, [], [(_CS, 4)]),
    ("PROMOTION_BA_INF_MARKSMANSHIP", "Marksmanship", "+4 [ICON_Strength] Combat Strength.", 1, 3, _PI, [], [(_CS, 4)]),
    ("PROMOTION_BA_INF_VETERAN", "Veteran Squad", "+6 [ICON_Strength] Combat Strength.", 2, 1, _PI, ["PROMOTION_BA_INF_DRILL"], [(_CS, 6)]),
    ("PROMOTION_BA_INF_ASSAULT_TRAINING", "Assault Training", "+6 [ICON_Strength] Combat Strength.", 2, 3, _PI, ["PROMOTION_BA_INF_MARKSMANSHIP"], [(_CS, 6)]),
    ("PROMOTION_BA_INF_EXOSKELETON", "Exoskeleton", "+8 [ICON_Strength] Combat Strength. Unlocks three specialised exoskeleton branches.", 3, 2, _PI, ["PROMOTION_BA_INF_VETERAN", "PROMOTION_BA_INF_ASSAULT_TRAINING"], [(_CS, 8)]),
    ("PROMOTION_BA_INF_EXO_ASSAULT", "Assault Exoskeleton", "+12 [ICON_Strength] Combat Strength.", 4, 1, _PI, ["PROMOTION_BA_INF_EXOSKELETON"], [(_CS, 12)]),
    ("PROMOTION_BA_INF_EXO_JUGGERNAUT", "Juggernaut Exoskeleton", "+12 [ICON_Strength] Combat Strength.", 4, 2, _PI, ["PROMOTION_BA_INF_EXOSKELETON"], [(_CS, 12)]),
    ("PROMOTION_BA_INF_EXO_RECON", "Recon Exoskeleton", "+1 Movement and +1 Sight.", 4, 3, _PI, ["PROMOTION_BA_INF_EXOSKELETON"], [(_MOV, 1), (_SGT, 1)]),
]


def patch_unitpromotions_xml(orig_bytes):
    t = orig_bytes.decode("utf-8")
    types, pclasses, prows, prereqs, pmods, mods, margs = [], [], [], [], [], [], []
    for ctype, _label in BA_PROMO_CLASSES:
        types.append('\t\t<Row Type="%s" Kind="KIND_PROMOTION_CLASS"/>' % ctype)
        pclasses.append('\t\t<Row PromotionClassType="%s" Name="LOC_%s_NAME"/>' % (ctype, ctype))
    for ptype, name, desc, level, col, cls, pre, mlist in BA_PROMOTIONS:
        types.append('\t\t<Row Type="%s" Kind="KIND_PROMOTION"/>' % ptype)
        prows.append('\t\t<Row UnitPromotionType="%s" Name="LOC_%s_NAME" Description="LOC_%s_DESCRIPTION" Level="%d" Column="%d" Specialization="" PromotionClass="%s"/>' % (ptype, ptype, ptype, level, col, cls))
        for pr in pre:
            prereqs.append('\t\t<Row UnitPromotion="%s" PrereqUnitPromotion="%s"/>' % (ptype, pr))
        for i, (mtype, amt) in enumerate(mlist):
            mid = "%s_MOD%d" % (ptype.replace("PROMOTION_", ""), i)
            pmods.append('\t\t<Row>\n\t\t\t<UnitPromotionType>%s</UnitPromotionType>\n\t\t\t<ModifierId>%s</ModifierId>\n\t\t</Row>' % (ptype, mid))
            mods.append('\t\t<Row>\n\t\t\t<ModifierId>%s</ModifierId>\n\t\t\t<ModifierType>%s</ModifierType>\n\t\t</Row>' % (mid, mtype))
            margs.append('\t\t<Row>\n\t\t\t<ModifierId>%s</ModifierId>\n\t\t\t<Name>Amount</Name>\n\t\t\t<Value>%s</Value>\n\t\t</Row>' % (mid, amt))
    t = insert_before_last(t, "</Types>", "\n".join(types) + "\n\t")
    t = insert_before_last(t, "</UnitPromotionClasses>", "\n".join(pclasses) + "\n\t")
    t = insert_before_last(t, "</UnitPromotions>", "\n".join(prows) + "\n\t")
    t = insert_before_last(t, "</UnitPromotionPrereqs>", "\n".join(prereqs) + "\n\t")
    t = insert_before_last(t, "</UnitPromotionModifiers>", "\n".join(pmods) + "\n\t")
    t = insert_before_last(t, "</Modifiers>", "\n".join(mods) + "\n\t")
    t = insert_before_last(t, "</ModifierArguments>", "\n".join(margs) + "\n\t")
    return t.encode("utf-8")


# ======================================================================= TEXT
def build_text_rows():
    names, others = [], []

    def row(tag, text, target):
        target.append('\t\t<Row Tag="%s">\n\t\t\t<Text>%s</Text>\n\t\t</Row>' % (tag, esc(text)))

    # traits
    row("LOC_%s_NAME" % TRAIT_US, "Air-Ground Task Force", others)
    row("LOC_%s_DESCRIPTION" % TRAIT_US,
        "United States-aligned forces. US fighter and bomber aircraft have +1 extended Range; US forces field the Abrams armor line, Patriot air defense, HIMARS and the full American arsenal.", others)
    row("LOC_%s_NAME" % TRAIT_RU, "Integrated Air Defense", others)
    row("LOC_%s_DESCRIPTION" % TRAIT_RU,
        "Russian-aligned forces. Russian SAM systems gain +3 Combat Strength against aircraft and helicopters, and Russian rocket artillery costs 20% less to build.", others)
    # units (display names carry a [Category] prefix so the flat production list reads as groups)
    short = {"heavy_tank": "Heavy Tank", "light_tank": "Light Tank", "armored": "Armoured Vehicle",
             "infantry": "Infantry", "specops": "Special Forces", "mg": "Ranged", "atgm": "ATGM Team",
             "shorad": "SHORAD", "sam": "SAM", "spg": "SPG", "mlrs": "MLRS", "recon": "Recon",
             "drone": "Drone", "heli": "Helicopter", "fighter": "Fighter", "bomber": "Bomber",
             "missile": "Missile"}
    for u in RO.UNITS:
        row("LOC_%s_NAME" % u["id"], "[%s] %s" % (short[u["role"]], u["name"]), names)
        row("LOC_%s_DESCRIPTION" % u["id"], unit_description(u), others)
    # abilities
    for ab in AB.ABILITIES:
        row("LOC_%s_NAME" % ab["id"], ab["name"], others)
        row("LOC_%s_DESCRIPTION" % ab["id"], ab["desc"], others)
    # buildings
    for b in BD.BUILDINGS:
        row("LOC_%s_NAME" % b["id"], b["name"], others)
        row("LOC_%s_DESCRIPTION" % b["id"], b["desc"], others)
    # promotion classes & promotions
    for ctype, label in BA_PROMO_CLASSES:
        row("LOC_%s_NAME" % ctype, label, others)
    for ptype, name, desc, level, col, cls, pre, mlist in BA_PROMOTIONS:
        row("LOC_%s_NAME" % ptype, name, others)
        row("LOC_%s_DESCRIPTION" % ptype, desc, others)
    # improvements
    for imp in IM.IMPROVEMENTS:
        row("LOC_%s_NAME" % imp["id"], imp["name"], others)
        row("LOC_%s_DESCRIPTION" % imp["id"], imp["desc"], others)
    return "\n".join(names) + "\n", "\n".join(others) + "\n"


def patch_text_file(orig_bytes, payload):
    t = orig_bytes.decode("utf-8")
    t = insert_before_last(t, "</BaseGameText>", payload)
    return t.encode("utf-8")


# ======================================================================= ICONS (aliases for now)
def patch_icons_units(orig_bytes, icon_index):
    """Register our Broken Arrow icon atlas and point every BA unit's unit icon at it."""
    t = orig_bytes.decode("utf-8")
    atl_rows, def_rows = [], []
    for size in (80, 50, 38, 32, 22):
        atl_rows.append('\t\t<Row Name="ICON_ATLAS_BA_UNITS" IconSize="%d" IconsPerRow="12" IconsPerColumn="6" Filename="BA_Units%d.dds"/>' % (size, size))
    for u in RO.UNITS:
        idx = icon_index[u["icon"]]
        def_rows.append('\t\t<Row Name="ICON_%s" Atlas="ICON_ATLAS_BA_UNITS" Index="%d"/>' % (u["id"], idx))
        def_rows.append('\t\t<Row Name="ICON_%s_FOW" Atlas="ICON_ATLAS_BA_UNITS" Index="%d"/>' % (u["id"], idx))
    t = insert_before_last(t, "</IconTextureAtlases>", "\n".join(atl_rows) + "\n\t")
    t = insert_before_last(t, "</IconDefinitions>", "\n".join(def_rows) + "\n\t")
    return t.encode("utf-8")


BUILDING_ATLAS_SIZES = (128, 80, 50, 38, 32, 22)


def patch_icons_buildings(orig_bytes, building_index):
    """Register our custom building-icon atlas and point every BA building icon at it."""
    t = orig_bytes.decode("utf-8")
    atl_rows, rows = [], []
    for size in BUILDING_ATLAS_SIZES:
        atl_rows.append('\t\t<Row Name="ICON_ATLAS_BA_BUILDINGS" IconSize="%d" IconsPerRow="8" IconsPerColumn="4" Filename="BA_Buildings%d.dds"/>' % (size, size))
    for b in BD.BUILDINGS:
        rows.append('\t\t<Row Name="ICON_%s" Atlas="ICON_ATLAS_BA_BUILDINGS" Index="%d"/>' % (b["id"], building_index[b["id"]]))
    for imp in IM.IMPROVEMENTS:
        rows.append('\t\t<Row Name="%s" Atlas="ICON_ATLAS_BA_BUILDINGS" Index="%d"/>' % (imp["icon"], imp["icon_atlas_index"]))
    t = insert_before_last(t, "</IconTextureAtlases>", "\n".join(atl_rows) + "\n\t")
    t = insert_before_last(t, "</IconDefinitions>", "\n".join(rows) + "\n\t")
    return t.encode("utf-8")


def load_vanilla_building_icons(mainzip):
    import re
    icons = {}
    for n in ("Base/Assets/UI/Icons/Icons_Buildings.xml",):
        t = mainzip.read(n).decode("utf-8")
        for m in re.finditer(r'<Row Name="(ICON_BUILDING_[A-Z0-9_]+)"\s+Atlas="([^"]+)"\s+Index="(\d+)"', t):
            icons.setdefault(m.group(1), (m.group(2), m.group(3)))
    # expansion icons
    for zp, path in ((os.path.join(PHONE, "patch.com.netflix.NGP.Civilization6.obb"),
                      "DLC/Expansion2/Data/Expansion2_Icons_Buildings.xml"),):
        try:
            with zipfile.ZipFile(zp) as z2:
                t = z2.read(path).decode("utf-8")
                for m in re.finditer(r'<Row Name="(ICON_BUILDING_[A-Z0-9_]+)"\s+Atlas="([^"]+)"\s+Index="(\d+)"', t):
                    icons.setdefault(m.group(1), (m.group(2), m.group(3)))
        except Exception as e:
            print("warn: expansion icons not read:", e)
    return icons


def patch_civ6common_lua(orig_bytes):
    """Loading screen unique list: keep each civ's own exclusive units only (hide BA units)."""
    t = orig_bytes.decode("utf-8")
    total = 0
    for nl in ("\r\n", "\n"):
        for v in ("has_trait", "traits"):
            old = 'if(%s[trait] == true) then' % v + nl + '\t\t\t\tlocal description :string = Locale.Lookup("LOC_LOADING_"..row.Domain);'
            new = 'if(%s[trait] == true and string.sub(row.UnitType, 1, 8) ~= "UNIT_BA_") then' % v + nl + '\t\t\t\tlocal description :string = Locale.Lookup("LOC_LOADING_"..row.Domain);'
            c = t.count(old)
            if c:
                t = t.replace(old, new)
                total += c
    assert total == 2, "Civ6Common unique-unit filter expected 2 sites, got %d" % total
    return t.encode("utf-8")


# ======================================================================= ART DEFS
def patch_artdef(orig_bytes, template_map, exp_art_path=None):
    """Clone the units.artdef element of each template unit for every new unit id.
    Templates missing from Base artdef (GS units like UNIT_SPEC_OPS / UNIT_DRONE) are
    sourced from the Expansion2 artdef."""
    root = ET.fromstring(orig_bytes)
    units_col = None
    for c in root.find("m_RootCollections").findall("Element"):
        cn = c.find("m_CollectionName")
        if cn is not None and cn.get("text") == "Units":
            units_col = c
            break
    if units_col is None:
        raise RuntimeError("Units collection not found in artdef")
    existing = {e.find("m_Name").get("text"): e for e in units_col.findall("Element") if e.find("m_Name") is not None}
    exp_existing = {}
    if exp_art_path and os.path.exists(exp_art_path):
        eroot = ET.parse(exp_art_path).getroot()
        for c in eroot.find("m_RootCollections").findall("Element"):
            cn = c.find("m_CollectionName")
            if cn is not None and cn.get("text") == "Units":
                for e in c.findall("Element"):
                    nm = e.find("m_Name")
                    if nm is not None:
                        exp_existing[nm.get("text")] = e
                break
    added = 0
    for new_id, tmpl in sorted(template_map.items()):
        if new_id in existing:
            continue
        src = existing.get(tmpl) or exp_existing.get(tmpl)
        if src is None:
            print("  artdef: template missing", tmpl, "for", new_id)
            continue
        clone = copy.deepcopy(src)
        clone.find("m_Name").set("text", new_id)
        units_col.append(clone)
        added += 1
    body = ET.tostring(root, encoding="unicode")
    return ('<?xml version="1.0" encoding="UTF-8" ?>\n' + body).encode("utf-8"), added


# ======================================================================= BUILDING ART
BUILDING_ART_TEMPLATES = {
    "BUILDING_BA_HELIPAD": "BUILDING_HANGAR",
    "BUILDING_BA_HELIFACTORY": "BUILDING_AIRPORT",
    "BUILDING_BA_ADV_AIRCRAFT_FACTORY": "BUILDING_ELECTRONICS_FACTORY",
    "BUILDING_BA_ADV_RUNWAY": "BUILDING_AIRPORT",
    "BUILDING_BA_DRONE_CONTROL": "BUILDING_BROADCAST_CENTER",
    "BUILDING_BA_TANK_FACTORY": "BUILDING_FACTORY",
    "BUILDING_BA_JTF_BARRACKS": "BUILDING_BARRACKS",
    "BUILDING_BA_DEFENSE_PLANT": "BUILDING_WORKSHOP",
    "BUILDING_BA_MUNITIONS_COMPLEX": "BUILDING_FACTORY",
    "BUILDING_BA_ARMS_CONSORTIUM": "BUILDING_POWER_PLANT",
    "BUILDING_BA_RADAR_SCHOOL": "BUILDING_RESEARCH_LAB",
    "BUILDING_BA_ROBOTICS_CENTER": "BUILDING_BROADCAST_CENTER",
    "BUILDING_BA_TRADE_HUB": "BUILDING_MARKET",
    "BUILDING_BA_FINANCIAL_CENTER": "BUILDING_BANK",
    "BUILDING_BA_ECONOMIC_HUB": "BUILDING_STOCK_EXCHANGE",
    "BUILDING_BA_CIVIL_DEFENSE_HQ": "BUILDING_STAR_FORT",
    "BUILDING_BA_BUNKER_NETWORK": "BUILDING_CASTLE",
    "BUILDING_BA_NAVAL_BASE": "BUILDING_SEAPORT",
    "BUILDING_BA_NATIONAL_COMMAND": "BUILDING_MILITARY_ACADEMY",
}


def clone_artdef_collection(orig_bytes, collection_name, templates):
    root = ET.fromstring(orig_bytes)
    col = None
    for c in root.find("m_RootCollections").findall("Element"):
        cn = c.find("m_CollectionName")
        if cn is not None and cn.get("text") == collection_name:
            col = c
            break
    if col is None:
        raise RuntimeError("%s collection not found" % collection_name)
    existing = {e.find("m_Name").get("text"): e for e in col.findall("Element") if e.find("m_Name") is not None}
    added = 0
    new_elems = []
    for new_id, tmpl in sorted(templates.items()):
        if new_id in existing:
            continue
        src = existing.get(tmpl)
        if src is None:
            print("  artdef: template missing", tmpl, "for", new_id)
            continue
        clone = copy.deepcopy(src)
        clone.find("m_Name").set("text", new_id)
        col.append(clone)
        new_elems.append(clone)
        added += 1
    return root, new_elems, added


def clone_building_elements(orig_bytes, templates):
    return clone_artdef_collection(orig_bytes, "Building", templates)


def patch_building_artdef(orig_bytes):
    root, _, added = clone_building_elements(orig_bytes, BUILDING_ART_TEMPLATES)
    return ('<?xml version="1.0" encoding="UTF-8" ?>\n' + ET.tostring(root, encoding="unicode")).encode("utf-8"), added


IMPROVEMENT_ART_TEMPLATES = {
    "IMPROVEMENT_BA_LAUNCH_PAD": "IMPROVEMENT_MISSILE_SILO",
    "IMPROVEMENT_BA_FIELD_HELIPAD": "IMPROVEMENT_AIRSTRIP",
    "IMPROVEMENT_BA_ADV_FIELD_RUNWAY": "IMPROVEMENT_AIRSTRIP",
}


def patch_improvements_artdef(orig_bytes):
    root, _, added = clone_artdef_collection(orig_bytes, "Improvement", IMPROVEMENT_ART_TEMPLATES)
    return ('<?xml version="1.0" encoding="UTF-8" ?>\n' + ET.tostring(root, encoding="unicode")).encode("utf-8"), added


# ======================================================================= ZIP
DROP_OVERLAY = [
    "DLC/Australia/Platforms/Android/Audio/Chinese(PRC)/317183218.wem",
    "DLC/Australia/Platforms/Android/Audio/Chinese(Taiwan)/531726352.wem",
    "DLC/Australia/Platforms/Android/Audio/Chinese(Taiwan)/799499595.wem",
    "DLC/Australia/Platforms/Android/Audio/French(France)/219037663.wem",
    "DLC/Australia/Platforms/Android/Audio/French(France)/746841314.wem",
    "DLC/Australia/Platforms/Android/Audio/English(US)/319549381.wem",
    "DLC/Australia/Platforms/Android/Audio/Chinese(Taiwan)/DLC03_Speech_Localized.bnk",
    "DLC/Australia/Platforms/Android/Audio/Chinese(Taiwan)/DLC03_Speech_Localized.txt",
    "DLC/Australia/Platforms/Android/Audio/Chinese(Taiwan)/DLC03_Speech_Localized.xml",
    "DLC/Australia/Platforms/Android/Audio/French(France)/DLC03_Speech_Localized.bnk",
    "DLC/Australia/Platforms/Android/Audio/French(France)/DLC03_Speech_Localized.txt",
    "DLC/Australia/Platforms/Android/Audio/French(France)/DLC03_Speech_Localized.xml",
    "DLC/Australia/Platforms/Android/Audio/English(US)/DLC03_Speech_Localized.bnk",
    "DLC/Australia/Platforms/Android/Audio/English(US)/DLC03_Speech_Localized.txt",
    "DLC/Australia/Platforms/Android/Audio/English(US)/DLC03_Speech_Localized.xml",
    # scenario-only fallback artwork hotfix (frees ~2.8 MB for icon atlases + artdefs)
    "DLC/PolandScenario/Platforms/Android/BLPs/LeaderFallbackImages.blp",
]


def build_zip(patched, extra_files):
    """extra_files: dict path -> bytes for brand-new entries (icons/artdef etc.)."""
    with open(ORIG_OVERLAY, "rb") as f:
        orig = f.read()
    oz = zipfile.ZipFile(ORIG_OVERLAY)
    out = bytearray()
    central = []

    def add_central(name, ver_need, flags, method, mtime, mdate, crc, csize, usize, int_attr, ext_attr, offset):
        central.append(struct.pack("<IHHHHHHIIIHHHHHII", 0x02014B50, 20, ver_need, flags, method, mtime, mdate,
                                   crc, csize, usize, len(name), 0, 0, 0, int_attr, ext_attr, offset) + name)

    dropped = 0
    for info in oz.infolist():
        if info.filename in DROP_OVERLAY:
            dropped += 1
            continue
        off = info.header_offset
        (sig, ver_need, flags, method, mtime, mdate, crc, csize, usize, fnlen, extralen) = struct.unpack_from("<IHHHHHIIIHH", orig, off)
        assert sig == 0x04034B50 and not (flags & 0x08), info.filename
        rec_len = 30 + fnlen + extralen + csize
        new_off = len(out)
        out += orig[off:off + rec_len]
        add_central(orig[off + 30:off + 30 + fnlen], ver_need, flags, method, mtime, mdate, crc, csize, usize,
                    info.internal_attr, info.external_attr, new_off)
    existing = set(oz.namelist())

    dt = datetime.datetime(2026, 12, 21, 12, 0, 0)
    dos_time = (dt.hour << 11) | (dt.minute << 5) | (dt.second // 2)
    dos_date = ((dt.year - 1980) << 9) | (dt.month << 5) | dt.day

    def add_entry(name, raw, compress=True):
        name_b = name.encode("ascii")
        if compress:
            c = zlib.compressobj(9, zlib.DEFLATED, -15)
            comp = c.compress(raw) + c.flush()
            method = 8
        else:
            comp = raw
            method = 0
        crc = zlib.crc32(raw) & 0xFFFFFFFF
        new_off = len(out)
        out.extend(struct.pack("<IHHHHHIIIHH", 0x04034B50, 20, 0, method, dos_time, dos_date, crc, len(comp), len(raw), len(name_b), 0))
        out.extend(name_b)
        out.extend(comp)
        add_central(name_b, 20, 0, method, dos_time, dos_date, crc, len(comp), len(raw), 0, 0o644 << 16, new_off)

    for name in sorted(patched):
        add_entry(name, patched[name])
    for name in sorted(extra_files):
        add_entry(name, extra_files[name], compress=not name.lower().endswith((".dds", ".png", ".jpg")))

    # padding entry
    pad_name = b"_overlay_pad.bin"
    L = len(pad_name)
    central_existing = sum(len(c) for c in central)
    overhead = (30 + L) + (46 + L) + 22
    pad_len = TARGET_SIZE - len(out) - overhead - central_existing
    if pad_len < 0:
        raise SystemExit("OVERLAY TOO BIG by %d bytes - add more DROP_OVERLAY entries or move files to main.obb" % (-pad_len))
    pad_crc = zlib.crc32(b"\0" * pad_len) & 0xFFFFFFFF
    pad_off = len(out)
    out.extend(struct.pack("<IHHHHHIIIHH", 0x04034B50, 20, 0, 0, dos_time, dos_date, pad_crc, pad_len, pad_len, L, 0))
    out.extend(pad_name + b"\0" * pad_len)
    add_central(pad_name, 20, 0, 0, dos_time, dos_date, pad_crc, pad_len, pad_len, 0, 0o644 << 16, pad_off)

    cd_offset = len(out)
    cd = b"".join(central)
    out += cd
    out += struct.pack("<IHHHHIIH", 0x06054B50, 0, 0, len(central), len(central), len(cd), cd_offset, 0)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(out)
    print("overlay built: %d bytes (target %d), dropped %d hotfix entries, pad %d" % (len(out), TARGET_SIZE, dropped, pad_len))


# ======================================================================= MAIN
def main():
    with open(os.path.join(HERE, "factions.json"), encoding="utf-8") as f:
        factions = json.load(f)["factions"]
    patched = {}
    templates = {}
    with zipfile.ZipFile(MAIN_OBB) as mainzip:
        patched["Base/Assets/Gameplay/Data/Units.xml"] = patch_units_xml(mainzip.read("Base/Assets/Gameplay/Data/Units.xml"))
        patched["Base/Assets/Gameplay/Data/UnitAbilities.xml"] = patch_unitabilities_xml(mainzip.read("Base/Assets/Gameplay/Data/UnitAbilities.xml"))
        patched["Base/Assets/Gameplay/Data/UnitPromotions.xml"] = patch_unitpromotions_xml(mainzip.read("Base/Assets/Gameplay/Data/UnitPromotions.xml"))
        patched["Base/Assets/Gameplay/Data/Civilizations.xml"] = patch_civilizations_xml(mainzip.read("Base/Assets/Gameplay/Data/Civilizations.xml"), factions)
        patched["Base/Assets/Gameplay/Data/Buildings.xml"] = patch_buildings_xml(mainzip.read("Base/Assets/Gameplay/Data/Buildings.xml"))
        names_payload, others_payload = build_text_rows()
        for base in ("Base/Assets/Text/en_US/Types_Text.xml", "Base/Platforms/Phone/Assets/Text/en_US/Types_Text.xml"):
            patched[base] = patch_text_file(mainzip.read(base), names_payload)
        for base in ("Base/Assets/Text/en_US/Units_Text.xml", "Base/Platforms/Phone/Assets/Text/en_US/Units_Text.xml"):
            patched[base] = patch_text_file(mainzip.read(base), others_payload)
        atlas = json.load(open(os.path.join(ROOT, "build", "icons", "atlas_map.json"), encoding="utf-8"))
        icon_index = atlas["indices"]
        for base in ("Base/Assets/UI/Icons/Icons_Units.xml", "Base/Platforms/Phone/Assets/UI/Icons/Icons_Units.xml", "Base/Platforms/Tablet/Assets/UI/Icons/Icons_Units.xml"):
            patched[base] = patch_icons_units(mainzip.read(base), icon_index)
        bmap = json.load(open(os.path.join(ROOT, "build", "icons", "building_atlas_map.json"), encoding="utf-8"))["indices"]
        for base in ("Base/Assets/UI/Icons/Icons_Buildings.xml", "Base/Platforms/Phone/Assets/UI/Icons/Icons_Buildings.xml", "Base/Platforms/Tablet/Assets/UI/Icons/Icons_Buildings.xml"):
            if base in mainzip.namelist():
                patched[base] = patch_icons_buildings(mainzip.read(base), bmap)
        # loading screen: don't list BA units as unique units of every civ
        for base in ("Base/Assets/UI/Civ6Common.lua", "Base/Platforms/Phone/Assets/UI/Civ6Common.lua", "Base/Platforms/Tablet/Assets/UI/Civ6Common.lua"):
            patched[base] = patch_civ6common_lua(mainzip.read(base))
        # --- art definitions: clone template unit elements for every BA unit
        template_map = {u["id"]: u["art"] for u in RO.UNITS}
        exp_art = os.path.join(ROOT, "reference", "civ6", "patch", "DLC", "Expansion2", "ArtDefs", "Units.artdef")
        orig_art = mainzip.read("Base/ArtDefs/Units.artdef")
        art_bytes, added = patch_artdef(orig_art, template_map, exp_art)
        patched["Base/ArtDefs/Units.artdef"] = art_bytes
        print("artdef: added %d unit elements, new size %.1f MB" % (added, len(art_bytes) / 1e6))
        b_art_bytes, b_added = patch_building_artdef(mainzip.read("Base/ArtDefs/Buildings.artdef"))
        patched["Base/ArtDefs/Buildings.artdef"] = b_art_bytes
        print("building artdef: added %d building elements, new size %.1f KB" % (b_added, len(b_art_bytes) / 1e3))
        i_art_bytes, i_added = patch_improvements_artdef(mainzip.read("Base/ArtDefs/Improvements.artdef"))
        patched["Base/ArtDefs/Improvements.artdef"] = i_art_bytes
        print("improvement artdef: added %d improvement elements, new size %.1f KB" % (i_added, len(i_art_bytes) / 1e3))
        patched["Base/Assets/Gameplay/Data/Improvements.xml"] = patch_improvements_xml(mainzip.read("Base/Assets/Gameplay/Data/Improvements.xml"))
    extra_files = {}
    icon_dir = os.path.join(ROOT, "build", "icons")
    for size in (80, 50, 38, 32, 22):
        extra_files["Base/Assets/UI/Icons/BA_Units%d.dds" % size] = open(os.path.join(icon_dir, "BA_Units%d.dds" % size), "rb").read()
    for size in BUILDING_ATLAS_SIZES:
        extra_files["Base/Assets/UI/Icons/BA_Buildings%d.dds" % size] = open(os.path.join(icon_dir, "BA_Buildings%d.dds" % size), "rb").read()
    # validate XML of patched files (Lua overrides are not XML)
    for k, v in patched.items():
        if not k.endswith(".lua"):
            ET.fromstring(v)
    build_zip(patched, extra_files)
    print("patched files:", len(patched), "extra files:", len(extra_files))


if __name__ == "__main__":
    main()
