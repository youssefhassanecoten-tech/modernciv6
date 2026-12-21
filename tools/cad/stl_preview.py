"""Render an isometric preview PNG from a binary STL (plain Python + Pillow)."""
import math
import os
import struct
import sys
from PIL import Image, ImageDraw


def load_stl(path):
    with open(path, "rb") as f:
        data = f.read()
    n = struct.unpack_from("<I", data, 80)[0]
    tris = []
    off = 84
    for _ in range(n):
        vals = struct.unpack_from("<12fH", data, off)
        off += 50
        nx, ny, nz, ax, ay, az, bx, by, bz, cx, cy, cz = vals[:12]
        tris.append(((ax, ay, az), (bx, by, bz), (cx, cy, cz), (nx, ny, nz)))
    return tris


def preview(stl_path, png_path, size=900, yaw=-38.0, pitch=28.0):
    tris = load_stl(stl_path)
    ys = math.radians(yaw)
    ps = math.radians(pitch)
    cy, sy = math.cos(ys), math.sin(ys)
    cp, sp = math.cos(ps), math.sin(ps)

    def rot(p):
        x, y, z = p
        # rotate around Z (yaw)
        x1 = x * cy - y * sy
        y1 = x * sy + y * cy
        # camera pitched down: screen-up = y1*sin(p) + z*cos(p), depth = y1*cos(p) - z*sin(p)
        v = y1 * sp + z * cp
        d = y1 * cp - z * sp
        return x1, v, d

    allr = [rot(v) for t in tris for v in t[:3]]
    xs = [p[0] for p in allr]
    ys2 = [p[1] for p in allr]
    minx, maxx = min(xs), max(xs)
    miny, maxy = min(ys2), max(ys2)
    scale = (size - 80) / max(maxx - minx, maxy - miny)
    ox = (size - (maxx - minx) * scale) / 2.0
    oy = (size - (maxy - miny) * scale) / 2.0
    img = Image.new("RGB", (size, size), (24, 34, 48))
    dr = ImageDraw.Draw(img)
    # light vector in view space (view coords = rot(world point))
    lx, ly, lz = rot((-0.35, -0.55, 0.75))
    ll = math.sqrt(lx * lx + ly * ly + lz * lz) or 1
    lx, ly, lz = lx / ll, ly / ll, lz / ll

    # screen x = rotated x, screen y = -rotated y
    def proj2(p):
        x, y, z = p
        return (ox + (x - minx) * scale, oy + (maxy - y) * scale)

    items = []
    for a, b, c, n in tris:
        ra, rb, rc = rot(a), rot(b), rot(c)
        pa, pb, pc = proj2(ra), proj2(rb), proj2(rc)
        depth = (ra[2] + rb[2] + rc[2]) / 3.0
        # face normal in rotated space
        ux, uy, uz = rb[0] - ra[0], rb[1] - ra[1], rb[2] - ra[2]
        vx, vy, vz = rc[0] - ra[0], rc[1] - ra[1], rc[2] - ra[2]
        fx, fy, fz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        fl = math.sqrt(fx * fx + fy * fy + fz * fz) or 1
        fx, fy, fz = fx / fl, fy / fl, fz / fl
        if fz > 0:
            fx, fy, fz = -fx, -fy, -fz
        lit = max(0.0, fx * lx + fy * ly + fz * lz)
        shade = int(70 + 165 * lit)
        items.append((depth, pa, pb, pc, (shade, shade + 6 if shade < 240 else 255, min(255, shade + 14))))
    items.sort(key=lambda t: t[0], reverse=True)
    for _, pa, pb, pc, col in items:
        dr.polygon([pa, pb, pc], fill=col, outline=(min(255, col[0] + 8), min(255, col[1] + 8), min(255, col[2] + 8)))
    img.save(png_path)
    print("preview:", png_path, "tris", len(tris))


if __name__ == "__main__":
    d = sys.argv[1] if len(sys.argv) > 1 else "build/cad"
    for fn in sorted(os.listdir(d)):
        if fn.lower().endswith(".stl") and not fn.lower().startswith("test"):
            name = fn[:-4]
            p = os.path.join(d, fn)
            preview(p, os.path.join(d, name + "_preview.png"))
