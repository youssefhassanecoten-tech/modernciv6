"""Extra FreeCAD concept models (batch 2): MBT, IFV, attack helicopter, jet fighter.
Run with FreeCADCmd.exe tools\\cad\\build_models_extra.py
"""
import math
import os

import FreeCAD as App
import Part
import Import
import Mesh

ROOT = r"C:\Users\yousef\Game dev\civ6 x broken arrow"
OUT = os.path.join(ROOT, "build", "cad")
os.makedirs(OUT, exist_ok=True)


def V(x, y, z):
    return App.Vector(x, y, z)


def box(doc, name, x0, x1, y0, y1, z0, z1):
    o = doc.addObject("Part::Feature", name)
    o.Shape = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
    return o


def cyl(doc, name, r, h, x, y, z, dx=0, dy=0, dz=1, r2=None):
    o = doc.addObject("Part::Feature", name)
    if r2 is None:
        o.Shape = Part.makeCylinder(r, h, V(x, y, z), V(dx, dy, dz))
    else:
        o.Shape = Part.makeCone(r, r2, h, V(x, y, z), V(dx, dy, dz))
    return o


def prism_xz(doc, name, pts, y0, y1):
    w = Part.makePolygon([V(x, y0, z) for x, z in pts] + [V(pts[0][0], y0, pts[0][1])])
    o = doc.addObject("Part::Feature", name)
    o.Shape = Part.Face(w).extrude(V(0, y1 - y0, 0))
    return o


def prism_xy(doc, name, pts, z0, z1):
    w = Part.makePolygon([V(x, y, z0) for x, y in pts] + [V(pts[0][0], pts[0][1], z0)])
    o = doc.addObject("Part::Feature", name)
    o.Shape = Part.Face(w).extrude(V(0, 0, z1 - z0))
    return o


def box_rot(doc, name, sx, sy, sz, cx, cy, cz, axis, deg):
    o = doc.addObject("Part::Feature", name)
    o.Shape = Part.makeBox(sx, sy, sz, V(-sx / 2, -sy / 2, -sz / 2))
    o.Placement = App.Placement(V(cx, cy, cz), App.Rotation(V(*axis), deg))
    return o


def cyl_rot(doc, name, r, h, cx, cy, cz, axis, deg, r2=None):
    o = doc.addObject("Part::Feature", name)
    if r2 is None:
        o.Shape = Part.makeCylinder(r, h, V(0, 0, -h / 2), V(0, 0, 1))
    else:
        o.Shape = Part.makeCone(r, r2, h, V(0, 0, -h / 2), V(0, 0, 1))
    o.Placement = App.Placement(V(cx, cy, cz), App.Rotation(V(*axis), deg))
    return o


def finish(doc, fname):
    doc.recompute()
    objs = [o for o in doc.Objects if hasattr(o, "Shape")]
    glb = os.path.join(OUT, fname + ".glb")
    stl = os.path.join(OUT, fname + ".stl")
    Import.export(objs, glb)
    Mesh.export(objs, stl)
    doc.saveAs(os.path.join(OUT, fname + ".FCStd"))
    bb = None
    for o in objs:
        b = o.Shape.BoundBox
        bb = App.BoundBox(b) if bb is None else (bb.add(b) or bb)
    print("BUILT %s: objects=%d bbox=%.2fx%.2fx%.2f m stl=%d" % (fname, len(objs), bb.XLength, bb.YLength, bb.ZLength, os.path.getsize(stl)))


