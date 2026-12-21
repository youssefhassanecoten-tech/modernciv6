"""Generate custom modernCIV building icons (Broken Arrow style white glyphs)
and pack them into DDS atlases: ICON_ATLAS_BA_BUILDINGS, grid 8 x 4 (32 slots).

Outputs (build/icons/):
  BA_Buildings{128,80,50,38,32,22}.dds
  building_atlas_map.json
  BA_Buildings_preview.png  (preview sheet)
"""
import json
import math
import os
import sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_icons import encode_dxt1, encode_dxt5  # noqa: E402
import buildings_data as BD  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "build", "icons")
COLS, ROWS = 8, 4
SIZES = [(128, "DXT5"), (80, "DXT5"), (50, "DXT1"), (38, "DXT1"), (32, "DXT1"), (22, "DXT1")]
W = (255, 255, 255, 255)
T = (255, 255, 255, 0)


def new_cell():
    im = Image.new("RGBA", (256, 256), T)
    return im, ImageDraw.Draw(im)


def thick_line(d, a, b, width):
    d.line([a, b], fill=W, width=width)
    r = width // 2
    for p in (a, b):
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=W)


def gear(d, cx, cy, ro, ri, teeth=8, hole=None):
    d.ellipse([cx - ro, cy - ro, cx + ro, cy + ro], fill=W)
    d.ellipse([cx - ri, cy - ri, cx + ri, cy + ri], fill=T)
    tw = max(8, int(ro * 0.32))
    for i in range(teeth):
        a = 2 * math.pi * i / teeth
        x, y = cx + math.cos(a) * (ro - 2), cy + math.sin(a) * (ro - 2)
        r2 = ro + ro * 0.22
        x1, y1 = cx + math.cos(a) * r2, cy + math.sin(a) * r2
        thick_line(d, (int(x), int(y)), (int(x1), int(y1)), tw)
    if hole:
        d.ellipse([cx - hole, cy - hole, cx + hole, cy + hole], fill=T)


def plane(d, cx, cy, s=1.0, flip=False):
    # simple top-down jet pointing right
    f = -1 if flip else 1
    pts = [(60, 0), (10, -10), (-12, -10), (-18, -42), (-34, -42), (-28, -8), (-56, -6), (-66, -22),
           (-78, -22), (-72, -2), (-84, 0), (-72, 2), (-78, 22), (-66, 22), (-56, 6), (-28, 8),
           (-34, 42), (-18, 42), (-12, 10), (10, 10)]
    pts = [(cx + f * x * s, cy + y * s) for x, y in pts]
    d.polygon(pts, fill=W)


def heli(d, cx, cy, s=1.0):
    d.ellipse([cx - 34 * s, cy - 22 * s, cx + 34 * s, cy + 24 * s], fill=W)          # cabin
    d.polygon([(cx + 24 * s, cy - 6 * s), (cx + 86 * s, cy - 12 * s), (cx + 86 * s, cy + 2 * s), (cx + 24 * s, cy + 14 * s)], fill=W)
    thick_line(d, (cx + 82 * s, cy - 20 * s), (cx + 86 * s, cy + 14 * s), max(4, int(6 * s)))
    thick_line(d, (cx - 90 * s, cy - 34 * s), (cx + 90 * s, cy - 34 * s), max(5, int(7 * s)))  # rotor
    thick_line(d, (cx, cy - 34 * s), (cx, cy - 20 * s), max(5, int(7 * s)))
    thick_line(d, (cx - 26 * s, cy + 24 * s), (cx - 26 * s, cy + 46 * s), max(4, int(6 * s)))  # skids
    thick_line(d, (cx + 22 * s, cy + 24 * s), (cx + 22 * s, cy + 46 * s), max(4, int(6 * s)))
    thick_line(d, (cx - 38 * s, cy + 46 * s), (cx + 36 * s, cy + 46 * s), max(4, int(6 * s)))


