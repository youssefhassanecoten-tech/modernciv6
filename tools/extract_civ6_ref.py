"""Extract the text-only Civ VI reference data (rules, icons, English text, art defs)
from the Android OBB archives pulled from the phone.

Usage: python tools/extract_civ6_ref.py
"""
import csv
import os
import sys
import zipfile

PHONE_DUMP = r"D:\civ6_phone\com.netflix.NGP.Civilization6"
OUT_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reference", "civ6")

# Load order: later archives override earlier ones.
ARCHIVES = [
    ("main", "main.com.netflix.NGP.Civilization6.obb"),
    ("main_blp", "main.BLP.com.netflix.NGP.Civilization6.obb"),
    ("patch_blp", "patch.BLP.com.netflix.NGP.Civilization6.obb"),
    ("patch", "patch.com.netflix.NGP.Civilization6.obb"),
    ("overlay", "overlay.zip"),
]

INCLUDE_SUBSTRINGS = (
    "/Assets/Gameplay/Data/",
    "/Assets/Text/en_US/",
    "/Assets/UI/Icons/",
    "/ArtDefs/Units.artdef",
    "/ArtDefs/Unit_Bins.artdef",
    "/ArtDefs/UnitActivities.artdef",
    "/ArtDefs/UnitOperations.artdef",
    "/ArtDefs/FormationClasses.artdef",
)

INCLUDE_EXACT_SUFFIXES = (
    "/Assets/Text/Vanilla_en_US.xml",
)

# DLC and expansion content lives under DLC/<pack>/Data, DLC/<pack>/Text/en_US, ...
DLC_PACK_PREFIXES = ("DLC/Expansion1/", "DLC/Expansion2/")


def wanted(name: str) -> bool:
    if name.endswith("/"):
        return False
    if any(s in name for s in INCLUDE_SUBSTRINGS):
        return True
    if any(name.endswith(s) for s in INCLUDE_EXACT_SUFFIXES):
        return True
    if "/Platforms/" in name:
        # Phone/Tablet/Android copies duplicate the main data; skip.
        return False
    for pref in DLC_PACK_PREFIXES:
        if name.startswith(pref):
            rest = name[len(pref):]
            if rest.startswith(("Data/", "Text/")):
                return True
    if name.startswith("DLC/"):
        rest = name[4:]
        # DLC/<pack>/Data/... and DLC/<pack>/Text/en_US/...
        parts = rest.split("/")
        if len(parts) >= 3 and parts[1] == "Data":
            return True
        if len(parts) >= 4 and parts[1] == "Text" and parts[2] in ("en_US",):
            return True
    return False


def main() -> int:
    os.makedirs(OUT_ROOT, exist_ok=True)
    index_path = os.path.join(OUT_ROOT, "_file_index.csv")
    extracted = 0
    extracted_bytes = 0
    with open(index_path, "w", newline="", encoding="utf-8") as idx:
        w = csv.writer(idx)
        w.writerow(["archive", "load_order", "path", "size", "compressed"])
        for order, (tag, fn) in enumerate(ARCHIVES):
            p = os.path.join(PHONE_DUMP, fn)
            if not os.path.exists(p):
                print("MISSING archive:", p)
                continue
            z = zipfile.ZipFile(p)
            out_dir = os.path.join(OUT_ROOT, tag)
            n_ext = 0
            for info in z.infolist():
                name = info.filename.replace("\\", "/")
                w.writerow([tag, order, name, info.file_size, info.compress_size])
                if not wanted(name):
                    continue
                dest = os.path.join(out_dir, name)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with z.open(info) as src, open(dest, "wb") as dst:
                    dst.write(src.read())
                n_ext += 1
                extracted += 1
                extracted_bytes += info.file_size
            print("%-10s %6d entries, %5d extracted" % (tag, len(z.infolist()), n_ext))
    print("TOTAL extracted files: %d (%.1f MB)" % (extracted, extracted_bytes / 1e6))
    print("index:", index_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