# =========================================================================== MBT
def build_mbt():
    doc = App.newDocument("mbt")
    # lower hull + sloped glacis + engine deck
    box(doc, "hull", -3.7, 3.0, -1.55, 1.55, 0.62, 1.45)
    prism_xz(doc, "glacis", [(3.0, 1.45), (4.05, 0.78), (4.05, 1.05), (3.0, 1.95)], -1.52, 1.52)
    box(doc, "engine_deck", -3.72, -2.15, -1.5, 1.5, 1.45, 1.63)
    for i in range(6):
        box(doc, "grille_%d" % i, -3.55 + i * 0.22, -3.43 + i * 0.22, -1.2, 1.2, 1.63, 1.68)
    box(doc, "driver_hatch", 2.45, 2.95, -0.35, 0.35, 1.95, 2.04)
    # tracks, road wheels, skirts
    for side, ys in (("L", 1.0), ("R", -1.0)):
        y0, y1 = (1.58, 2.08) if ys > 0 else (-2.08, -1.58)
        box(doc, "track_%s" % side, -3.95, 3.75, y0, y1, 0.0, 0.72)
        box(doc, "track_top_%s" % side, -3.75, 3.55, y0 + 0.06, y1 - 0.06, 0.72, 0.92)
        for i in range(6):
            wx = -3.1 + i * 1.18
            cyl(doc, "roadwheel_%s_%d" % (side, i), 0.36, 0.14, wx, (y1 if ys > 0 else y0 - 0.14), 0.42, 0, 1 if ys > 0 else 1, 0)
        for j, wx in enumerate((-3.7, 3.35)):
            cyl(doc, "sprocket_%s_%d" % (side, j), 0.5, 0.12, wx, (y1 + 0.02 if ys > 0 else y0 - 0.14), 0.68, 0, 1, 0)
        # side skirt armour plates
        box(doc, "skirt_%s" % side, -3.4, 2.8, (2.08 if ys > 0 else -2.16), (2.16 if ys > 0 else -2.08), 0.48, 1.32)
        for i in range(5):
            box(doc, "skirt_rib_%s_%d" % (side, i), -3.1 + i * 1.3, -2.85 + i * 1.3, (2.16 if ys > 0 else -2.22), (2.22 if ys > 0 else -2.16), 0.55, 1.25)
    # reactive armour blocks on glacis
    for iy in range(4):
        for ix in range(2):
            y = -1.2 + iy * 0.8
            box(doc, "era_glacis_%d_%d" % (ix, iy), 3.12 + ix * 0.46, 3.52 + ix * 0.46, y - 0.32, y + 0.32, 1.52 + ix * 0.2, 1.74 + ix * 0.2)
    # turret wedge
    prism_xz(doc, "turret_core", [(-1.85, 1.62), (0.15, 2.32), (-1.35, 2.42), (-2.05, 2.05)], -1.2, 1.2)
    prism_xz(doc, "turret_front", [(0.15, 2.32), (1.85, 1.88), (1.95, 2.08), (0.35, 2.48)], -0.95, 0.95)
    box(doc, "bustle", -2.65, -1.85, -1.05, 1.05, 1.7, 2.18)
    cyl(doc, "turret_ring", 1.18, 0.18, -0.35, 0.0, 1.45, 0, 0, 1)
    # ERA bricks on turret cheeks
    for side, ys in (("L", 0.55), ("R", -0.55)):
        for i in range(3):
            for j in range(2):
                box_rot(doc, "era_turret_%s_%d_%d" % (side, i, j), 0.42, 0.38, 0.13,
                        0.55 + i * 0.42, ys + j * 0.44, 2.18 - i * 0.13, (0, 1, 0), 30)
    # main gun
    cyl(doc, "gun_barrel", 0.105, 5.1, 1.6, 0.0, 1.98, 1, 0, 0)
    cyl(doc, "bore_evacuator", 0.17, 0.72, 3.1, 0.0, 1.98, 1, 0, 0)
    cyl(doc, "muzzle", 0.14, 0.32, 6.55, 0.0, 1.98, 1, 0, 0)
    cyl(doc, "mantlet", 0.34, 0.55, 1.6, 0.0, 1.98, 1, 0, 0)
    # commander cupola + MG, loader hatch, sight
    cyl(doc, "cupola", 0.36, 0.24, -0.25, 0.55, 2.36, 0, 0, 1)
    box(doc, "cupola_hatch", -0.5, 0.0, 0.3, 0.8, 2.6, 2.66)
    box(doc, "mg_mount", -0.35, -0.15, 0.45, 0.65, 2.66, 2.86)
    cyl(doc, "mg_barrel", 0.04, 1.25, -0.15, 0.55, 2.82, 1, 0, 0)
    cyl(doc, "loader_hatch", 0.28, 0.08, -0.2, -0.55, 2.4, 0, 0, 1)
    box(doc, "gunner_sight", 0.35, 0.75, 0.38, 0.64, 2.3, 2.5)
    # smoke launchers (3 each side)
    for side, ys in (("L", 1.27), ("R", -1.27)):
        for i in range(3):
            cyl_rot(doc, "smoke_%s_%d" % (side, i), 0.065, 0.34, -0.35 + i * 0.24, ys, 2.2, (0.0, 0.5, 0.86), 0)
    # antennas, tow hooks, rear plate detail
    cyl(doc, "antenna_1", 0.018, 1.35, -2.35, 0.9, 2.15, 0, 0, 1)
    cyl(doc, "antenna_2", 0.018, 1.1, -2.45, -0.85, 2.15, 0, 0, 1)
    box(doc, "rear_plate", -3.86, -3.72, -1.3, 1.3, 0.7, 1.4)
    finish(doc, "mbt")