def tank(d, cx, cy, s=1.0):
    # hull
    d.rounded_rectangle([cx - 92 * s, cy - 2 * s, cx + 88 * s, cy + 38 * s], radius=int(12 * s), fill=W)
    # tracks with cutouts
    d.rounded_rectangle([cx - 98 * s, cy + 16 * s, cx + 96 * s, cy + 48 * s], radius=int(14 * s), fill=W)
    for i in range(5):
        wx = cx - 70 * s + i * 36 * s
        d.ellipse([wx - 9 * s, cy + 23 * s, wx + 9 * s, cy + 41 * s], fill=T)
    # turret + barrel
    d.rounded_rectangle([cx - 42 * s, cy - 28 * s, cx + 30 * s, cy + 6 * s], radius=int(12 * s), fill=W)
    thick_line(d, (cx + 24 * s, cy - 12 * s), (cx + 122 * s, cy - 12 * s), max(6, int(10 * s)))
    thick_line(d, (cx - 22 * s, cy - 28 * s), (cx - 22 * s, cy - 46 * s), max(4, int(6 * s)))


def factory(d, x, y, w, h, saw=True):
    # saw-tooth roof + body
    roof_h = h * 0.42
    if saw:
        n = 3
        seg = w / n
        pts = [(x, y + h), (x, y + roof_h)]
        for i in range(n):
            pts += [(x + i * seg, y + roof_h), (x + (i + 1) * seg, y + roof_h * 0.15)]
        pts += [(x + w, y + roof_h), (x + w, y + h)]
        d.polygon(pts, fill=W)
    else:
        d.rectangle([x, y + roof_h, x + w, y + h], fill=W)
    # chimney
    d.rectangle([x + w * 0.72, y, x + w * 0.82, y + roof_h + 4], fill=W)


# ------------------------------------------------------------------ 19 icons
def i_helipad():
    im, d = new_cell()
    d.ellipse([18, 18, 238, 238], outline=W, width=20)
    thick_line(d, (92, 74), (92, 182), 26)
    thick_line(d, (164, 74), (164, 182), 26)
    thick_line(d, (92, 128), (164, 128), 24)
    return im


def i_helifactory():
    im, d = new_cell()
    d.rectangle([26, 132, 230, 232], fill=W)
    d.pieslice([26, 44, 230, 220], 180, 360, fill=W)
    d.rectangle([94, 160, 162, 232], fill=T)
    heli(d, 128, 138, 0.62)
    d.rectangle([26, 224, 230, 236], fill=W)
    return im


def i_adv_aircraft_factory():
    im, d = new_cell()
    factory(d, 22, 118, 212, 118, saw=True)
    plane(d, 128, 62, 0.72)
    d.rectangle([44, 180, 84, 216], fill=T)
    d.rectangle([110, 180, 150, 216], fill=T)
    return im


def i_adv_runway():
    im, d = new_cell()
    # perspective runway
    d.polygon([(78, 48), (178, 48), (238, 236), (18, 236)], fill=W)
    # center dashes (transparent)
    for i, (y0, y1, wd) in enumerate([(70, 92, 12), (112, 142, 16), (166, 206, 22), (224, 236, 26)]):
        cx = 128
        half = wd * (0.5 + (y0 - 48) / 188.0 * 0.6)
        d.rectangle([cx - half, y0, cx + half, y1], fill=T)
    # side lines
    thick_line(d, (86, 58), (38, 224), 7)
    thick_line(d, (170, 58), (218, 224), 7)
    return im


def i_drone_control():
    im, d = new_cell()
    cx, cy = 118, 132
    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        x, y = cx + dx * 66, cy + dy * 66
        thick_line(d, (cx + dx * 16, cy + dy * 16), (x, y), 14)
        d.ellipse([x - 34, y - 34, x + 34, y + 34], outline=W, width=14)
    d.rounded_rectangle([cx - 30, cy - 24, cx + 30, cy + 24], radius=12, fill=W)
    # signal arcs top right
    for r in (36, 60, 84):
        d.arc([196 - r, 58 - r, 196 + r, 58 + r], 280, 70, fill=W, width=11)
    d.ellipse([184, 46, 208, 70], fill=W)
    return im


