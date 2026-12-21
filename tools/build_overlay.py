"""Build a modified copy of the game's overlay.zip that injects the Broken Arrow units.

Why: on the Netflix Android build the local `Mods` folder is not scanned, so the
units are injected directly into the base game data by overriding these files:

  Base/Assets/Gameplay/Data/Units.xml                          (new unit rows)
  Base/Assets/UI/Icons/Icons_Units.xml (+ Phone/Tablet copies) (unit icons)
  Base/Assets/UI/Icons/Icons_UnitFlags.xml (+ Phone/Tablet)    (flag symbols)
  Base/Assets/UI/Icons/Icons_UnitPortraits.xml (+ Phone/Tablet)(unit portraits)
  Base/Assets/Text/en_US/Types_Text.xml (+ Phone copy)         (unit names)
  Base/Assets/Text/en_US/Units_Text.xml (+ Phone copy)         (unit descriptions)

The overlay archive is rewritten with the exact same byte size as the original
(22,129,130 bytes) because the launcher validates the file size against
assets/dlc_config-1.lvl.  The padding is a harmless stored dummy entry.

Sources of truth:
  mod/BrokenArrowUnits/Data/BrokenArrowUnits_Units.xml
  mod/BrokenArrowUnits/Data/BrokenArrowUnits_Icons.xml
  mod/BrokenArrowUnits/Text/BrokenArrowUnits_Text.xml
"""
import os
import sys
import zipfile
import zlib
import xml.etree.ElementTree as ET

try:
    from zopfli import zlib as _zopfli_zlib
except Exception:  # pragma: no cover
    _zopfli_zlib = None


class _ZopfliDeflater:
    """Minimal zlib.compressobj look-alike backed by Zopfli raw deflate."""

    def __init__(self):
        self._buf = bytearray()

    def compress(self, data):
        self._buf.extend(data)
        return b""

    def flush(self, mode=zlib.Z_FINISH):
        if not self._buf:
            return b""
        stream = _zopfli_zlib.compress(bytes(self._buf))
        self._buf.clear()
        return stream[2:-4]  # strip 2-byte zlib header + 4-byte adler32


if _zopfli_zlib is not None and os.environ.get("BA_NO_ZOPFLI") != "1":
    _orig_get_compressor = zipfile._get_compressor

    def _get_compressor(compress_type, compresslevel=None):
        if compress_type == zipfile.ZIP_DEFLATED:
            return _ZopfliDeflater()
        return _orig_get_compressor(compress_type, compresslevel)

    zipfile._get_compressor = _get_compressor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(ROOT, "mod", "BrokenArrowUnits")
PHONE_DUMP = r"D:\civ6_phone\com.netflix.NGP.Civilization6"
MAIN_OBB = os.path.join(PHONE_DUMP, "main.com.netflix.NGP.Civilization6.obb")
ORIG_OVERLAY = os.path.join(PHONE_DUMP, "overlay.zip")
OUT_ZIP = os.path.join(ROOT, "build", "overlay_modified.zip")
PAD_NAME = "_overlay_pad.bin"

# load order of patches applied to the same file: base first, then platform copies
UNITS_FILES = ["Base/Assets/Gameplay/Data/Units.xml"]
ICON_UNIT_FILES = [
    "Base/Assets/UI/Icons/Icons_Units.xml",
    "Base/Platforms/Phone/Assets/UI/Icons/Icons_Units.xml",
    "Base/Platforms/Tablet/Assets/UI/Icons/Icons_Units.xml",
]
ICON_FLAG_FILES = [
    "Base/Assets/UI/Icons/Icons_UnitFlags.xml",
    "Base/Platforms/Phone/Assets/UI/Icons/Icons_UnitFlags.xml",
    "Base/Platforms/Tablet/Assets/UI/Icons/Icons_UnitFlags.xml",
]
ICON_PORTRAIT_FILES = [
    "Base/Assets/UI/Icons/Icons_UnitPortraits.xml",
    "Base/Platforms/Phone/Assets/UI/Icons/Icons_UnitPortraits.xml",
    "Base/Platforms/Tablet/Assets/UI/Icons/Icons_UnitPortraits.xml",
]
TEXT_NAME_FILES = [
    "Base/Assets/Text/en_US/Types_Text.xml",
    "Base/Platforms/Phone/Assets/Text/en_US/Types_Text.xml",
]
TEXT_DESC_FILES = [
    "Base/Assets/Text/en_US/Units_Text.xml",
    "Base/Platforms/Phone/Assets/Text/en_US/Units_Text.xml",
]