# =========================================================================== IFV
def build_ifv():
    doc = App.newDocument("ifv")
    # hull
    box(doc, "hull", -2.95, 2.55, -1.3, 1.3, 0.55, 1.48)
    prism_xz(doc, "glacis", [(2.55, 1.48), (3.45, 0.74), (3.45, 1.02), (2.55, 1.78)], -1.28, 1.28)
    box(doc, "roof_plate", -2.1, 1.8, -1.05, 1.05, 1.48, 1.56)
    # tracks & wheels (5 road wheels)
    for side, ys in (("L", 1.0), ("R", -1.0)):
        y0, y1 = (1.34, 1.80) if ys > 0 else (-1.80, -1.34)
        box(doc, "track_%s" % side, -3.12, 3.22, y0, y1, 0.0, 0.62)
        box(doc, "track_top_%s" % side, -2.95, 3.0, y0 + 0.05, y1 - 0.05, 0.62, 0.8)
        for i in range(5):
            wx = -2.55 + i * 1.22
            cyl(doc, "roadwheel_%s_%d" % (side, i), 0.31, 0.12, wx, (y1 if ys > 0 else y0 - 0.12), 0.36, 0, 1, 0)
        for j, wx in enumerate((-2.95, 2.9)):
            cyl(doc, "sprocket_%s_%d" % (side, j), 0.42, 0.11, wx, (y1 + 0.01 if ys > 0 else y0 - 0.12), 0.58, 0, 1, 0)
    # side firing ports / vision blocks
    for side, ys in (("L", 1.32), ("R", -1.32)):
        box(doc, "side_armor_%s" % side, -2.4, 2.1, (ys if ys > 0 else ys - 0.06), (ys + 0.06 if ys > 0 else ys), 0.68, 1.22)
        for i in range(3):
            x = -1.7 + i * 1.45
            cyl(doc, "port_%s_%d" % (side, i), 0.1, 0.08, x, ys + (0.05 if ys > 0 else -0.05), 1.02, 0, 1 if ys > 0 else -1, 0)
    # rear ramp + roof hatches
    prism_xz(doc, "rear_ramp", [(-2.95, 1.45), (-3.3, 0.65), (-2.95, 0.55), (-2.75, 1.3)], -1.1, 1.1)
    box(doc, "hatch_1", -1.6, -0.9, -0.85, -0.15, 1.56, 1.66)
    box(doc, "hatch_2", -1.6, -0.9, 0.15, 0.85, 1.56, 1.66)
    box(doc, "driver_hatch", 1.55, 2.1, -0.35, 0.35, 1.6, 1.7)
    # turret
    box(doc, "turret_base", -0.25, 1.25, -0.6, 0.6, 1.56, 2.04)
    prism_xz(doc, "turret_front", [(1.25, 2.04), (1.75, 1.78), (1.75, 1.94), (1.25, 2.2)], -0.48, 0.48)
    box(doc, "turret_rear", -0.65, -0.25, -0.5, 0.5, 1.62, 1.98)
    # autocannon
    cyl(doc, "cannon", 0.06, 2.45, 1.7, 0.0, 1.92, 1, 0, 0)
    cyl(doc, "cannon_sleeve", 0.1, 0.9, 1.7, 0.0, 1.92, 1, 0, 0)
    cyl(doc, "muzzle_brake", 0.085, 0.24, 4.15, 0.0, 1.92, 1, 0, 0)
    # twin ATGM launcher on right side of turret
    box_rot(doc, "atgm_box", 0.78, 0.34, 0.34, 0.55, -0.83, 2.05, (0, 0, 1), 0)
    for iy in (-0.08, 0.08):
        cyl(doc, "atgm_tube_%d" % (0 if iy < 0 else 1), 0.075, 0.14, 0.95, -0.83, 2.05 + iy, 1, 0, 0)
    cyl(doc, "atgm_post", 0.05, 0.3, 0.45, -0.7, 1.85, 0, 0, 1)
    # optics, hatches, smoke
    box(doc, "sight", 0.35, 0.7, 0.18, 0.46, 2.04, 2.25)
    cyl(doc, "turret_hatch", 0.27, 0.08, 0.1, 0.0, 2.04, 0, 0, 1)
    for side, ys in (("L", 0.71), ("R", -0.71)):
        for i in range(2):
            cyl_rot(doc, "smoke_%s_%d" % (side, i), 0.06, 0.32, 0.75 + i * 0.2, ys, 1.98, (0.0, 0.4, 0.9), 0)
    # TOW reload boxes, antenna, tow cable
    box(doc, "tow_box_L", -0.4, 0.45, 0.66, 0.9, 1.66, 1.95)
    cyl(doc, "antenna", 0.016, 1.2, -0.5, 0.62, 1.98, 0, 0, 1)
    finish(doc, "ifv")


