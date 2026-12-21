"""Faction assignment: Broken Arrow factions (USA / RUSSIA) mapped onto the 42
Civilization VI civilizations in the Android build.

Curated by real-life modern alliances / alignments (NATO + US treaty partners and
Western-aligned nations -> USA; Russia, China, BRICS, CSTO and Russia-aligned
states -> RUSSIA).  Edit FACTION_MAP freely and re-run:  python tools/factions.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tools", "factions.json")

USA, RU = "USA", "RUSSIA"
FACTION_MAP = {
    # ------------------------------------------------ USA faction (NATO & partners)
    "AMERICA": USA, "ENGLAND": USA, "SCOTLAND": USA, "FRANCE": USA, "GERMANY": USA,
    "CANADA": USA, "CREE": USA, "AUSTRALIA": USA, "MAORI": USA, "NETHERLANDS": USA,
    "NORWAY": USA, "SWEDEN": USA, "POLAND": USA, "SPAIN": USA, "ROME": USA,
    "GREECE": USA, "MACEDON": USA, "HUNGARY": USA, "OTTOMAN": USA, "GEORGIA": USA,
    "JAPAN": USA, "KOREA": USA, "AZTEC": USA, "INCA": USA, "MAPUCHE": USA,
    "ARABIA": USA, "EGYPT": USA,
    # ------------------------------------------------ RUSSIA faction (BRICS / CSTO / aligned)
    "RUSSIA": RU, "CHINA": RU, "INDIA": RU, "BRAZIL": RU, "ZULU": RU,
    "PERSIA": RU, "MONGOLIA": RU, "SCYTHIA": RU, "KONGO": RU, "NUBIA": RU, "MALI": RU,
    "KHMER": RU, "PHOENICIA": RU, "SUMERIA": RU, "INDONESIA": RU,
}


def build():
    assert len(FACTION_MAP) == 42, len(FACTION_MAP)
    return {"seed": 0, "note": "curated by real-life alliances (see tools/factions.py)", "factions": {("CIVILIZATION_" + k): v for k, v in sorted(FACTION_MAP.items())}}


if __name__ == "__main__":
    data = build()
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    f = data["factions"]
    print("USA    (%d): %s" % (sum(v == "USA" for v in f.values()), ", ".join(k[13:].title() for k, v in f.items() if v == "USA")))
    print("RUSSIA (%d): %s" % (sum(v == "RUSSIA" for v in f.values()), ", ".join(k[13:].title() for k, v in f.items() if v == "RUSSIA")))
