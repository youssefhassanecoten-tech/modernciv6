"""Fast overlay.zip builder.

Copies the original archive records verbatim (no recompression), drops two
unused localized (Chinese) Australia speech hot-fix files to make room, appends
the patched game files from build_overlay.py, and pads the archive with a
stored dummy entry so the final file size is byte-identical to the original
(required by the launcher's size check).
"""
import os
import struct
import sys
import time
import zipfile
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_overlay as B  # noqa: E402

OUT = os.path.join(B.ROOT, "build", "overlay_modified.zip")
TARGET = os.path.getsize(B.ORIG_OVERLAY)
PAD_NAME = b"_overlay_pad.bin"

# Localized (non-English) Australian speech hot-fix audio; not used in English.
DROP = [
    "DLC/Australia/Platforms/Android/Audio/Chinese(PRC)/317183218.wem",
    "DLC/Australia/Platforms/Android/Audio/Chinese(Taiwan)/531726352.wem",
]


def dos_datetime(ts=None):
    t = time.localtime(ts)
    dos_time = (t.tm_hour << 11) | (t.tm_min << 5) | (t.tm_sec // 2)
    dos_date = ((t.tm_year - 1980) << 9) | (t.tm_mon << 5) | t.tm_mday
    return dos_time, dos_date


def raw_deflate(data: bytes) -> bytes:
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    return c.compress(data) + c.flush()


def main() -> int:
    rows = B.load_mod_rows()
    payloads = {
        "sections": rows["sections"],
        "icons_units": rows["icons"]["units"],
        "icons_flags": rows["icons"]["flags"],
        "icons_portraits": rows["icons"]["portraits"],
        "names": rows["names"],
        "descs": rows["descs"],
    }
    groups = [
        (B.UNITS_FILES, B.patch_units, "sections"),
        (B.ICON_UNIT_FILES, B.patch_icons, "icons_units"),
        (B.ICON_FLAG_FILES, B.patch_icons, "icons_flags"),
        (B.ICON_PORTRAIT_FILES, B.patch_icons, "icons_portraits"),
        (B.TEXT_NAME_FILES, B.patch_text, "names"),
        (B.TEXT_DESC_FILES, B.patch_text, "descs"),
    ]
    with zipfile.ZipFile(B.MAIN_OBB) as mainzip:
        patched = {}
        for files, fn, kind in groups:
            for n in files:
                patched[n] = fn(mainzip.read(n), payloads[kind])

    with open(B.ORIG_OVERLAY, "rb") as f:
        orig = f.read()
    oz = zipfile.ZipFile(B.ORIG_OVERLAY)
    existing = set(oz.namelist())
    for n in patched:
        if n in existing:
            raise SystemExit("patched entry already exists in overlay: " + n)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    out = bytearray()
    central = []  # bytes for central directory

    def add_central(name: bytes, ver_made, ver_need, flags, method, mtime, mdate, crc, csize, usize, int_attr, ext_attr, offset):
        central.append(struct.pack(
            "<IHHHHHHIIIHHHHHII", 0x02014B50, ver_made, ver_need, flags, method, mtime, mdate,
            crc, csize, usize, len(name), 0, 0, 0, int_attr, ext_attr, offset) + name)

    dropped_bytes = 0
    for info in oz.infolist():
        if info.filename in DROP:
            dropped_bytes += info.compress_size + 30 + len(info.filename.encode("ascii")) + len(info.extra) + 46 + len(info.filename.encode("ascii")) + len(info.comment)
            continue
        off = info.header_offset
        (sig, ver_need, flags, method, mtime, mdate, crc, csize, usize, fnlen, extralen) = struct.unpack_from("<IHHHHHIIIHH", orig, off)
        assert sig == 0x04034B50, info.filename
        assert not (flags & 0x08), "data descriptor not expected: " + info.filename
        assert crc == info.CRC and csize == info.compress_size and usize == info.file_size, info.filename
        rec_len = 30 + fnlen + extralen + csize
        new_off = len(out)
        out += orig[off:off + rec_len]
        name_bytes = orig[off + 30:off + 30 + fnlen]
        add_central(name_bytes, 20, ver_need, flags, method, mtime, mdate, crc, csize, usize,
                    info.internal_attr, info.external_attr, new_off)

    mtime, mdate = dos_datetime()
    for name in sorted(patched):
        name_bytes = name.encode("ascii")
        raw = patched[name]
        comp = raw_deflate(raw)
        crc = zlib.crc32(raw) & 0xFFFFFFFF
        new_off = len(out)
        out += struct.pack("<IHHHHHIIIHH", 0x04034B50, 20, 0, 8, mtime, mdate, crc, len(comp), len(raw), len(name_bytes), 0)
        out += name_bytes + comp
        add_central(name_bytes, 20, 20, 0, 8, mtime, mdate, crc, len(comp), len(raw), 0, 0o644 << 16, new_off)

    # padding entry (stored), sized so the whole archive equals TARGET bytes
    pad_name = PAD_NAME
    L = len(pad_name)
    central_existing = sum(len(c) for c in central)
    overhead = (30 + L) + (46 + L) + 22  # local header+name, central header+name, EOCD
    pad_len = TARGET - len(out) - overhead - central_existing
    if pad_len < 0:
        raise SystemExit("overlay still too big by %d bytes; add another DROP entry" % (-pad_len))
    pad_off = len(out)
    pad_crc = zlib.crc32(b"\0" * pad_len) & 0xFFFFFFFF
    out += struct.pack("<IHHHHHIIIHH", 0x04034B50, 20, 0, 0, mtime, mdate, pad_crc, pad_len, pad_len, L, 0)
    out += pad_name + b"\0" * pad_len
    add_central(pad_name, 20, 20, 0, 0, mtime, mdate, pad_crc, pad_len, pad_len, 0, 0o644 << 16, pad_off)

    cd_offset = len(out)
    cd = b"".join(central)
    out += cd
    n_entries = len(central)
    out += struct.pack("<IHHHHIIH", 0x06054B50, 0, 0, n_entries, n_entries, len(cd), cd_offset, 0)

    with open(OUT, "wb") as f:
        f.write(out)

    print("dropped compressed bytes: %d (%d entries)" % (dropped_bytes, len(DROP)))
    print("padding entry: %d bytes" % pad_len)
    print("output size: %d  target: %d  match: %s" % (len(out), TARGET, len(out) == TARGET))
    with zipfile.ZipFile(OUT) as z:
        print("entries: %d  testzip: %s" % (len(z.namelist()), z.testzip()))
        b = z.read("Base/Assets/Gameplay/Data/Units.xml")
        print("Units.xml has T-72B3:", b"UNIT_BA_T72B3" in b, " has Armata:", b"UNIT_BA_T14_ARMATA" in b)
    return 0 if len(out) == TARGET else 1


if __name__ == "__main__":
    sys.exit(main())