# =========================================================================== ATTACK HELICOPTER
def build_attack_heli():
    doc = App.newDocument("attack_heli")
    # fuselage (main pod + tapered nose + tail boom)
    cyl_rot(doc, "fuselage", 0.74, 2.5, 0.15, 0.0, 2.08, (0, 1, 0), 90)  # along X, x -1.1..1.4
    cyl_rot(doc, "nose", 0.74, 1.25, 1.82, 0.0, 2.0, (0, 1, 0), 90, r2=0.26)  # x 1.4..2.4 (approx)
    cyl_rot(doc, "tail_boom", 0.36, 3.0, -2.55, 0.0, 2.28, (0, 1, 0), 90, r2=0.16)  # x -3.9..-0.9
    # tandem cockpit canopy
    box(doc, "canopy_front", 1.35, 2.1, -0.38, 0.38, 2.35, 2.82)
    box_rot(doc, "canopy_glare", 0.8, 0.76, 0.08, 1.55, 0.0, 2.82, (0, 0, 1), 0)
    box(doc, "canopy_rear", 0.62, 1.36, -0.4, 0.4, 2.55, 3.0)
    # nose sensor + chin gun
    cyl_rot(doc, "sensor_ball", 0.27, 0.2, 2.28, 0.0, 1.8, (0, 0, 1), 0)
    box(doc, "gun_gimbal", 1.35, 1.75, -0.16, 0.16, 1.38, 1.62)
    cyl(doc, "chain_gun", 0.055, 1.45, 1.7, 0.0, 1.47, 1, 0, 0)
    cyl(doc, "gun_barrel_tip", 0.07, 0.22, 3.05, 0.0, 1.47, 1, 0, 0)
    # engine nacelles
    for side, ys in (("L", 0.6), ("R", -0.6)):
        cyl_rot(doc, "engine_%s" % side, 0.32, 1.45, -0.25, ys, 2.78, (0, 1, 0), 90)
        cyl_rot(doc, "exhaust_%s" % side, 0.24, 0.3, -1.12, ys, 2.78, (0, 1, 0), 90)
    # stub wings + pylons + weapons
    for side, ys in (("L", 1.0), ("R", -1.0)):
        y0, y1 = (0.62, 2.25) if ys > 0 else (-2.25, -0.62)
        box(doc, "stub_wing_%s" % side, -0.25, 0.65, y0, y1, 2.02, 2.16)
        for j, yc in enumerate((1.25, 1.9)):
            yy = yc if ys > 0 else -yc
            box(doc, "pylon_%s_%d" % (side, j), 0.02, 0.38, yy - 0.05, yy + 0.05, 1.78, 2.02)
            if j == 0:
                # rocket pod
                cyl_rot(doc, "rocket_pod_%s" % side, 0.19, 1.1, 0.65, yy, 1.68, (0, 1, 0), 90)
            else:
                # Hellfire rack
                box(doc, "hellfire_rack_%s" % side, -0.28, 0.28, yy - 0.12, yy + 0.12, 1.58, 1.82)
                for k in (-0.07, 0.07):
                    cyl_rot(doc, "hellfire_%s_%d" % (side, k > 0), 0.045, 0.55, 0.4, yy + k, 1.62, (0, 1, 0), 90)
    # rotor mast, hub and four blades
    cyl(doc, "mast", 0.13, 0.62, 0.1, 0.0, 3.1, 0, 0, 1)
    cyl(doc, "rotor_hub", 0.3, 0.16, 0.1, 0.0, 3.68, 0, 0, 1)
    for i, ang in enumerate((0, 90, 180, 270)):
        rad = math.radians(ang)
        L = 3.2
        cx = 0.1 + math.cos(rad) * L / 2
        cy = math.sin(rad) * L / 2
        box_rot(doc, "rotor_blade_%d" % i, L, 0.28, 0.045, cx, cy, 3.78, (0, 0, 1), ang)
    # tail fin + stabilizer + tail rotor
    prism_xz(doc, "tail_fin", [(-4.25, 2.3), (-3.6, 2.35), (-3.95, 3.65), (-4.35, 3.65)], -0.09, 0.09)
    box(doc, "stab_L", -4.0, -3.55, 0.08, 1.1, 2.3, 2.38)
    box(doc, "stab_R", -4.0, -3.55, -1.1, -0.08, 2.3, 2.38)
    cyl_rot(doc, "tail_rotor_hub", 0.14, 0.18, -4.02, 0.23, 3.08, (0, 1, 0), 0)
    for i, ang in enumerate((0, 90, 180, 270)):
        rad = math.radians(ang)
        L = 0.62
        box_rot(doc, "tail_blade_%d" % i, 0.07, 0.035, L, -4.02, 0.36, 3.08 + math.cos(rad) * L / 2, (0, 1, 0), ang)
    # landing gear
    for side, ys in (("L", 0.85), ("R", -0.85)):
        cyl(doc, "gear_strut_%s" % side, 0.055, 0.85, 0.55, ys * 0.82, 0.42, 0.25 * (1 if ys > 0 else -1), 0, 1)
        cyl_rot(doc, "main_wheel_%s" % side, 0.34, 0.2, 0.7, ys, 0.34, (0, 1, 0), 90)
    cyl(doc, "tail_strut", 0.045, 0.95, -3.75, 0.0, 0.95, 0, 0, 1)
    cyl_rot(doc, "tail_wheel", 0.22, 0.14, -3.75, 0.0, 0.22, (0, 1, 0), 90)
    # antenna + IR suppressor
    cyl(doc, "antenna", 0.014, 0.8, 0.5, 0.45, 2.82, 0, 0, 1)
    finish(doc, "attack_heli")


