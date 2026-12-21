"""Build Civ VI style icon atlases (DDS) from the extracted Broken Arrow silhouettes.

Atlas name: ICON_ATLAS_BA_UNITS   grid 12 x 6 (72 slots), index = roster order.

NOTE: dimensions must be multiples of 4 for DXT compression; 12 cols x 6 rows keeps
all icon sizes (80/50/38/32/22) block-aligned (8 x 9 broke 50/38/22 atlases).
Sizes: 80 px (BC3/DXT5, full alpha) and 50/38/32/22 px (BC1/DXT1, 1-bit alpha) to
stay inside the overlay.zip byte budget.
"""
import json
import os
import struct
import sys

from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import roster as RO  # noqa: E402

ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "reference", "broken_arrow", "icons")
OUT = os.path.join(ROOT, "build", "icons")
COLS, ROWS = 12, 6
SIZES = [(80, "DXT5"), (50, "DXT1"), (38, "DXT1"), (32, "DXT1"), (22, "DXT1")]


def load_icon(name, canvas=256):
    im = Image.open(os.path.join(SRC, name + ".png")).convert("RGBA")
    a = im.getchannel("A")
    bbox = a.getbbox()
    if bbox:
        im = im.crop(bbox)
    w, h = im.size
    pad = 0.06 * canvas
    scale = (canvas - 2 * pad) / max(w, h)
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    im = im.resize((nw, nh), Image.LANCZOS)
    alpha = im.getchannel("A")
    alpha = ImageOps.autocontrast(alpha, cutoff=0)
    cell = Image.new("RGBA", (canvas, canvas), (255, 255, 255, 0))
    white = Image.new("RGBA", (nw, nh), (255, 255, 255, 255))
    white.putalpha(alpha)
    cell.paste(white, ((canvas - nw) // 2, (canvas - nh) // 2), white)
    return cell


def build_atlas(cells, idx_of, size):
    atlas = Image.new("RGBA", (COLS * size, ROWS * size), (255, 255, 255, 0))
    for name, idx in idx_of.items():
        cell = cells[name].resize((size, size), Image.LANCZOS)
        atlas.paste(cell, ((idx % COLS) * size, (idx // COLS) * size), cell)
    return atlas


# ------------------------------------------------------------------ DDS encoders
def dds_header(width, height, fourcc, linear_size):
    flags = 0x1 | 0x2 | 0x4 | 0x1000 | 0x80000  # CAPS|HEIGHT|WIDTH|PIXELFORMAT|LINEARSIZE
    pf = struct.pack("<II4sIIIII", 32, 0x4, fourcc, 0, 0, 0, 0, 0)
    hdr = struct.pack("<IIIIIII", 124, flags, height, width, linear_size, 0, 1)
    hdr += b"\0" * 44
    hdr += pf
    hdr += struct.pack("<IIIII", 0x1000, 0, 0, 0, 0)
    return b"DDS " + hdr


def encode_dxt5(im):
    w, h = im.size
    px = im.load()
    out = bytearray()
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            alphas = [px[min(bx + x, w - 1), min(by + y, h - 1)][3] for y in range(4) for x in range(4)]
            # alpha block: 8-alpha interpolation with a0=255, a1=0
            a0, a1 = 255, 0
            pal = [255, 0] + [int(round(((7 - i) * 255 + i * 0) / 7.0)) for i in range(1, 7)]
            bits = 0
            for i, a in enumerate(alphas):
                best = min(range(8), key=lambda k: abs(pal[k] - a))
                bits |= best << (3 * i)
            out += struct.pack("<BB", a0, a1) + bits.to_bytes(6, "little")
            out += b"\xff\xff\xff\xff\x00\x00\x00\x00"  # constant white 4-color block
    return dds_header(w, h, b"DXT5", len(out)) + bytes(out)


def encode_dxt1(im):
    w, h = im.size
    px = im.load()
    out = bytearray()
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            bits = 0
            for y in range(4):
                for x in range(4):
                    a = px[min(bx + x, w - 1), min(by + y, h - 1)][3]
                    idx = 1 if a >= 128 else 3  # 3-color mode: idx1 = white, idx3 = transparent
                    bits |= idx << (2 * (y * 4 + x))
            out += struct.pack("<HHI", 0x0000, 0xFFFF, bits)
    return dds_header(w, h, b"DXT1", len(out)) + bytes(out)


def main():
    os.makedirs(OUT, exist_ok=True)
    names = []
    for u in RO.UNITS:
        if u["icon"] not in names:
            names.append(u["icon"])
    idx_of = {n: i for i, n in enumerate(names)}
    assert len(names) <= COLS * ROWS, len(names)
    cells = {n: load_icon(n) for n in names}
    total = 0
    for size, fmt in SIZES:
        atlas = build_atlas(cells, idx_of, size)
        data = encode_dxt5(atlas) if fmt == "DXT5" else encode_dxt1(atlas)
        p = os.path.join(OUT, "BA_Units%d.dds" % size)
        open(p, "wb").write(data)
        total += len(data)
        print("BA_Units%-3d %s  %dx%d  %d bytes" % (size, fmt, atlas.size[0], atlas.size[1], len(data)))
    print("TOTAL DDS bytes:", total)
    json.dump({"columns": COLS, "rows": ROWS, "indices": idx_of, "sizes": [s for s, _ in SIZES]},
              open(os.path.join(OUT, "atlas_map.json"), "w", encoding="utf-8"), indent=1)
    # preview of the 80px atlas for a quick visual check
    from PIL import Image as I
    for size, _ in SIZES[:1]:
        im = I.open(os.path.join(OUT, "BA_Units%d.dds" % size))
        im = im.convert("RGBA")
        bg = I.new("RGBA", im.size, (20, 30, 50, 255))
        bg.alpha_composite(im)
        bg.convert("RGB").save(os.path.join(OUT, "preview%d.png" % size))


if __name__ == "__main__":
    main()