def i_tank_factory():
    im, d = new_cell()
    factory(d, 16, 34, 224, 70, saw=True)
    tank(d, 128, 164, 0.95)
    return im


def i_jtf_barracks():
    im, d = new_cell()
    # building with roof and star
    d.polygon([(128, 54), (232, 124), (24, 124)], fill=W)
    d.rectangle([40, 124, 216, 228], fill=W)
    d.rectangle([60, 150, 92, 228], fill=T)
    d.rectangle([112, 150, 144, 228], fill=T)
    d.rectangle([164, 150, 196, 228], fill=T)
    thick_line(d, (128, 20), (128, 66), 8)
    d.polygon([(130, 24), (182, 36), (130, 50)], fill=W)
    # star cutout
    pts = []
    for i in range(10):
        r = 30 if i % 2 == 0 else 13
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((128 + math.cos(a) * r, 184 + math.sin(a) * r))
    d.polygon(pts, fill=T)
    return im


def i_defense_plant():
    im, d = new_cell()
    factory(d, 18, 70, 220, 160, saw=True)
    # shield
    d.polygon([(128, 58), (206, 82), (196, 164), (128, 216), (60, 164), (50, 82)], fill=T)
    d.polygon([(128, 58), (206, 82), (196, 164), (128, 216), (60, 164), (50, 82)], outline=W, width=14)
    thick_line(d, (128, 88), (128, 182), 16)
    thick_line(d, (88, 118), (168, 118), 22)
    return im


def i_munitions_complex():
    im, d = new_cell()
    # factory backdrop strip
    d.rectangle([28, 188, 228, 232], fill=W)
    for bx in (62, 128, 194):
        # shell: body + ogive
        d.rounded_rectangle([bx - 24, 110, bx + 24, 190], radius=8, fill=W)
        d.pieslice([bx - 24, 56, bx + 24, 142], 180, 360, fill=W)
        d.rectangle([bx - 26, 178, bx + 26, 196], fill=W)
        d.rectangle([bx - 14, 88, bx + 14, 102], fill=T)
    return im


def i_arms_consortium():
    im, d = new_cell()
    gear(d, 96, 150, 78, 44, teeth=10, hole=20)
    # diagonal missile
    thick_line(d, (122, 122), (224, 34), 26)
    d.polygon([(212, 20), (240, 18), (230, 48)], fill=W)
    d.polygon([(112, 104), (130, 70), (152, 100)], fill=W)
    d.polygon([(142, 166), (176, 148), (160, 122)], fill=W)
    return im


def i_radar_school():
    im, d = new_cell()
    # radar dish
    d.pieslice([40, 36, 216, 212], 200, 340, fill=W)
    thick_line(d, (128, 124), (128, 206), 16)
    d.rectangle([72, 206, 184, 232], fill=W)
    thick_line(d, (128, 96), (176, 44), 10)
    d.ellipse([164, 32, 188, 56], fill=W)
    # waves
    for r in (36, 62, 88):
        d.arc([208 - r, 76 - r, 208 + r, 76 + r], 270, 360, fill=W, width=10)
    # book base cutout
    d.rectangle([88, 170, 104, 206], fill=T)
    d.rectangle([152, 170, 168, 206], fill=T)
    return im


def i_robotics_center():
    im, d = new_cell()
    d.rounded_rectangle([58, 74, 198, 186], radius=34, fill=W)
    d.rectangle([36, 112, 62, 146], fill=W)
    d.rectangle([194, 112, 220, 146], fill=W)
    d.ellipse([90, 106, 122, 138], fill=T)
    d.ellipse([134, 106, 166, 138], fill=T)
    d.rectangle([100, 152, 156, 166], fill=T)
    thick_line(d, (128, 74), (128, 38), 12)
    d.ellipse([114, 20, 142, 48], fill=W)
    # body/shoulders
    d.rounded_rectangle([84, 196, 172, 236], radius=14, fill=W)
    gear(d, 204, 214, 34, 18, teeth=8, hole=8)
    return im


