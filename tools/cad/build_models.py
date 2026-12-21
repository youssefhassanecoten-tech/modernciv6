"""Parametric low-poly concept models for modernCIV, built headless in FreeCAD.

Run:
  "C:\\Users\\yousef\\AppData\\Local\\Programs\\FreeCAD 1.1\\bin\\FreeCADCmd.exe" tools\\cad\\build_models.py

Outputs to build/cad/:
  himars.FCStd / himars.glb / himars.stl       M142 HIMARS-style launcher truck
  bunker.FCStd / bunker.glb / bunker.stl       Reinforced command bunker
  helipad.FCStd / helipad.glb / helipad.stl    Forward helipad with H marking

Units are metres; X = forward, Y = left, Z = up.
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


def add_box(doc, name, x0, x1, y0, y1, z0, z1):
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
    return obj


def add_cyl(doc, name, r, h, x, y, z, dx=0, dy=0, dz=1, r2=None):
    obj = doc.addObject("Part::Feature", name)
    if r2 is None:
        obj.Shape = Part.makeCylinder(r, h, V(x, y, z), V(dx, dy, dz))
    else:
        obj.Shape = Part.makeCone(r, r2, h, V(x, y, z), V(dx, dy, dz))
    return obj


def add_prism_xz(doc, name, pts_xz, y0, y1):
    """Extrude a closed polygon given in XZ plane along Y (for wedge/angled shapes)."""
    pts = [V(x, y0, z) for x, z in pts_xz]
    pts.append(pts[0])
    wire = Part.makePolygon(pts)
    face = Part.Face(wire)
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = face.extrude(V(0, y1 - y0, 0))
    return obj


def add_prism_xy(doc, name, pts_xy, z0, z1):
    pts = [V(x, y, z0) for x, y in pts_xy]
    pts.append(pts[0])
    wire = Part.makePolygon(pts)
    face = Part.Face(wire)
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = face.extrude(V(0, 0, z1 - z0))
    return obj


def add_box_rot(doc, name, sx, sy, sz, cx, cy, cz, axis, angle_deg):
    obj = doc.addObject("Part::Feature", name)
    shp = Part.makeBox(sx, sy, sz, V(-sx / 2.0, -sy / 2.0, -sz / 2.0))
    obj.Shape = shp
    obj.Placement = App.Placement(V(cx, cy, cz), App.Rotation(V(*axis), angle_deg))
    return obj


def add_cyl_rot(doc, name, r, h, cx, cy, cz, axis, angle_deg, r2=None):
    obj = doc.addObject("Part::Feature", name)
    if r2 is None:
        shp = Part.makeCylinder(r, h, V(0, 0, -h / 2.0), V(0, 0, 1))
    else:
        shp = Part.makeCone(r, r2, h, V(0, 0, -h / 2.0), V(0, 0, 1))
    obj.Shape = shp
    obj.Placement = App.Placement(V(cx, cy, cz), App.Rotation(V(*axis), angle_deg))
    return obj


def finish(doc, fname):
    doc.recompute()
    objs = [o for o in doc.Objects if hasattr(o, "Shape")]
    glb = os.path.join(OUT, fname + ".glb")
    stl = os.path.join(OUT, fname + ".stl")
    Import.export(objs, glb)
    Mesh.export(objs, stl)
    fc = os.path.join(OUT, fname + ".FCStd")
    doc.saveAs(fc)
    bb = None
    tris = 0
    for o in objs:
        b = o.Shape.BoundBox
        if bb is None:
            bb = App.BoundBox(b)
        else:
            bb.add(b)
        tris += len(o.Shape.tessellate(0.25)[1])
    print("BUILT %s: objects=%d bbox=%.2fx%.2fx%.2f m tris~%d glb=%d stl=%d"
          % (fname, len(objs), bb.XLength, bb.YLength, bb.ZLength, tris,
             os.path.getsize(glb), os.path.getsize(stl)))


# =========================================================================== HIMARS
def build_himars():
    doc = App.newDocument("himars")
    # chassis frame + lower hull
    add_box(doc, "frame", -3.65, 3.75, -0.95, 0.95, 0.82, 1.18)
    add_box(doc, "hull_mid", -2.3, 1.9, -1.08, 1.08, 0.62, 0.92)
    # cab (rear crew cab + sloped windshield + hood)
    add_box(doc, "cab_rear", 2.05, 3.30, -1.14, 1.14, 1.18, 2.62)
    add_prism_xz(doc, "windshield", [(3.30, 1.18), (3.92, 1.18), (3.72, 2.12), (3.30, 2.62)], -1.12, 1.12)
    add_box(doc, "hood", 3.92, 4.62, -1.02, 1.02, 1.18, 2.02)
    add_box(doc, "bumper", 4.55, 4.86, -1.14, 1.14, 0.66, 1.06)
    add_box(doc, "grille_guard", 4.62, 4.74, -0.72, 0.72, 1.18, 1.78)
    # roof hatch, mirrors, exhaust stack
    add_box(doc, "roof_hatch", 2.20, 2.86, -0.46, 0.46, 2.62, 2.72)
    add_box(doc, "mirror_L", 3.42, 3.52, 1.14, 1.44, 1.95, 2.28)
    add_box(doc, "mirror_R", 3.42, 3.52, -1.44, -1.14, 1.95, 2.28)
    add_cyl(doc, "exhaust", 0.075, 1.15, 2.02, 1.04, 1.18, 0, 0, 1)
    # wheels: front axle, mid axle, rear axle (dual-ish width via radius)
    for ax, x in (("front", 2.95), ("mid", -1.55), ("rear", -2.88)):
        for side, y0, y1 in (("L", 0.94, 1.30), ("R", -1.30, -0.94)):
            add_cyl(doc, "wheel_%s_%s" % (ax, side), 0.56, abs(y1 - y0), x, y0, 0.56, 0, (1 if y1 > y0 else -1), 0)
            hub_y = y1 if y1 > y0 else y0
            add_cyl(doc, "hub_%s_%s" % (ax, side), 0.22, 0.06, x, hub_y, 0.56, 0, (1 if y1 > y0 else -1), 0)
            add_cyl(doc, "axle_%s_%s" % (ax, side), 0.10, 0.95, x, y0 if y1 > y0 else y0 + 0.36, 0.56, 0, 1 if y1 > y0 else 1, 0)
    # side fuel tanks / toolboxes between axles
    add_box(doc, "tank_L", -0.95, 1.35, 1.06, 1.44, 0.48, 1.02)
    add_box(doc, "tank_R", -0.95, 1.35, -1.44, -1.06, 0.48, 1.02)
    add_box(doc, "step_L", 2.0, 3.3, 1.14, 1.30, 0.56, 0.74)
    add_box(doc, "step_R", 2.0, 3.3, -1.30, -1.14, 0.56, 0.74)
    # rear stabilizer jacks
    for side, y in (("L", 0.92), ("R", -0.92)):
        add_cyl(doc, "jack_%s" % side, 0.08, 0.72, -3.35, y, 0.06, 0, 0, 1)
        add_cyl(doc, "jackfoot_%s" % side, 0.28, 0.08, -3.35, y, 0.0, 0, 0, 1)
        add_box(doc, "jackarm_%s" % side, -3.62, -3.08, y - 0.09, y + 0.09, 0.72, 0.88)
    # launcher turntable + cradle
    add_cyl(doc, "turntable", 1.02, 0.16, -1.62, 0.0, 1.18, 0, 0, 1)
    add_cyl(doc, "turntable_ring", 0.86, 0.10, -1.62, 0.0, 1.34, 0, 0, 1)
    for side, y in (("L", 0.62), ("R", -0.62)):
        add_prism_xz(doc, "cradle_%s" % side,
                     [(-2.15, 1.42), (-1.12, 1.42), (-1.42, 2.12), (-1.86, 2.12)], y - 0.11, y + 0.11)
    # launcher pod: angled upward toward the rear, pivot near x=-1.62,z=2.1
    tilt = 32.0  # degrees, rear raised
    L, W, H = 3.25, 1.16, 1.12
    pcx, pcy, pcz = -2.10, 0.0, 2.42
    add_box_rot(doc, "pod_body", L, W, H, pcx, pcy, pcz, (0, 1, 0), -tilt)
    add_box_rot(doc, "pod_rail_top", L * 0.92, W * 0.72, 0.12, pcx, pcy, pcz + 0.62, (0, 1, 0), -tilt)
    # six rocket tube muzzles on the rear face of the pod (local -X end)
    ang = math.radians(tilt)
    axis = (math.cos(ang), 0.0, math.sin(ang))  # local +X rotated about Y by -tilt
    # rear face center = pod center - (L/2)*localX
    rx = pcx - math.cos(ang) * (L / 2.0)
    rz = pcz - math.sin(ang) * (L / 2.0)
    cols = [(-0.36, -0.26), (0.0, -0.26), (0.36, -0.26), (-0.36, 0.16), (0.0, 0.16), (0.36, 0.16)]
    for i, (dy, dz) in enumerate(cols):
        # offset in pod local Y and local Z (approx world Z since lateral only around Y)
        ox = rx - math.sin(ang) * dz * -1.0
        oz = rz + math.cos(ang) * dz
        add_cyl_rot(doc, "tube_%d" % i, 0.14, 0.30, ox, dy, oz, (0, 1, 0), -tilt, r2=0.115)
    # cab roof antenna
    add_cyl(doc, "antenna", 0.018, 1.25, 2.55, 0.86, 2.66, 0, 0, 1)
    finish(doc, "himars")


# =========================================================================== BUNKER
def build_bunker():
    doc = App.newDocument("bunker")
    # foundation slab and two-tier reinforced concrete mass
    add_box(doc, "foundation", -6.4, 6.4, -4.8, 4.8, 0.0, 0.45)
    add_box(doc, "lower_wall", -5.8, 5.8, -4.2, 4.2, 0.45, 2.35)
    add_box(doc, "upper_wall", -5.2, 5.2, -3.6, 3.6, 2.35, 4.15)
    # sloped armour front glacis
    add_prism_xz(doc, "glacis", [(5.2, 2.35), (6.6, 0.45), (6.6, 1.35), (5.2, 3.9)], -3.35, 3.35)
    # roof slab + overhang lip
    add_box(doc, "roof_slab", -5.65, 5.65, -4.05, 4.05, 4.15, 4.65)
    add_box(doc, "roof_cap", -4.4, 4.4, -2.9, 2.9, 4.65, 5.05)
    # firing embrasures cut into the front (build as protruding armored frames + dark recess boxes)
    # (FreeCAD cuts are expensive; frames around slots give the look)
    for i, yc in enumerate((-2.1, 0.0, 2.1)):
        add_box(doc, "slit_frame_%d" % i, 5.12, 5.34, yc - 0.95, yc + 0.95, 2.86, 3.42)
        add_box(doc, "slit_top_%d" % i, 5.24, 5.40, yc - 0.80, yc + 0.80, 3.0, 3.30)
    # side firing slits
    for side, y0, y1 in (("L", 4.12, 4.34), ("R", -4.34, -4.12)):
        for i, xc in enumerate((-2.2, 1.2)):
            add_box(doc, "side_slit_%d_%s" % (i, side), xc - 1.0, xc + 1.0, y0, y1, 2.9, 3.42)
    # buttresses on sides and rear
    for xs in (-5.0, -1.8, 1.4, 4.6):
        add_prism_xz(doc, "buttress_L_%d" % int(xs * 10), [(xs - 0.35, 2.35), (xs + 0.35, 2.35), (xs + 0.35, 0.45), (xs - 0.35, 0.45)], -4.12, -3.86)
        add_prism_xz(doc, "buttress_R_%d" % int(xs * 10), [(xs - 0.35, 2.35), (xs + 0.35, 2.35), (xs + 0.35, 0.45), (xs - 0.35, 0.45)], 3.86, 4.12)
    # rear entrance blast wall + door frame
    add_box(doc, "rear_porch", -6.9, -5.8, -1.6, 1.6, 0.45, 3.1)
    add_box(doc, "rear_door_recess", -5.86, -5.74, -0.62, 0.62, 0.45, 2.35)
    add_box(doc, "blast_door", -5.74, -5.60, -0.52, 0.52, 0.45, 2.20)
    # communications mast with radar/antenna + dish
    add_cyl(doc, "mast", 0.09, 3.6, -0.6, -2.2, 5.05, 0, 0, 1)
    add_box(doc, "mast_platform", -0.95, -0.25, -2.55, -1.85, 5.55, 5.72)
    add_cyl(doc, "radar_drum", 0.42, 0.18, 0.25, -2.2, 5.86, 1, 0, 0)
    add_box(doc, "antenna_bar", -1.5, -0.1, -2.26, -2.14, 6.15, 6.30)
    add_cyl(doc, "dish_post", 0.05, 0.95, -3.6, 2.0, 5.05, 0, 0, 1)
    add_cyl(doc, "dish", 0.62, 0.10, -3.6, 2.0, 6.02, 0, 0, 0.35, r2=0.22)
    # ventilation stacks + cable conduit
    for i, (x, y) in enumerate(((2.8, -2.2), (-3.0, -0.6), (3.4, 2.2))):
        add_cyl(doc, "vent_%d" % i, 0.18, 0.75, x, y, 4.65, 0, 0, 1)
        add_cyl(doc, "vent_cap_%d" % i, 0.28, 0.12, x, y, 5.38, 0, 0, 1)
    # sandbag-like blast berm blocks in front
    for i in range(5):
        add_box(doc, "berm_%d" % i, 7.1 + (i % 2) * 0.35, 8.2 + (i % 2) * 0.35, -3.2 + i * 1.45, -2.1 + i * 1.45, 0.0, 0.9)
    finish(doc, "bunker")


# =========================================================================== HELIPAD
def build_helipad():
    doc = App.newDocument("helipad")
    # square base pad with clipped corners (octagon)
    pts = [(-5.2, -3.6), (-3.6, -5.2), (3.6, -5.2), (5.2, -3.6), (5.2, 3.6), (3.6, 5.2), (-3.6, 5.2), (-5.2, 3.6)]
    add_prism_xy(doc, "pad", pts, 0.0, 0.32)
    add_prism_xy(doc, "pad_apron", [(-6.4, -4.8), (-4.8, -6.4), (4.8, -6.4), (6.4, -4.8), (6.4, 4.8), (4.8, 6.4), (-4.8, 6.4), (-6.4, 4.8)], 0.0, 0.16)
    # painted H as raised low relief bars
    add_box(doc, "h_left", -2.1, -1.35, -2.4, 2.4, 0.32, 0.38)
    add_box(doc, "h_right", 1.35, 2.1, -2.4, 2.4, 0.32, 0.38)
    add_box(doc, "h_cross", -1.35, 1.35, -0.45, 0.45, 0.32, 0.38)
    # perimeter light posts (8)
    for i, (x, y) in enumerate(((-4.6, -3.1), (4.6, -3.1), (-4.6, 3.1), (4.6, 3.1), (0, -4.9), (0, 4.9), (-5.9, 0), (5.9, 0))):
        add_cyl(doc, "post_%d" % i, 0.07, 0.75, x, y, 0.16, 0, 0, 1)
        add_cyl(doc, "lamp_%d" % i, 0.14, 0.16, x, y, 0.91, 0, 0, 1)
    # small control shelter + fuel tanks at one corner
    add_box(doc, "shelter", -7.8, -6.1, -2.2, 0.4, 0.16, 2.55)
    add_prism_xz(doc, "shelter_roof", [(-8.1, 2.55), (-5.8, 2.55), (-6.3, 3.15), (-7.6, 3.15)], -2.5, 0.7)
    add_box(doc, "shelter_window", -6.12, -6.04, -1.5, -0.3, 1.55, 2.05)
    add_cyl(doc, "fuel_tank_1", 0.58, 1.5, -7.0, 2.0, 0.73, 1, 0, 0)
    add_cyl(doc, "fuel_tank_2", 0.58, 1.5, -7.0, 3.4, 0.73, 1, 0, 0)
    add_cyl(doc, "windsock", 0.045, 2.8, 5.6, 4.0, 0.16, 0, 0, 1)
    add_prism_xz(doc, "windsock_flag", [(5.62, 2.6), (6.25, 2.45), (6.25, 2.2), (5.62, 2.35)], 3.98, 4.02)
    finish(doc, "helipad")


def main():
    build_himars()
    build_bunker()
    build_helipad()
    print("ALL CAD MODELS BUILT")


main()

