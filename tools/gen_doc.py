"""Generate docs/ROSTER.md from tools/roster.py, abilities.py and buildings_data.py."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import abilities as AB          # noqa: E402
import buildings_data as BD     # noqa: E402
import roster as RO             # noqa: E402

ROOT = os.path.dirname(HERE)
os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)

lines = ["# Broken Arrow Units - Roster (auto-generated)", "",
         "Total: %d units (US %d / RU %d)" % (
             len(RO.UNITS), sum(u["faction"] == RO.USA for u in RO.UNITS),
             sum(u["faction"] == RO.RU for u in RO.UNITS)), ""]
for fac in (RO.USA, RO.RU):
    lines += ["## %s faction" % fac, "",
              "| Unit | Role | Tier | Tech | CS | RC | Rng | Bomb | AA | Moves | Cost | Maint | Res |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for u in RO.UNITS:
        if u["faction"] != fac:
            continue
        lines.append("| %s | %s | %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            u["name"], u["role"], u["tier"], u["tech"].replace("TECH_", ""), u.get("cs", "-"),
            u.get("rc") or "-", u.get("range") or "-", u.get("bombard") or "-",
            u.get("aa") or "-", u.get("moves", "-"), u["cost"], u["maint"], u["res"].title()))
    lines.append("")
lines += ["## Abilities", "", "| Ability | Name | Effect |", "|---|---|---|"]
for a in AB.ABILITIES:
    lines.append("| %s | %s | %s |" % (a["id"], a["name"], a["desc"]))
lines += ["", "## Buildings", "", "| Building | District | Tech | Needs | Cost | Maint | GP/turn |",
          "|---|---|---|---|---|---|---|"]
for b in BD.BUILDINGS:
    gp = ", ".join("%s +%d" % (k.replace("GREAT_PERSON_CLASS_", "").title(), v) for k, v in b["gp"].items())
    lines.append("| %s | %s | %s | %s | %d | %d | %s |" % (
        b["name"], b["district"].replace("DISTRICT_", "").title(), b["tech"].replace("TECH_", ""),
        (b["prereq"] or "-").replace("BUILDING_", ""), b["cost"], b["maint"], gp))

with open(os.path.join(ROOT, "docs", "ROSTER.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("ROSTER.md written:", len(lines), "lines")