def i_trade_hub():
    im, d = new_cell()
    # crate
    d.rounded_rectangle([72, 92, 184, 204], radius=10, fill=W)
    d.rectangle([72, 132, 184, 148], fill=T)
    d.rectangle([116, 92, 140, 204], fill=T)
    # circular arrows
    d.arc([28, 36, 228, 236], 200, 330, fill=W, width=16)
    d.arc([28, 36, 228, 236], 20, 150, fill=W, width=16)
    d.polygon([(206, 54), (236, 78), (198, 92)], fill=W)
    d.polygon([(50, 218), (20, 194), (58, 180)], fill=W)
    return im


def i_financial_center():
    im, d = new_cell()
    # pediment + columns + base
    d.polygon([(128, 26), (236, 92), (20, 92)], fill=W)
    d.rectangle([34, 92, 222, 108], fill=W)
    for bx in (52, 96, 140, 184):
        d.rectangle([bx, 108, bx + 22, 198], fill=W)
    d.rectangle([26, 198, 230, 226], fill=W)
    # coin
    d.ellipse([148, 126, 224, 202], fill=T)
    d.ellipse([154, 132, 218, 196], fill=W)
    d.rectangle([180, 144, 192, 184], fill=T)
    return im


def i_economic_hub():
    im, d = new_cell()
    d.ellipse([26, 44, 202, 220], outline=W, width=16)
    d.ellipse([78, 44, 150, 220], outline=W, width=12)
    thick_line(d, (26, 132), (202, 132), 14)
    thick_line(d, (44, 86), (186, 86), 12)
    thick_line(d, (44, 178), (186, 178), 12)
    # arrow up right
    thick_line(d, (150, 182), (228, 82), 20)
    d.polygon([(206, 40), (244, 38), (232, 76)], fill=W)
    return im


def i_civil_defense_hq():
    im, d = new_cell()
    # shield outline
    d.polygon([(128, 22), (224, 56), (212, 156), (128, 234), (44, 156), (32, 56)], fill=W)
    d.polygon([(128, 46), (202, 72), (192, 148), (128, 206), (64, 148), (54, 72)], fill=T)
    # building + siren star inside
    d.rectangle([84, 132, 172, 188], fill=W)
    d.polygon([(128, 86), (176, 132), (80, 132)], fill=W)
    d.ellipse([116, 62, 140, 86], fill=W)
    return im


def i_bunker_network():
    im, d = new_cell()
    # dome bunker
    d.pieslice([22, 74, 234, 286], 180, 360, fill=W)
    d.rectangle([22, 182, 234, 236], fill=W)
    # firing slit
    d.rounded_rectangle([88, 144, 168, 168], radius=8, fill=T)
    # door
    d.rounded_rectangle([112, 190, 144, 236], radius=8, fill=T)
    # shield/plus top
    d.ellipse([100, 16, 156, 72], fill=W)
    d.rectangle([120, 28, 136, 60], fill=T)
    d.rectangle([108, 36, 148, 52], fill=T)
    return im


def i_naval_base():
    im, d = new_cell()
    # anchor ring + shank + arms
    d.ellipse([104, 22, 152, 70], outline=W, width=14)
    thick_line(d, (128, 70), (128, 214), 18)
    thick_line(d, (84, 108), (172, 108), 16)
    d.arc([46, 120, 210, 238], 20, 160, fill=W, width=20)
    d.polygon([(40, 176), (80, 196), (44, 214)], fill=W)
    d.polygon([(216, 176), (176, 196), (212, 214)], fill=W)
    return im