def xml_escape(v: str) -> str:
    return (v.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def load_mod_rows():
    """Return dict of rows to inject, parsed from the mod's own XML files."""
    units_root = ET.parse(os.path.join(MOD, "Data", "BrokenArrowUnits_Units.xml")).getroot()
    icons_root = ET.parse(os.path.join(MOD, "Data", "BrokenArrowUnits_Icons.xml")).getroot()
    text_root = ET.parse(os.path.join(MOD, "Text", "BrokenArrowUnits_Text.xml")).getroot()

    def rows(section):
        node = units_root.find(section)
        return [dict(r.attrib) for r in (node.findall("Row") if node is not None else [])]

    def fmt_rows(section):
        out = []
        for r in rows(section):
            attrs = " ".join('%s="%s"' % (k, xml_escape(v)) for k, v in r.items())
            out.append("\t\t<Row %s/>" % attrs)
        return "\n".join(out) + ("\n" if out else "")

    icons = {"units": [], "flags": [], "portraits": []}
    for r in icons_root.find("IconDefinitions").findall("Row"):
        atlas = r.get("Atlas", "")
        line = '\t\t<Row Name="%s" Atlas="%s" Index="%s"/>' % (r.get("Name"), atlas, r.get("Index"))
        if "FLAG" in atlas:
            icons["flags"].append(line)
        elif "PORTRAIT" in atlas:
            icons["portraits"].append(line)
        else:
            icons["units"].append(line)

    names, descs = [], []
    for r in text_root.find("BaseGameText").findall("Row"):
        tag = r.get("Tag", "")
        txt = (r.findtext("Text") or "")
        if tag.startswith("LOC_MOD_"):
            continue  # mod metadata, not used by the overlay injection
        line = '\t\t<Row Tag="%s">\n\t\t\t<Text>%s</Text>\n\t\t</Row>' % (tag, xml_escape(txt))
        (names if tag.endswith("_NAME") else descs).append(line)

    return {
        "Units": fmt_rows("Types") + "",  # placeholder; placed per section below
        "sections": {
            "Types": fmt_rows("Types"),
            "Units": fmt_rows("Units"),
            "UnitAiInfos": fmt_rows("UnitAiInfos"),
            "TypeTags": fmt_rows("TypeTags"),
        },
        "icons": {k: "\n".join(v) + "\n" for k, v in icons.items()},
        "names": "\n".join(names) + "\n",
        "descs": "\n".join(descs) + "\n",
    }


def insert_before_last(text: str, closing_tag: str, payload: str) -> str:
    idx = text.rfind(closing_tag)
    if idx < 0:
        raise ValueError("closing tag not found: " + closing_tag)
    return text[:idx] + payload + text[idx:]


def patch_units(orig: bytes, sections: dict) -> bytes:
    t = orig.decode("utf-8")
    for sec in ("Types", "Units", "UnitAiInfos", "TypeTags"):
        t = insert_before_last(t, "</%s>" % sec, sections[sec])
    return t.encode("utf-8")


def patch_icons(orig: bytes, payload: str) -> bytes:
    t = orig.decode("utf-8")
    t = insert_before_last(t, "</IconDefinitions>", payload)
    return t.encode("utf-8")


def patch_text(orig: bytes, payload: str) -> bytes:
    t = orig.decode("utf-8")
    t = insert_before_last(t, "</BaseGameText>", payload)
    return t.encode("utf-8")


def original_overlay_size() -> int:
    return os.path.getsize(ORIG_OVERLAY)


def main() -> int:
    rows = load_mod_rows()
    payloads = {
        "sections": rows["sections"],
        "icons_units": rows["icons"]["units"],
        "icons_flags": rows["icons"]["flags"],
        "icons_portraits": rows["icons"]["portraits"],
        "names": rows["names"],
        "descs": rows["descs"],
    }
    patched = {}
    with zipfile.ZipFile(MAIN_OBB) as z:
        for files, fn, kind in (
            (UNITS_FILES, patch_units, "sections"),
            (ICON_UNIT_FILES, patch_icons, "icons_units"),
            (ICON_FLAG_FILES, patch_icons, "icons_flags"),
            (ICON_PORTRAIT_FILES, patch_icons, "icons_portraits"),
            (TEXT_NAME_FILES, patch_text, "names"),
            (TEXT_DESC_FILES, patch_text, "descs"),
        ):
            for n in files:
                patched[n] = fn(z.read(n), payloads[kind])

    target = original_overlay_size()
    os.makedirs(os.path.dirname(OUT_ZIP), exist_ok=True)

    def write_zip(pad_bytes: int, path: str):
        with zipfile.ZipFile(ORIG_OVERLAY) as zin, zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zout:
            for info in zin.infolist():
                if info.filename == PAD_NAME:
                    continue
                data = patched.get(info.filename, None)
                if data is None:
                    data = zin.read(info.filename)
                zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
                zi.compress_type = zipfile.ZIP_STORED if info.compress_type == zipfile.ZIP_STORED else zipfile.ZIP_DEFLATED
                zi.external_attr = info.external_attr
                zout.writestr(zi, data, compress_type=zi.compress_type, compresslevel=9 if zi.compress_type == zipfile.ZIP_DEFLATED else None)
            for name in sorted(patched):
                if name not in zin.namelist():
                    zi = zipfile.ZipInfo(name, date_time=(2026, 12, 21, 0, 0, 0))
                    zi.compress_type = zipfile.ZIP_DEFLATED
                    zi.external_attr = 0o644 << 16
                    zout.writestr(zi, patched[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            if pad_bytes > 0:
                zi = zipfile.ZipInfo(PAD_NAME, date_time=(2026, 12, 21, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_STORED
                zi.external_attr = 0o644 << 16
                zout.writestr(zi, b"\0" * pad_bytes, compress_type=zipfile.ZIP_STORED)

    # first pass without padding to measure
    tmp = OUT_ZIP + ".tmp"
    write_zip(0, tmp)
    base_size = os.path.getsize(tmp)
    pad = target - base_size
    if pad <= 0:
        os.replace(tmp, OUT_ZIP)
        print("WARNING: archive is already %d bytes (%+d over target)" % (base_size, -pad))
    else:
        write_zip(pad, tmp)
        size = os.path.getsize(tmp)
        # stored entry adds exactly pad bytes to base_size
        if size != target:
            # adjust once if zipfile added anything unexpected
            pad2 = pad + (target - size)
            if pad2 > 0:
                write_zip(pad2, tmp)
                size = os.path.getsize(tmp)
        os.replace(tmp, OUT_ZIP)
        print("padded with %d bytes -> %d (target %d)" % (pad, size, target))

    # verify
    out_size = os.path.getsize(OUT_ZIP)
    with zipfile.ZipFile(OUT_ZIP) as z:
        bad = z.testzip()
        names = set(z.namelist())
        print("output:", OUT_ZIP)
        print("size: %d  target: %d  match: %s" % (out_size, target, out_size == target))
        print("entries: %d  testzip: %s" % (len(names), bad))
        for n in sorted(patched):
            print("  patched:", n, len(z.read(n)))
    return 0 if out_size == target and bad is None else 1


if __name__ == "__main__":
    sys.exit(main())
