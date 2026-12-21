"""Local validation harness: rebuild the Civ VI gameplay SQLite database from the
reference XML data and our patched overlay files, reporting any SQL errors.

Usage: python tools/local_db.py [--verbose]
"""
import glob
import os
import sqlite3
import sys
import xml.etree.ElementTree as ET
import zipfile
import zlib

hash_used = {}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "reference", "civ6")
OVERLAY = os.path.join(ROOT, "build", "overlay_modified.zip")

DATA_FILES = []
DATA_FILES += sorted(glob.glob(os.path.join(REF, "main", "Base", "Assets", "Gameplay", "Data", "*.xml")))
for f in sorted(glob.glob(os.path.join(REF, "main", "DLC", "*", "Data", "*.xml"))):
    low = f.lower().replace("\\", "/")
    if "scenario" in low:
        continue
    DATA_FILES.append(f)
DATA_FILES += sorted(glob.glob(os.path.join(REF, "patch", "DLC", "Expansion2", "Data", "*.xml")))

SCHEMAS = [
    os.path.join(REF, "main", "Base", "Assets", "Gameplay", "Data", "Schema", "01_GameplaySchema.sql"),
    os.path.join(REF, "patch", "DLC", "Expansion1", "Data", "Expansion1_Schema.sql"),
    os.path.join(REF, "patch", "DLC", "Expansion2", "Data", "Expansion2_Schema.sql"),
]
# NOTE: Expansion1_Schema also exists inside Expansion2/Data?  use whichever exists
if not os.path.exists(SCHEMAS[1]):
    alt = os.path.join(REF, "patch", "DLC", "Expansion2", "Data", "Expansion1_Schema.sql")
    if os.path.exists(alt):
        SCHEMAS[1] = alt


def load_script(con, path):
    txt = open(path, encoding="utf-8", errors="ignore").read()
    # strip comments? sqlite executescript handles -- and /* */ comments fine
    try:
        con.executescript(txt)
    except sqlite3.Error as e:
        print("SCHEMA ERROR in", os.path.basename(path), ":", e)


def apply_xml(con, text, label, patched_paths, errors):
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        errors.append("%s: XML parse error: %s" % (label, e))
        return
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    for sec in root:
        tag = sec.tag
        if tag == "Update":
            # <Update><Where col=val .../><Set><Col>val</Col>...</Set></Update>
            stmt = getattr(sec, "_table", None)
            continue
        if tag not in tables:
            continue
        for row in sec:
            if row.tag == "Update":
                where = row.find("Where")
                st = row.find("Set")
                if where is None or st is None or tag not in tables:
                    continue
                conds = where.attrib
                def _val(v):
                    return 1 if v == "true" else (0 if v == "false" else v)
                sets = {c.tag: _val(c.text or "") for c in st}
                sql = 'UPDATE "%s" SET %s WHERE %s' % (tag, ",".join('"%s"=?' % c for c in sets), " AND ".join('"%s"=?' % c for c in conds))
                try:
                    con.execute(sql, list(sets.values()) + list(conds.values()))
                except sqlite3.Error as e:
                    errors.append("%s [INLINE UPDATE %s]: %s" % (label, tag, e))
                continue
            if row.tag != "Row":
                continue
            cols = list(row.attrib.keys())
            if not cols:
                continue
            vals = []
            for c in cols:
                v = row.attrib[c]
                if v == "true":
                    v = 1
                elif v == "false":
                    v = 0
                vals.append(v)
            # the engine fills Types.Hash / Kinds.Hash itself; emulate with a stable hash
            if tag in ("Types", "Kinds") and "Hash" not in cols:
                cols.append("Hash")
                v = zlib.crc32(str(vals[0]).encode("utf-8")) & 0x7FFFFFFF
                while ("Hash", v) in hash_used.get(tag, set()):
                    v = (v + 1) & 0x7FFFFFFF
                hash_used.setdefault(tag, set()).add(("Hash", v) if False else v)
                vals.append(v)
            sql = 'INSERT INTO "%s" (%s) VALUES (%s)' % (tag, ",".join('"%s"' % c for c in cols), ",".join("?" for _ in cols))
            try:
                con.execute(sql, vals)
            except sqlite3.Error as e:
                key = row.attrib.get(cols[0])
                errors.append("%s [%s %s=%s]: %s" % (label, tag, cols[0], key, e))
        # handle <Update> children that follow table rows inside the section? not typical


def apply_updates(con, root, label, errors):
    """Civ VI XML update blocks appear as top-level <Update> children of <GameInfo>.
    They apply to the table of the immediately preceding section logically, but in the
    files they follow sections; we infer the table from the WHERE columns."""
    for up in root.findall("Update"):
        where = up.find("Where")
        st = up.find("Set")
        if where is None or st is None:
            continue
        conds = where.attrib
        sets = {c.tag: (c.text or "") for c in st}
        # find candidate table: one that has all cond & set columns
        tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        target = None
        for t in tables:
            cols = {r[1] for r in con.execute('PRAGMA table_info("%s")' % t)}
            if set(conds) <= cols and set(sets) <= cols:
                target = t
                break
        if target is None:
            errors.append("%s: <Update> no matching table for WHERE %s" % (label, conds))
            continue
        sql = 'UPDATE "%s" SET %s WHERE %s' % (target, ",".join('"%s"=?' % c for c in sets), " AND ".join('"%s"=?' % c for c in conds))
        try:
            con.execute(sql, list(sets.values()) + list(conds.values()))
        except sqlite3.Error as e:
            errors.append("%s [UPDATE %s]: %s" % (label, target, e))