# =========================================================================== JET FIGHTER
def build_fighter():
    doc = App.newDocument("fighter")
    # fuselage centerline at z=1.65: nose cone, forward fuselage, mid body, engine nacelles
    cyl_rot(doc, "nose", 0.62, 2.4, 4.45, 0.0, 1.66, (0, 1, 0), 90, r2=0.07)  # x 3.25..5.65
    cyl_rot(doc, "forward_fuselage", 0.74, 2.3, 2.1, 0.0, 1.66, (0, 1, 0), 90, r2=0.62)
    box(doc, "mid_body", -1.9, 1.1, -0.92, 0.92, 1.02, 2.22)
    cyl_rot(doc, "spine", 0.45, 2.9, -0.4, 0.0, 2.22, (0, 1, 0), 90, r2=0.3)
    for side, ys in (("L", 0.42), ("R", -0.42)):
        cyl_rot(doc, "engine_%s" % side, 0.36, 1.7, -2.65, ys, 1.64, (0, 1, 0), 90, r2=0.33)
        cyl_rot(doc, "nozzle_%s" % side, 0.28, 0.35, -3.62, ys, 1.64, (0, 1, 0), 90)
    # canopy bubble
    box(doc, "canopy_base", 2.25, 3.55, -0.36, 0.36, 2.12, 2.34)
    cyl_rot(doc, "canopy", 0.36, 1.25, 2.9, 0.0, 2.28, (0, 1, 0), 90)
    # intakes
    for side, ys in (("L", 0.86), ("R", -0.86)):
        y0, y1 = (0.55, 1.15) if ys > 0 else (-1.15, -0.55)
        box(doc, "intake_%s" % side, 0.55, 1.65, y0, y1, 1.16, 1.9)
        prism_xz(doc, "intake_lip_%s" % side, [(1.65, 1.9), (1.92, 1.24), (1.65, 1.16)], y0, y1)
    # main wings (thin diamond-delta)
    wing = [(1.15, 0.9), (0.1, 3.35), (-1.15, 3.35), (-2.05, 0.95), (-1.9, 0.5), (0.9, 0.5)]
    prism_xy(doc, "wing_L", wing, 1.5, 1.64)
    prism_xy(doc, "wing_R", [(x, -y) for x, y in wing], 1.5, 1.64)
    # wing control surfaces (slightly darker raised strips)
    for side, ys in (("L", 1.0), ("R", -1.0)):
        box(doc, "flap_%s" % side, -1.6, -0.6, (2.8 if ys > 0 else -3.05), (3.05 if ys > 0 else -2.8), 1.555, 1.66)
    # canted twin tail fins + stabilators
    for side, ys in (("L", 0.95), ("R", -0.95)):
        box_rot(doc, "tail_fin_%s" % side, 1.5, 0.09, 1.35, -2.15, ys, 2.15, (1, 0, 0), (22 if ys > 0 else -22))
        prism_xy(doc, "stabilator_%s" % side, [(-2.0, ys * 0.65), (-3.05, ys * 1.75), (-3.45, ys * 1.75), (-3.05, ys * 0.55)], 1.46, 1.57)
    # weapon bay lines + nose sensors + pitot
    box(doc, "weapon_bay_1", -0.9, 0.3, -0.24, 0.24, 0.99, 1.03)
    box(doc, "weapon_bay_2", -0.9, 0.3, 0.34, 0.82, 0.99, 1.03)
    cyl(doc, "pitot", 0.025, 1.1, 5.65, 0.0, 1.66, 1, 0, 0)
    # landing gear
    cyl(doc, "nose_strut", 0.06, 0.85, 2.9, 0.0, 0.72, 0, 0, 1)
    cyl_rot(doc, "nose_wheel", 0.26, 0.16, 2.9, 0.0, 0.26, (0, 1, 0), 90)
    for side, ys in (("L", 1.0), ("R", -1.0)):
        cyl(doc, "main_strut_%s" % side, 0.06, 0.9, -0.45, ys * 0.75, 0.72, 0.2 * (1 if ys > 0 else -1), 0, 1)
        cyl_rot(doc, "main_wheel_%s" % side, 0.34, 0.2, -0.45, ys, 0.34, (0, 1, 0), 90)
    finish(doc, "fighter")


def main():
    build_mbt()
    build_ifv()
    build_attack_heli()
    build_fighter()
    print("ALL EXTRA CAD MODELS BUILT")


main()