def i_national_command():
    im, d = new_cell()
    # capitol dome + wings
    d.rectangle([28, 166, 228, 232], fill=W)
    d.pieslice([82, 84, 174, 176], 180, 360, fill=W)
    d.rectangle([82, 130, 174, 168], fill=W)
    d.rectangle([118, 34, 138, 102], fill=W)
    thick_line(d, (128, 34), (128, 16), 8)
    d.polygon([(130, 16), (178, 28), (130, 42)], fill=W)
    for bx in (44, 76, 164, 196):
        d.rectangle([bx, 166, bx + 18, 232], fill=T)
    d.rectangle([110, 198, 146, 232], fill=T)
    return im


ICONS = {
    "BUILDING_BA_HELIPAD": i_helipad,
    "BUILDING_BA_HELIFACTORY": i_helifactory,
    "BUILDING_BA_ADV_AIRCRAFT_FACTORY": i_adv_aircraft_factory,
    "BUILDING_BA_ADV_RUNWAY": i_adv_runway,
    "BUILDING_BA_DRONE_CONTROL": i_drone_control,
    "BUILDING_BA_TANK_FACTORY": i_tank_factory,
    "BUILDING_BA_JTF_BARRACKS": i_jtf_barracks,
    "BUILDING_BA_DEFENSE_PLANT": i_defense_plant,
    "BUILDING_BA_MUNITIONS_COMPLEX": i_munitions_complex,
    "BUILDING_BA_ARMS_CONSORTIUM": i_arms_consortium,
    "BUILDING_BA_RADAR_SCHOOL": i_radar_school,
    "BUILDING_BA_ROBOTICS_CENTER": i_robotics_center,
    "BUILDING_BA_TRADE_HUB": i_trade_hub,
    "BUILDING_BA_FINANCIAL_CENTER": i_financial_center,
    "BUILDING_BA_ECONOMIC_HUB": i_economic_hub,
    "BUILDING_BA_CIVIL_DEFENSE_HQ": i_civil_defense_hq,
    "BUILDING_BA_BUNKER_NETWORK": i_bunker_network,
    "BUILDING_BA_NAVAL_BASE": i_naval_base,
    "BUILDING_BA_NATIONAL_COMMAND": i_national_command,
}


def main():
    os.makedirs(OUT, exist_ok=True)
    idx_of = {}
    cells = {}
    for i, b in enumerate(BD.BUILDINGS):
        bid = b["id"]
        idx_of[bid] = i
        cells[bid] = ICONS[bid]()
    assert len(cells) <= COLS * ROWS
    prev = Image.new("RGBA", (COLS * 128, ROWS * 128), (30, 50, 80, 255))
    for bid, idx in idx_of.items():
        cell = cells[bid].resize((128, 128), Image.LANCZOS)
        prev.alpha_composite(cell, ((idx % COLS) * 128, (idx // COLS) * 128))
    prev.convert("RGB").save(os.path.join(OUT, "BA_Buildings_preview.png"))
    total = 0
    for size, fmt in SIZES:
        atlas = Image.new("RGBA", (COLS * size, ROWS * size), T)
        for bid, idx in idx_of.items():
            cell = cells[bid].resize((size, size), Image.LANCZOS)
            atlas.alpha_composite(cell, ((idx % COLS) * size, (idx // COLS) * size))
        data = encode_dxt5(atlas) if fmt == "DXT5" else encode_dxt1(atlas)
        p = os.path.join(OUT, "BA_Buildings%d.dds" % size)
        with open(p, "wb") as f:
            f.write(data)
        total += len(data)
        print("BA_Buildings%-3d %s  %dx%d  %d bytes" % (size, fmt, atlas.size[0], atlas.size[1], len(data)))
    json.dump({"columns": COLS, "rows": ROWS, "indices": idx_of, "sizes": [s for s, _ in SIZES]},
              open(os.path.join(OUT, "building_atlas_map.json"), "w", encoding="utf-8"), indent=1)
    print("TOTAL building DDS bytes:", total)


if __name__ == "__main__":
    main()