def main():
    con = sqlite3.connect(":memory:")
    con.execute("PRAGMA foreign_keys=OFF")
    for s in SCHEMAS:
        if os.path.exists(s):
            load_script(con, s)
        else:
            print("missing schema", s)
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    print("tables:", len(tables))

    overlay_patched = {}
    pc_mode = "--pc" in sys.argv
    if os.path.exists(OVERLAY) and not pc_mode:
        z = zipfile.ZipFile(OVERLAY)
        for n in z.namelist():
            if n.startswith("Base/Assets/Gameplay/Data/") and n.endswith(".xml"):
                overlay_patched[n] = z.read(n).decode("utf-8")

    errors = []
    nfiles = 0
    for f in DATA_FILES:
        rel = os.path.relpath(f, REF).replace("\\", "/")
        # build the game-relative path: reference/civ6/main/Base/... -> Base/...
        parts = rel.split("/")
        gamep = "/".join(parts[1:]) if parts[0] in ("main", "patch") else rel
        if gamep in overlay_patched:
            text = overlay_patched[gamep]
            label = "OVERLAY:" + gamep.split("/")[-1]
        else:
            text = open(f, encoding="utf-8", errors="ignore").read()
            label = gamep.split("/")[-1]
        nfiles += 1
        apply_xml(con, text, label, overlay_patched, errors)
        try:
            root = ET.fromstring(text)
            apply_updates(con, root, label, errors)
        except ET.ParseError:
            pass
    print("files loaded:", nfiles)
    if pc_mode:
        pc_errors_before = len(errors)
        for pc_name in ("Data/BA_Database.xml", "Data/BA_DLC_CivTraits.xml"):
            pc_file = os.path.join(ROOT, "build", "modernCIV", pc_name)
            apply_xml(con, open(pc_file, encoding="utf-8").read(), "PC_MOD:" + pc_name, overlay_patched, errors)
        pc_errs = errors[pc_errors_before:]
        print("PC MOD action applied: new SQL errors = %d" % len(pc_errs))
        for e in pc_errs[:25]:
            print("  PC-ERR", e)
        pc_bad = []
        for table, rowid, parent, fkid in con.execute("PRAGMA foreign_key_check"):
            try:
                vals = con.execute('SELECT * FROM "%s" WHERE rowid=?' % table, (rowid,)).fetchone()
                s = " ".join(str(v) for v in vals)
                if "BA_" in s or "FACTION" in s or "PROMOTION_BA_" in s or "PROMOTION_CLASS_BA_" in s:
                    pc_bad.append((table, s[:110], parent))
            except Exception:
                pass
        print("PC MOD FK violations on our rows:", len(pc_bad))
        for x in pc_bad[:15]:
            print("  PC-FK", x)
        # recompute summary says ours only; exit marker for automation
        print("PC MOD VALIDATION DONE")
    # foreign key check
    fk = list(con.execute("PRAGMA foreign_key_check"))
    # summarise
    from collections import Counter
    ours = [e for e in errors if ("BA_" in e or "FACTION" in e) and "Hash" not in e]
    print("row-level SQL errors total: %d, matching our new rows: %d" % (len(errors), len(ours)))
    for e in ours[:30]:
        print("  OUR-ERR", e)
    nonhash = [e for e in errors if "Hash" not in e and e not in ours]
    cnt = Counter(e.split(" [")[0] for e in nonhash)
    print("other (non-hash) errors by file:", cnt.most_common(10))
    for e in nonhash[:8]:
        print("  OTHER-ERR", e)
    print("FK violations:", len(fk))
    bad_tables = Counter(r[0] for r in fk)
    for t, c in bad_tables.most_common(15):
        print("  FK", t, c)
    # show our units present?
    try:
        n = con.execute("SELECT COUNT(*) FROM Units WHERE UnitType LIKE 'UNIT_BA_%'").fetchone()[0]
        print("BA units in DB:", n)
        n2 = con.execute("SELECT COUNT(*) FROM Units WHERE UnitType LIKE 'UNIT_BA_%' AND CanTrain=0").fetchone()[0]
        print("BA units with CanTrain=0:", n2)
        n3 = con.execute("SELECT COUNT(*) FROM Buildings WHERE BuildingType LIKE 'BUILDING_BA_%'").fetchone()[0]
        print("BA buildings in DB:", n3)
        n4 = con.execute("SELECT COUNT(*) FROM Traits WHERE TraitType LIKE 'TRAIT_FACTION_%'").fetchone()[0]
        print("faction traits in DB:", n4)
        n5 = con.execute("SELECT COUNT(*) FROM CivilizationTraits WHERE TraitType LIKE 'TRAIT_FACTION_%'").fetchone()[0]
        print("civ-trait links in DB:", n5)
        n6 = con.execute("SELECT COUNT(*) FROM UnitAbilities WHERE UnitAbilityType LIKE 'ABILITY_BA_%'").fetchone()[0]
        print("BA abilities in DB:", n6)
        n7 = con.execute("SELECT COUNT(*) FROM Tags WHERE Tag LIKE 'CLASS_BA_%' OR Tag LIKE 'CLASS_ABILITY_BA_%'").fetchone()[0]
        try:
            print("BA vocab/tags:", n7)
        except Exception:
            pass
        # FK violations referencing BA rows
        ba_fk = []
        for table, rowid, parent, fkid in fk:
            try:
                cols = [r[1] for r in con.execute('PRAGMA table_info("%s")' % table)]
                vals = con.execute('SELECT * FROM "%s" WHERE rowid=?' % table, (rowid,)).fetchone()
                s = " ".join(str(v) for v in vals)
                if "BA_" in s:
                    ba_fk.append((table, s[:120], parent))
            except Exception:
                pass
        print("FK violations on BA rows:", len(ba_fk))
        for x in ba_fk[:12]:
            print("  BA-FK", x)
    except sqlite3.Error as e:
        print("query err", e)


if __name__ == "__main__":
    main()
