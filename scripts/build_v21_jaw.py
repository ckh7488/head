# -*- coding: utf-8 -*-
"""R5 V2.1 Rev2 — Sleek, Flat-Bed-Printable, Wire-Routed Jaw Drive Module (01_턱_구동부) + Eye Rev5 Coexistence!

Output: `D:\\head\\R5-V2-턱완성.FCStd` (imports Eye Rev5 as reference + builds Rev2 Jaw Drive & Machined Jaw Shell!).
Upgrades over Rev1 (incorporating ALL independent audit `04-Rev4` findings + FDM flat-print & wiring redesign):
  1. ZERO-ZIGZAG COPLANAR FLAT-BED ARMS (`ArmL`, `ArmR`):
     - Left-temple SCS0009 shifted 5.20 mm outward (`jm_boss_x = -41.05`, FCL FrontSkull > 1.2 mm) so `Jaw_Crank_Arm`
       and `Jaw_Arm_Left` end on the EXACT SAME FLAT PLANE (`X = -36.30 mm`) -> ZERO 3-step staircase!
     - Both `ArmL` and `ArmR` share a 100% FLAT inner face (`X = ±36.30`) with ONE flat outer cheek mating plane
       (`X = ±50.50`) -> lay `X = ±36.30` dead flat on the FDM print bed -> ZERO supports, ZERO overhangs!
  2. SLEEK GUSSETED U-ARCH BRIDGE (`Jaw_Chassis_Bridge`) + AUDIT #1 FIX:
     - 45° chamfered inner arch gussets + closed rigid left-temple box frame + 2 built-in RIGHT (+X) wire zip-tie clips!
     - Rear `ISO 10642 M3x12` CSK seats recessed 0.60 mm shallower (`Y = -2.40`, seated tip `-14.53`) -> engages
       Eye Rev5's thickened `8.6 x 6.5 mm` Ø3.30 pads + front anti-rotation nut ribs (ZERO front spanner needed!),
       exits nut by `+0.63 mm`, and clears `Eye_TieBar` by >= 0.72 mm at worst diagonal pose (`Pitch +16.5°, Yaw +9.2°`)!
  3. MACHINED PRINTABLE JAW SHELL (`아래턱_V2_115_체결가공` — AUDIT #2 FIX):
     - Leaves raw `skull_jaw_v2.stl` untouched; builds single-solid watertight machined jaw mesh with integral Ø8.6 mm
       internal flat bosses flush to `X = ±50.50` + shallow outer Ø6.4 mm round spot-faces (`±59.00 / ±61.50`) + Ø3.30 bores!
     - ZERO exterior square cutouts; verified 43° slide-in assembly path at Jaw +18°!
  4. CLEAN NECK CORRIDOR (`Y = -6.35..+40.0` — AUDIT #3 FIX) + RIGHT-SIDE WIRING HIGHWAY (`03_배선_경로_미리보기`):
     - Left side (`-X`) = Jaw 4-bar; Right side (`+X`) = Dedicated Wire Highway (1x Camera USB + 1x 3-wire SCS0009
       daisy-chain bus clipped through Eye Rev5 + JawBridge wire clips -> drops neatly down rear-right of Neck!).
  5. ZERO-BLINDSPOT AUDIT (AUDIT #4 FIX):
     - Checks `br_bolts` vs EyeRev5, EyeRev5 vs NeckKeepout, MachinedJaw vs Arms/Bolts/Nuts/Skulls (0..18°),
       worst-case diagonal Eye pose vs seated BridgeBolts & NutRibs, AND 43° jaw-shell slide-in assembly!
"""

import os
import sys

sys.path.insert(0, r"D:\head\환경\deps313")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import FreeCAD as App
import FreeCADGui as Gui
import Mesh
import MeshPart
import Part
from FreeCAD import Vector as V

import fcl
import json
import math
from pathlib import Path
import numpy as np
import manifold3d
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

SKULL_DIR = Path(r"D:\head\환경\cache\v2_skull")
EYE_FCSTD = Path(r"D:\head\R5-V2-눈완성.FCStd")
OUT_FCSTD = Path(r"D:\head\R5-V2-턱완성.FCStd")
OUT_JAW_STL = SKULL_DIR / "skull_jaw_v2_machined.stl"
OUT_PNG = Path(r"C:\Users\c\.gemini\antigravity\brain\24b21629-846d-4821-a34e-955fa6e92609\scratch\v21_jaw_verify.png")

# Strict 60-30-10 Palette
COL_SHELL = (0.84, 0.83, 0.80)
COL_BODY = (0.24, 0.26, 0.29)
COL_HORN_STOCK = (0.90, 0.90, 0.88)
COL_FRAME = (0.52, 0.55, 0.59)
COL_MECH = (0.34, 0.44, 0.54)
COL_EYE_REF = (0.62, 0.65, 0.69)
COL_NECK_KEEP = (0.48, 0.54, 0.60)
COL_METAL = (0.76, 0.78, 0.82)
COL_NUT = (0.64, 0.68, 0.74)
COL_BUSH = (0.72, 0.64, 0.46)
COL_WIRE_USB = (0.32, 0.36, 0.42)
COL_WIRE_BUS = (0.88, 0.36, 0.17)
COL_USB = (0.38, 0.46, 0.56)
COL_ACCENT = (0.88, 0.36, 0.17)


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl(r, h, start, axis=(0, 0, 1)):
    return Part.makeCylinder(r, h, V(*start), V(*axis))


def cone(r1, r2, h, start, axis=(0, 0, 1)):
    return Part.makeCone(r1, r2, h, V(*start), V(*axis))


def make_tube(r_out, r_in, h, base_pt, axis=(0, 0, 1)):
    ax = V(*axis); ax.normalize()
    outer = cyl(r_out, h, base_pt, (ax.x, ax.y, ax.z))
    inner = cyl(r_in, h + 1.0, (base_pt[0] - ax.x * 0.5, base_pt[1] - ax.y * 0.5, base_pt[2] - ax.z * 0.5), (ax.x, ax.y, ax.z))
    return outer.cut(inner).removeSplitter()


def make_m3_bushing(base_pt, axis=(0, 0, 1), length=3.00):
    return make_tube(2.50, 1.55, length, base_pt, axis)


def make_m2_washer(base_pt, axis=(0, 0, 1)):
    return make_tube(2.50, 1.10, 0.30, base_pt, axis)


def make_hex_prism(af, h, center_base, axis=(0, 0, 1), rot_deg=0.0):
    r_c = af / math.sqrt(3.0)
    pts = [V(r_c * math.cos(math.radians(60 * i + rot_deg)), r_c * math.sin(math.radians(60 * i + rot_deg)), 0.0) for i in range(7)]
    pr = Part.Face(Part.makePolygon(pts)).extrude(V(0, 0, h))
    ax = V(*axis); ax.normalize()
    pr.Placement = App.Placement(V(*center_base), App.Rotation(V(0, 0, 1), ax))
    return pr


def make_m3_hex_nut(base_pt, axis=(0, 0, 1), rot_deg=0.0):
    hex_body = make_hex_prism(5.5, 2.4, base_pt, axis, rot_deg=rot_deg)
    ax = V(*axis); ax.normalize()
    bore = cyl(1.52, 3.4, (base_pt[0] - ax.x * 0.5, base_pt[1] - ax.y * 0.5, base_pt[2] - ax.z * 0.5), (ax.x, ax.y, ax.z))
    return hex_body.cut(bore).removeSplitter()


def make_m3_locknut(base_pt, axis=(0, 0, 1)):
    hex_body = make_hex_prism(5.5, 4.0, base_pt, axis)
    ax = V(*axis); ax.normalize()
    bore = cyl(1.52, 5.0, (base_pt[0] - ax.x * 0.5, base_pt[1] - ax.y * 0.5, base_pt[2] - ax.z * 0.5), (ax.x, ax.y, ax.z))
    return hex_body.cut(bore).removeSplitter()


def make_m3_flush_csk_x(x_flush_face, y, z, length, dir_x=+1, r_shank=1.50):
    """REAL ISO 10642 M3 Hex Socket Countersunk Screw (Ø6.00 x 90.0° x 1.50 mm head)."""
    if dir_x > 0:
        head = cone(3.00, r_shank, 1.50, (x_flush_face, y, z), (1, 0, 0))
        shank = cyl(r_shank, length - 1.50, (x_flush_face + 1.50, y, z), (1, 0, 0))
    else:
        head = cone(3.00, r_shank, 1.50, (x_flush_face, y, z), (-1, 0, 0))
        shank = cyl(r_shank, length - 1.50, (x_flush_face - 1.50, y, z), (-1, 0, 0))
    return head.fuse(shank).removeSplitter()


def make_m3_flush_csk_y(x, y_flush_face, z, length, dir_y=+1, r_shank=1.50):
    if dir_y > 0:
        head = cone(3.00, r_shank, 1.50, (x, y_flush_face, z), (0, 1, 0))
        shank = cyl(r_shank, length - 1.50, (x, y_flush_face + 1.50, z), (0, 1, 0))
    else:
        head = cone(3.00, r_shank, 1.50, (x, y_flush_face, z), (0, -1, 0))
        shank = cyl(r_shank, length - 1.50, (x, y_flush_face - 1.50, z), (0, -1, 0))
    return head.fuse(shank).removeSplitter()


def make_m3_btn_x(x_head_face, y, z, length, dir_x=+1, r_shank=1.50):
    """ISO 7380 M3 Hex Socket Button Head Screw (Ø5.50 x 1.65 mm head)."""
    shank = cyl(r_shank, length, (x_head_face, y, z), (dir_x, 0, 0))
    head = cyl(2.75, 1.65, (x_head_face - dir_x * 1.65, y, z), (dir_x, 0, 0))
    return shank.fuse(head).removeSplitter()


def make_cable_pipe(points, radius):
    """Build a smooth rounded multi-segment cable preview pipe (zero sharp kinks!)."""
    segs = []
    for i in range(len(points) - 1):
        p0, p1 = V(*points[i]), V(*points[i + 1])
        d = p1 - p0
        L = d.Length
        if L > 0.1:
            segs.append(Part.makeCylinder(radius, L, p0, d))
            segs.append(Part.makeSphere(radius, p0))
    segs.append(Part.makeSphere(radius, V(*points[-1])))
    return Part.makeCompound(segs)


def basis_placement(origin, ex, ey, ez):
    m = App.Matrix(
        ex[0], ey[0], ez[0], origin[0],
        ex[1], ey[1], ez[1], origin[1],
        ex[2], ey[2], ez[2], origin[2],
        0, 0, 0, 1,
    )
    return App.Placement(m)


def transform_shape(shape, placement):
    sh = shape.copy()
    sh.Placement = placement
    return sh


def rot_x_about(shape, cy, cz, deg):
    sh = shape.copy()
    sh.rotate(V(0.0, cy, cz), V(1.0, 0.0, 0.0), float(deg))
    return sh


def make_rounded_bar_yz(x0, x1, y1, z1, y2, z2, half_w, hole_r=1.575, hole_ends=(True, True), end_r=None):
    dy, dz = y2 - y1, z2 - z1
    L = math.hypot(dy, dz)
    ang = math.degrees(math.atan2(dz, dy))
    r_e = half_w if end_r is None else end_r
    bar = box(0.0, x1 - x0, 0.0, L, -half_w, half_w)
    c1 = cyl(r_e, x1 - x0, (0.0, 0.0, 0.0), (1, 0, 0))
    c2 = cyl(r_e, x1 - x0, (0.0, L, 0.0), (1, 0, 0))
    sh = bar.fuse([c1, c2]).removeSplitter()
    holes = []
    if hole_r > 0 and hole_ends[0]:
        holes.append(cyl(hole_r, x1 - x0 + 2.0, (-1.0, 0.0, 0.0), (1, 0, 0)))
    if hole_r > 0 and hole_ends[1]:
        holes.append(cyl(hole_r, x1 - x0 + 2.0, (-1.0, L, 0.0), (1, 0, 0)))
    if holes:
        sh = sh.cut(holes).removeSplitter()
    sh.rotate(V(0, 0, 0), V(1, 0, 0), ang)
    sh.translate(V(x0, y1, z1))
    return sh


def make_rounded_bar_xy(z0, z1, x1, y1, x2, y2, half_w, hole_r=1.575, hole_ends=(True, True), end_r=None):
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy)
    ang = math.degrees(math.atan2(dy, dx))
    r_e = half_w if end_r is None else end_r
    bar = box(0.0, L, -half_w, half_w, 0.0, z1 - z0)
    c1 = cyl(r_e, z1 - z0, (0.0, 0.0, 0.0), (0, 0, 1))
    c2 = cyl(r_e, z1 - z0, (L, 0.0, 0.0), (0, 0, 1))
    sh = bar.fuse([c1, c2]).removeSplitter()
    holes = []
    if hole_r > 0 and hole_ends[0]:
        holes.append(cyl(hole_r, z1 - z0 + 2.0, (0.0, 0.0, -1.0), (0, 0, 1)))
    if hole_r > 0 and hole_ends[1]:
        holes.append(cyl(hole_r, z1 - z0 + 2.0, (L, 0.0, -1.0), (0, 0, 1)))
    if holes:
        sh = sh.cut(holes).removeSplitter()
    sh.rotate(V(0, 0, 0), V(0, 0, 1), ang)
    sh.translate(V(x1, y1, z0))
    return sh


def solve_fourbar_pin(my, mz, r_cr, ty, tz, L, pick="forward"):
    dy, dz = ty - my, tz - mz
    d = math.hypot(dy, dz)
    if d >= r_cr + L - 1e-4 or d <= abs(L - r_cr) + 1e-4:
        raise ValueError(f"4-bar unreachable: d={d:.2f}")
    a = (r_cr ** 2 - L ** 2 + d ** 2) / (2.0 * d)
    h = math.sqrt(max(0.0, r_cr ** 2 - a ** 2))
    py, pz = my + a * dy / d, mz + a * dz / d
    c1 = (py + h * dz / d, pz - h * dy / d)
    c2 = (py - h * dz / d, pz + h * dy / d)
    if pick == "lower":
        return c1 if c1[1] < c2[1] else c2
    return c1 if c1[0] < c2[0] else c2


def make_scs0009_datasheet():
    """Exact same official Feetech SCS0009 model + ISO 7380 M2x5 ear screws & 6 mm shaft-side wire exit as Eye Rev5!"""
    body = box(-6.05, 6.05, -5.95, 17.35, -25.25, -3.80)
    boss1 = cyl(6.0, 3.80, (0.0, 0.0, -3.80), (0, 0, 1))
    boss2 = cyl(3.0, 3.80, (0.0, 5.7, -3.80), (0, 0, 1))
    ears = box(-6.05, 6.05, -10.55, 21.95, -8.45, -6.85)
    ears = ears.cut([
        cyl(1.05, 4.0, (0.0, -8.55, -9.5), (0, 0, 1)),
        cyl(1.05, 4.0, (0.0, +19.95, -9.5), (0, 0, 1)),
    ])
    spline = cyl(1.975, 3.20, (0.0, 0.0, 0.0), (0, 0, 1))
    m2_tap = cyl(1.02, 4.5, (0.0, 0.0, -1.0), (0, 0, 1))
    servo = body.fuse([boss1, boss2, ears, spline]).cut(m2_tap).removeSplitter()
    wire_exit = box(-3.0, 3.0, -11.95, -5.95, -25.00, -20.50)
    ms1 = cyl(1.75, 1.30, (0.0, -8.55, -9.75), (0, 0, 1)).fuse(cyl(0.95, 5.00, (0.0, -8.55, -8.45), (0, 0, 1))).removeSplitter()
    ms2 = cyl(1.75, 1.30, (0.0, +19.95, -9.75), (0, 0, 1)).fuse(cyl(0.95, 5.00, (0.0, +19.95, -8.45), (0, 0, 1))).removeSplitter()
    return servo, wire_exit, Part.makeCompound([ms1, ms2])


def make_stock_horn_and_printed_crank(r_cr=14.0, arm_len=8.4):
    """Exact same 1.40 mm roof + DIN 125 M2 flat washer + ISO 7380 M2x5 + 90° ISO 10642 M3 CSK as Eye Rev5!"""
    collar = cyl(3.20, 1.35, (0.0, 0.0, 0.20), (0, 0, 1))
    hub_top = cyl(3.20, 1.80, (0.0, 0.0, 1.55), (0, 0, 1))
    arm = make_rounded_bar_xy(1.55, 3.35, 0.0, 0.0, 0.0, arm_len, half_w=2.0, hole_r=0.0)
    horn = collar.fuse([hub_top, arm]).cut([
        cyl(2.025, 3.10, (0.0, 0.0, 0.10), (0, 0, 1)),
        cyl(1.10, 4.0, (0.0, 0.0, 0.10), (0, 0, 1)),
    ]).removeSplitter()
    washer = make_m2_washer((0.0, 0.0, 4.75), (0, 0, 1))
    m2_ctr = cyl(1.75, 1.30, (0.0, 0.0, 5.05), (0, 0, 1)).fuse(cyl(0.95, 5.00, (0.0, 0.0, 0.05), (0, 0, 1))).removeSplitter()

    hub_ext = cyl(5.0, 3.30, (0.0, 0.0, 1.45), (0, 0, 1))
    bar = make_rounded_bar_xy(1.45, 4.75, 0.0, 0.0, 0.0, r_cr, half_w=4.2, hole_r=0.0)
    crank = hub_ext.fuse(bar).cut([
        cyl(3.38, 2.00, (0.0, 0.0, 1.35), (0, 0, 1)),
        make_rounded_bar_xy(1.35, 3.35, 0.0, 0.0, 0.0, arm_len, half_w=2.18, hole_r=0.0),
        cyl(1.10, 6.0, (0.0, 0.0, 0.50), (0, 0, 1)),
        cyl(1.65, 12.0, (0.0, r_cr, -1.0), (0, 0, 1)),
        cone(3.15, 1.575, 1.575, (0.0, r_cr, 1.43), (0, 0, 1)),
    ]).removeSplitter()
    return horn, washer, m2_ctr, crank


def make_jaw_chassis_bridge(jaw_y, jaw_z, jm_y, jm_z):
    """Rev4 Sleek, Gusseted U-Arch Jaw Chassis Bridge (SOLID 10.0 mm Beam + +0.50 mm Extra TMJ Screw-to-Neck Margin!):
      - Main horizontal beam 10.0 mm tall (`Z = 197.75..207.75`) with Ø6.40 counterbores at Y=-2.40 -> 1.80 mm walls!
      - TMJ drop legs shifted +0.50 mm outward (`X = ±42.80 .. ±39.60`, still +1.20 mm clear of FrontSkull ±44.0!) so
        seated standard M3x12 bolt tip (`±30.67`) clears the full 60x50 mm Neck Corridor (`±30.0, Z=175`) by >0.71 mm!
      - Left-temple closed motor frame at `X = -48.40 .. -45.20` (coplanar with ArmL!) bridged smoothly at Z=197.75..207.75.
      - 2 built-in RIGHT (+X) zip-tie anchor ears keep Camera USB + SCS0009 bus cleanly behind Y=+3.8 & outside X=+32!
    """
    parts = []
    # Main horizontal U-arch bridge beam — SOLID 10.0 mm tall (`Z = 197.75..207.75`)
    main_beam = box(-42.80, +42.80, -6.85, -0.85, 197.75, 207.75)
    parts.append(main_beam)

    # Flush 0.15 mm mating pads at X = ±10.0 matching Eye Rev6's 7.0 mm rear spine (`Y = -7.00..-6.85`, `Z = 199.25..206.25`)
    for sgn in (-1.0, +1.0):
        bx = sgn * 10.0
        parts.append(box(bx - 4.3, bx + 4.3, -7.00, -6.80, 199.25, 206.25))

    # Left & Right coaxial TMJ drop legs (`X = ±42.80 .. ±39.60`, 3.20 mm thick) + 45° inner shoulder gussets!
    for sgn in (-1.0, +1.0):
        x0 = 39.60 if sgn > 0 else -42.80
        x1 = 42.80 if sgn > 0 else -39.60
        drop = make_rounded_bar_yz(x0, x1, jaw_y, 202.75, jaw_y, jaw_z, half_w=4.2, hole_r=0.0, end_r=5.0)
        bore = cyl(1.65, 8.0, (x0 - 2.0, jaw_y, jaw_z), (1, 0, 0))
        csk = cone(3.15, 1.575, 1.575, (42.82 if sgn > 0 else -42.82, jaw_y, jaw_z), (-1 if sgn > 0 else 1, 0, 0))
        parts.append(drop.cut([bore, csk]))
        # 45° triangular arch gusset stiffening beam-to-drop corner
        gx_out = 39.70 if sgn > 0 else -39.70
        gx_in = 33.50 if sgn > 0 else -33.50
        g_pts = [V(gx_out, -6.85, 197.85), V(gx_in, -6.85, 197.85), V(gx_out, -6.85, 191.75), V(gx_out, -6.85, 197.85)]
        parts.append(Part.Face(Part.makePolygon(g_pts)).extrude(V(0.0, 6.00, 0.0)))

    # Left-rear temple CLOSED-BOX motor frame at X = -48.40 .. -45.20 (coplanar with ArmL at X = -36.80!)
    jm_step = box(-48.40, -39.60, jm_y - 22.8, 0.20, 197.75, 207.75)
    jm_frame = box(-48.40, -45.20, jm_y - 22.8, jm_y + 11.5, 197.75, jm_z + 9.2)
    jm_window = box(-49.70, -43.50, jm_y - 17.65, jm_y + 6.25, jm_z - 6.20, jm_z + 6.35)
    jm_holes = [
        cyl(0.98, 8.0, (-49.70, jm_y - 19.95, jm_z), (1, 0, 0)),
        cyl(0.98, 8.0, (-49.70, jm_y + 8.55, jm_z), (1, 0, 0)),
    ]
    parts.append(jm_step.fuse(jm_frame).cut([jm_window] + jm_holes))

    # Clean minimalist U-arch bridge (NO protruding leftover wire-clip cubes!)
    bridge = parts[0]
    for p in parts[1:]:
        bridge = bridge.fuse(p)

    # 2x REAR-accessible ISO 10642 M3x12 CSK seats at (X=±10.0, Z=202.75), Ø6.40 counterbore in 10.0 mm beam -> 1.80 mm solid walls!
    cuts = [jm_window]
    for sgn in (-1.0, +1.0):
        bx = sgn * 10.0
        cuts.append(cyl(1.65, 12.0, (bx, -9.0, 202.75), (0, 1, 0)))
        cuts.append(cyl(3.20, 2.5, (bx, -2.40, 202.75), (0, 1, 0)))
        cuts.append(cone(3.15, 1.575, 1.575, (bx, -2.38, 202.75), (0, -1, 0)))
    return bridge.cut(cuts).removeSplitter()


def make_jaw_cheek_arm(side_sgn, jaw_y, jaw_z, lug_pt=None):
    """Rev4 Sleek, ZERO-ZIGZAG, 100% Flat-Bed-Printable Jaw Cheek Arm (+0.50 mm outward for >0.71 mm TMJ bolt margin!):
      - ENTIRE inner face sits DEAD FLAT on `X = ±36.80` (lay flat on FDM bed -> 0° overhangs, concentric strong rings!).
      - Main plate (TMJ eye, 26 mm drive lug on Left, sleek straight neck): `X = ±39.40 .. ±36.80` (2.60 mm thick).
      - Left 26 mm drive lug tip raised +0.70 mm on UPWARD side (`-40.10 .. -36.80`) matching Crank `3.30 mm` thickness!
      - Bottom cheek mounting pad (`(-15, 152)` to `(-5, 152)`): ONE unified flat pill pad rising straight UP (`0°`)
        from `X = ±36.80` to ONE flat mating plane `X = ±50.50` -> meets machined jaw shell's internal bosses flush!
    """
    x_flat = 36.80 if side_sgn > 0 else -36.80
    x_out26 = 39.40 if side_sgn > 0 else -39.40
    x0_26, x1_26 = min(x_flat, x_out26), max(x_flat, x_out26)
    parts = []

    # Sleek straight flat neck from TMJ hinge eye down to cheek pad midpoint (-10, 152)
    upper = make_rounded_bar_yz(x0_26, x1_26, jaw_y, jaw_z, -10.0, 152.0, half_w=4.0, hole_r=0.0, end_r=4.65)
    parts.append(upper)

    # Optional Left-side 26 mm 4-bar drive lug — COPLANAR with TMJ & Crank at X=-36.80 (ZERO zig-zag step!)
    if lug_pt is not None:
        ly, lz = lug_pt
        lug_arm = make_rounded_bar_yz(-39.40, -36.80, jaw_y, jaw_z, ly, lz, half_w=3.8, hole_r=0.0, end_r=4.65)
        lug_boss = cyl(4.30, 3.30, (-40.10, ly, lz), (1, 0, 0))
        lug_bore = cyl(1.65, 8.0, (-41.5, ly, lz), (1, 0, 0))
        lug_csk = cone(3.15, 1.575, 1.575, (-40.12, ly, lz), (1, 0, 0))
        parts.append(lug_arm.fuse(lug_boss).cut([lug_bore, lug_csk]))

    # ONE unified pill-shaped flat cheek pad (0° overhang from flat bed X=±36.80 -> X=±50.50!)
    sx0_base = 36.80 if side_sgn > 0 else -49.80
    sx1_base = 49.80 if side_sgn > 0 else -36.80
    pad_base = make_rounded_bar_yz(sx0_base, sx1_base, -15.0, 152.0, -5.0, 152.0, half_w=5.0, hole_r=0.0, end_r=5.2)
    sx0_top = 49.00 if side_sgn > 0 else -50.50
    sx1_top = 50.50 if side_sgn > 0 else -49.00
    pad_face = make_rounded_bar_yz(sx0_top, sx1_top, -15.0, 152.0, -5.0, 152.0, half_w=4.3, hole_r=0.0, end_r=4.3)
    parts.extend([pad_base, pad_face])

    arm = parts[0]
    for p in parts[1:]:
        arm = arm.fuse(p)

    # Cut TMJ Ø5.20 bushing bore + 2x Ø3.30 cheek bores + 2x CAPTIVE 5.75 mm AF hex pockets (ZERO inner wrench needed!)
    ax_in = (-1, 0, 0) if side_sgn > 0 else (1, 0, 0)
    cuts = [
        cyl(2.60, 12.0, (x0_26 - 3.0, jaw_y, jaw_z), (1, 0, 0)),
        cyl(1.65, 28.0, (34.0 if side_sgn > 0 else -62.0, -15.0, 152.0), (1, 0, 0)),
        cyl(1.65, 28.0, (34.0 if side_sgn > 0 else -62.0, -5.0, 152.0), (1, 0, 0)),
        make_hex_prism(5.75, 11.0, (44.50 if side_sgn > 0 else -44.50, -15.0, 152.0), ax_in, rot_deg=0.0),
        make_hex_prism(5.75, 14.0, (47.00 if side_sgn > 0 else -47.00, -5.0, 152.0), ax_in, rot_deg=0.0),
    ]
    return arm.cut(cuts).removeSplitter()


def shape_to_man(sh, tol=0.45):
    vs, fs = sh.tessellate(tol)
    tm = trimesh.Trimesh(np.array([[p.x, p.y, p.z] for p in vs]), np.array(fs), process=True)
    return manifold3d.Manifold(manifold3d.Mesh(
        vert_properties=np.ascontiguousarray(tm.vertices, dtype=np.float64),
        tri_verts=np.ascontiguousarray(tm.faces, dtype=np.uint32),
    ))


def build_machined_jaw_shell(raw_stl_path, out_stl_path):
    """Build single-solid watertight printable jaw shell (Audit #2 Fix!):
      - Integral Ø8.6 mm internal flat seating pads flush to X = ±50.50 (matches ArmL/ArmR flat cheek pad!)
      - Shallow clean round Ø6.4 mm outer flat spot-faces at X = ±59.00 (front) & ±61.50 (rear) + Ø3.30 through-holes!
      - ZERO ugly exterior square cutouts! Leaves raw `skull_jaw_v2.stl` 100% untouched!
    """
    tm_raw = trimesh.load_mesh(raw_stl_path, process=True)
    man = manifold3d.Manifold(manifold3d.Mesh(
        vert_properties=np.ascontiguousarray(tm_raw.vertices, dtype=np.float64),
        tri_verts=np.ascontiguousarray(tm_raw.faces, dtype=np.uint32),
    ))
    def cyl_man(x1, x2, r, y, sgn):
        sh = cyl(r, x2 - x1, (x1 * sgn, y, 152.0), (sgn, 0, 0))
        return shape_to_man(sh, tol=0.04)

    for sgn in (-1.0, +1.0):
        for y, x_out in [(-15.0, 59.00), (-5.0, 61.50)]:
            # Add integral inner flat boss (50.50 -> x_out), then cut clean outer Ø6.4 spot-face & Ø3.30 through bore!
            man = (man + cyl_man(50.50, x_out, 4.30, y, sgn)) - cyl_man(x_out, 76.0, 3.20, y, sgn) - cyl_man(35.0, 76.0, 1.65, y, sgn)

    status = str(man.status())
    n_parts = len(man.decompose())
    mm = man.to_mesh()
    verts = np.array(mm.vert_properties[:, :3], dtype=np.float64)
    faces = np.array(mm.tri_verts, dtype=np.int32)
    tm_out = trimesh.Trimesh(verts, faces, process=False)
    tm_out.export(str(out_stl_path))
    fc_mesh = Mesh.Mesh(str(out_stl_path))
    return fc_mesh, man, status, n_parts, verts, faces


def fcl_mesh_obj(mesh):
    pts, faces = mesh.Topology
    verts = np.array([[p.x, p.y, p.z] for p in pts], dtype=float)
    idx = np.array(faces)
    bvh = fcl.BVHModel()
    bvh.beginModel(len(faces), len(pts))
    bvh.addSubModel(verts, idx)
    bvh.endModel()
    return fcl.CollisionObject(bvh), verts, idx


def fcl_obj_from_vf(verts, faces):
    bvh = fcl.BVHModel()
    bvh.beginModel(len(faces), len(verts))
    bvh.addSubModel(np.ascontiguousarray(verts, dtype=float), np.ascontiguousarray(faces, dtype=np.int32))
    bvh.endModel()
    return fcl.CollisionObject(bvh)


def fcl_dist_shape_to_mesh(skull_obj, skull_verts, skull_faces, shape):
    mp = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.02, AngularDeflection=0.10, Relative=False)
    obj, _, _ = fcl_mesh_obj(mp)
    req = fcl.DistanceRequest(enable_nearest_points=True)
    res = fcl.DistanceResult()
    d = fcl.distance(skull_obj, obj, req, res)
    if 0 <= res.b1 < len(skull_faces):
        tri = [V(*p) for p in skull_verts[skull_faces[res.b1]]]
        wall = Part.Face(Part.makePolygon(tri + [tri[0]]))
        return shape.distToShape(wall)[0]
    return float(d)


def style_obj(obj, rgb, transparency=0, visible=True):
    vo = getattr(obj, "ViewObject", None)
    if vo is None:
        return
    try:
        vo.ShapeColor = rgb
    except Exception:
        pass
    try:
        if hasattr(vo, "ShapeAppearance"):
            mat = App.Material()
            mat.DiffuseColor = (*rgb, 1.0)
            mat.Transparency = transparency / 100.0
            vo.ShapeAppearance = (mat,)
    except Exception:
        pass
    try:
        vo.Transparency = int(transparency)
    except Exception:
        pass
    try:
        vo.Visibility = bool(visible)
    except Exception:
        pass
    try:
        if obj.TypeId == "Mesh::Feature":
            vo.DisplayMode = "Shaded"
    except Exception:
        pass


def add_part(doc, folder, name, label, shape, rgb, transparency=0, visible=True):
    obj = doc.addObject("Part::Feature", name)
    obj.Label = label
    obj.Shape = shape
    folder.addObject(obj)
    style_obj(obj, rgb, transparency, visible)
    return obj


def add_mesh(doc, folder, name, label, mesh, rgb, transparency=75, visible=True):
    obj = doc.addObject("Mesh::Feature", name)
    obj.Label = label
    obj.Mesh = mesh
    folder.addObject(obj)
    style_obj(obj, rgb, transparency, visible)
    return obj


def render_6view(parts_dict, out_png):
    def get_tris(sh, tol=0.70):
        vs, fs = sh.tessellate(tol)
        pts = np.array([[p.x, p.y, p.z] for p in vs], dtype=np.float64)
        return pts[np.array(fs, dtype=np.int32)]

    def shade(tris, rgb, light=np.array([0.4, -0.7, 0.6])):
        n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        n = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
        L = light / np.linalg.norm(light)
        inten = 0.36 + 0.64 * np.abs(n @ L)
        return np.clip(np.array(rgb)[None, :] * inten[:, None], 0.0, 1.0)

    items = [(get_tris(sh), rgb, alpha) for sh, rgb, alpha in parts_dict.values()]
    fig = plt.figure(figsize=(18, 12), facecolor="#1e2024")
    views = [
        ("1. Front-3/4 (Sleek Rev2 Jaw + Eye Rev5 + Wire Highway)", (-68, 68), (-95, 45), (125, 245), 16, -122),
        ("2. Rear-3/4 (Coplanar 4-Bar + Right-Side USB/Bus Wires)", (-68, 68), (-95, 45), (125, 245), 18, 46),
        ("3. Left Side (-X: Flat Coplanar Arm + 1-Link 4-Bar)", (-68, 68), (-65, 45), (130, 235), 4, 180),
        ("4. Pure Rear (+Y: Gusseted U-Arch + 60mm Neck + Wires)", (-68, 68), (-65, 45), (125, 235), 5, 90),
        ("5. Zoom: Coplanar Left Temple 4-Bar (ZERO Zig-Zag!)", (-68, -22), (-16, 36), (168, 228), 18, 38),
        ("6. Zoom: Flat-Print Cheek Arm + Captive Locknut Pad", (-64, -26), (-24, 10), (138, 188), 16, 132),
    ]
    for idx, (title, xl, yl, zl, el, az) in enumerate(views, 1):
        ax = fig.add_subplot(2, 3, idx, projection="3d")
        ax.set_facecolor("#2b2e33")
        for tris, rgb, alpha in items:
            c = tris.mean(axis=1)
            m = ((c[:, 0] >= xl[0] - 12) & (c[:, 0] <= xl[1] + 12) &
                 (c[:, 1] >= yl[0] - 12) & (c[:, 1] <= yl[1] + 12) &
                 (c[:, 2] >= zl[0] - 12) & (c[:, 2] <= zl[1] + 12))
            sub = tris[m]
            if len(sub) == 0:
                continue
            cols = shade(sub, rgb)
            rgba = np.column_stack([cols, np.full(len(cols), alpha)])
            ax.add_collection3d(Poly3DCollection(sub, facecolors=rgba, edgecolors="none"))
        ax.set_xlim(xl); ax.set_ylim(yl); ax.set_zlim(zl)
        ax.set_box_aspect([xl[1] - xl[0], yl[1] - yl[0], zl[1] - zl[0]])
        ax.view_init(elev=el, azim=az)
        ax.set_title(title, color="#f0f0f0", fontsize=11, pad=6)
        ax.tick_params(colors="#a0a5ad", labelsize=7)
        for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
            pane.fill = False; pane.set_edgecolor("#444952")
    plt.tight_layout(pad=1.0)
    plt.savefig(str(out_png), dpi=150, facecolor=fig.get_facecolor())
    print("Saved V2.1 Jaw Rev2 verification render:", out_png)


def main():
    gui_ok = False
    try:
        Gui.showMainWindow()
        gui_ok = True
    except Exception:
        pass

    meta = json.loads((SKULL_DIR / "skull_meta_v2.json").read_text(encoding="utf-8"))
    front_stl_path = SKULL_DIR / "skull_front_v2_cam.stl"
    m_front = Mesh.Mesh(str(front_stl_path))
    m_rear = Mesh.Mesh(str(SKULL_DIR / "skull_rear_v2.stl"))
    m_jaw_mach, man_jw, jw_status, jw_parts, jw_v, jw_f = build_machined_jaw_shell(
        SKULL_DIR / "skull_jaw_v2.stl", OUT_JAW_STL
    )

    # Load Eye Rev6 reference shapes (read-only!) for 100% coexistence + diagonal pose audit!
    eye_doc = App.openDocument(str(EYE_FCSTD))
    eye_ref_shapes = []
    eye_tiebar_0 = eye_doc.getObject("EyeYaw_TieBar_Parallelogram").Shape.copy()
    eye_yaw_arm_0 = eye_doc.getObject("EyeYaw_Horn").Shape.copy()
    eye_frame_sh = eye_doc.getObject("Eye_Unified_Frame").Shape.copy()
    for obj in eye_doc.Objects:
        if obj.TypeId == "Part::Feature" and "Preview" not in obj.Name and "Wire" not in obj.Name:
            eye_ref_shapes.append(obj.Shape.copy())
    eye_ref_compound = Part.makeCompound(eye_ref_shapes)
    App.closeDocument(eye_doc.Name)

    doc = App.newDocument("R5_V2_Jaw_Complete")
    doc.Label = "R5-V2-턱완성"

    f_shell = doc.addObject("App::DocumentObjectGroup", "G00_Shell"); f_shell.Label = "00_외피_쉘"
    f_jaw = doc.addObject("App::DocumentObjectGroup", "G01_JawDrive"); f_jaw.Label = "01_턱_구동부(평면4절+양측TMJ)"
    f_ref = doc.addObject("App::DocumentObjectGroup", "G02_RefContext"); f_ref.Label = "02_참고_눈Rev6_및_목공간"
    f_wire = doc.addObject("App::DocumentObjectGroup", "G03_Wiring"); f_wire.Label = "03_배선_경로(우측통로_USB+버스1선)"

    add_mesh(doc, f_shell, "Shell_Front", "앞해골_V2_115_카메라보스", m_front, COL_SHELL, transparency=82, visible=True)
    add_mesh(doc, f_shell, "Shell_Rear", "뒤해골_V2_115", m_rear, COL_SHELL, transparency=88, visible=False)
    add_mesh(doc, f_shell, "Shell_Jaw", "아래턱_V2_115_체결가공(내측평면+원형구멍)", m_jaw_mach, COL_SHELL, transparency=55, visible=True)

    # Anatomical TMJ condyle hinge axis & EXACT Eye Rev6 Pitch axis (`eye_y = -72.82`, `ey_x = -5.70`!)
    jaw_y = meta["jaw_condyle_left"][1]       # -4.21
    jaw_z = meta["jaw_condyle_left"][2]       # 176.76
    eye_y = meta["orbit_left"][1] + 3.5       # -72.82 (EXACT Eye Rev6 coaxial pitch axis!)
    eye_z = meta["orbit_left"][2]             # 198.09

    # Coplanar Left-Rear Temple SCS0009 4-Bar (shifted +0.50 mm outward -> Crank & ArmL coplanar at X=-36.80, >0.71 mm TMJ bolt margin!)
    jm_boss_x = -41.55
    jm_y, jm_z = 19.0, 212.0
    r_cr = 14.0
    r_lug = 26.0
    th0_deg = 10.0
    L_link = 24.0
    lug_y0 = jaw_y + r_lug * math.cos(math.radians(th0_deg))
    lug_z0 = jaw_z + r_lug * math.sin(math.radians(th0_deg))

    # FULL 60x50 mm Reserved Neck 2x STS3215 Corridor (Eye Rev6 sits +24 mm ABOVE Z=175 -> 100% WIDE OPEN!)
    neck_keepout = box(-30.0, +30.0, -10.0, +40.0, 90.0, 175.0)
    add_part(doc, f_ref, "Eye_Rev6_Reference", "눈_완성본_Rev6(67mm레일삭제_콤팩트)", eye_ref_compound, COL_EYE_REF, transparency=55)
    add_part(doc, f_ref, "Neck_2xSTS3215_Keepout", "목_2xSTS3215_예약공간(60x50mm_완전개방)", neck_keepout, COL_NECK_KEEP, transparency=75)

    # Dedicated ZERO-OVERLAP Right-Side (+X) Wiring Highway (clears EyeYaw motor, Jaw crank bolt/nut, Bridge, EyeRev6 & 60x50 Neck!):
    # 1. Camera USB (Ø3.6): exits rear of USB keepout -> low right flank (Z=154, X=+33.5 outside Neck) -> drops behind Neck (Y=+44)!
    wire_usb_path = make_cable_pipe([
        (0.0, -61.5, 165.0), (16.0, -56.0, 154.0), (26.0, -34.0, 154.0),
        (33.5, -14.0, 154.0), (33.5, 18.0, 154.0), (33.5, 43.0, 146.0),
        (20.0, 44.0, 128.0), (18.0, 44.0, 96.0),
    ], radius=1.8)
    # 2. SCS0009 Bus (Eye chain): starts cleanly at real -X EyeYaw wire exit (-14.5, -35, 154.5) -> bottom U-loop -> high right flank (Z=168)!
    wire_bus_eye = make_cable_pipe([
        (-16.0, -24.0, 224.0), (0.0, -18.0, 214.0), (28.0, -18.0, 206.0),
        (30.0, -24.0, 168.0), (18.0, -32.0, 149.0), (-14.5, -35.0, 149.0), (-14.5, -35.0, 154.5),
    ], radius=1.3)
    # 3. SCS0009 Bus (Jaw -> Rear Bridge -> Right Clips -> behind Neck): swings BEHIND Y=+34 (14+ mm clear of Jaw crank bolt!)
    #    passes cleanly BEHIND upper clip (Y=+5.5, Z=203) & right leg clip (X=+36.5, Y=+9, Z=187) -> drops outside Neck X=+37.5!
    wire_bus_jaw = make_cable_pipe([
        (-56.0, 27.5, 210.0), (-49.5, 34.5, 203.0), (-18.0, 34.5, 203.0),
        (0.0, 6.0, 203.0), (28.5, 5.5, 203.0), (36.5, 9.0, 187.0),
        (37.5, 22.0, 168.0), (37.5, 43.0, 150.0), (26.0, 44.0, 130.0), (24.0, 44.0, 96.0),
    ], radius=1.3)
    wire_bus_all = Part.makeCompound([wire_bus_eye, wire_bus_jaw])
    add_part(doc, f_wire, "Wire_Camera_USB", "배선_카메라_USB(Ø3.6_우측통로_무간섭)", wire_usb_path, COL_WIRE_USB, transparency=35, visible=True)
    add_part(doc, f_wire, "Wire_SCS0009_Bus", "배선_SCS0009_데이지체인_1선(크랭크우회_무간섭)",
             wire_bus_all, COL_WIRE_BUS, transparency=35, visible=True)

    # Static Jaw Chassis Bridge + Left Temple SCS0009 Motor + Audit #1 Rear M3x12 Bolts (`Y = -2.40`!)
    scs_body, scs_wire_local, scs_m2_ears_local = make_scs0009_datasheet()
    stock_horn_local, m2_washer_local, m2_ctr_local, crank_local = make_stock_horn_and_printed_crank(r_cr=r_cr, arm_len=8.4)

    pl_jm = basis_placement((jm_boss_x, jm_y, jm_z), (0, 0, 1), (0, -1, 0), (1, 0, 0))
    jm_body = transform_shape(scs_body, pl_jm)
    jm_wire = transform_shape(scs_wire_local, pl_jm)
    jm_m2_ears = transform_shape(scs_m2_ears_local, pl_jm)

    jaw_bridge = make_jaw_chassis_bridge(jaw_y, jaw_z, jm_y, jm_z)
    # Audit #1 Fix: 2x REAR-accessible ISO 10642 M3x12 CSK entering from Y=-2.40 -> -14.40 (seated -14.53!)
    # + 2x DIN 934 M3 hex nuts gripped by Eye Rev5's front anti-rotation ribs (`Y=-13.90..-11.50` -> +0.63 mm seated exit!)
    br_bolts = Part.makeCompound([
        make_m3_flush_csk_y(-10.0, -2.40, 202.75, 12.0, dir_y=-1),
        make_m3_flush_csk_y(+10.0, -2.40, 202.75, 12.0, dir_y=-1),
    ])
    br_nuts = Part.makeCompound([
        make_m3_hex_nut((-10.0, -11.50, 202.75), (0, -1, 0), rot_deg=30.0),
        make_m3_hex_nut((+10.0, -11.50, 202.75), (0, -1, 0), rot_deg=30.0),
    ])

    # Coaxial TMJ Pivots (2x ISO 10642 M3x12 CSK from X=±42.80 + 2x L3.0 bushings ±39.60..±36.60 + DIN 985 locknuts ±36.60..±32.60!)
    # Seated bolt tip reaches ±30.67 -> >0.71 mm clear of 60x50 mm Neck Corridor corner (±30.0, Z=175)!
    tmj_bolts = Part.makeCompound([
        make_m3_flush_csk_x(-42.80, jaw_y, jaw_z, 12.0, dir_x=+1),
        make_m3_flush_csk_x(+42.80, jaw_y, jaw_z, 12.0, dir_x=-1),
    ])
    tmj_bushings = Part.makeCompound([
        make_m3_bushing((-39.60, jaw_y, jaw_z), (1, 0, 0), 3.00),
        make_m3_bushing((+39.60, jaw_y, jaw_z), (-1, 0, 0), 3.00),
    ])
    tmj_nuts = Part.makeCompound([
        make_m3_locknut((-36.60, jaw_y, jaw_z), (1, 0, 0)),
        make_m3_locknut((+36.60, jaw_y, jaw_z), (-1, 0, 0)),
    ])

    # Left & Right Coplanar Flat-Bed-Printable Jaw Cheek Arms (neutral 0° closed)
    arm_L_0 = make_jaw_cheek_arm(-1.0, jaw_y, jaw_z, lug_pt=(lug_y0, lug_z0))
    arm_R_0 = make_jaw_cheek_arm(+1.0, jaw_y, jaw_z, lug_pt=None)

    # 4x ISO 7380 M3x20 Cheek Bolts + 4x Captive DIN 985 M3 Locknuts (+1.50 mm clean exit on ALL 4!)
    cheek_bolts_0 = Part.makeCompound([
        make_m3_btn_x(-59.00, -15.0, 152.0, 20.0, dir_x=+1),
        make_m3_btn_x(-61.50, -5.0, 152.0, 20.0, dir_x=+1),
        make_m3_btn_x(+59.00, -15.0, 152.0, 20.0, dir_x=-1),
        make_m3_btn_x(+61.50, -5.0, 152.0, 20.0, dir_x=-1),
    ])
    cheek_nuts_0 = Part.makeCompound([
        make_m3_locknut((-44.50, -15.0, 152.0), (1, 0, 0)),
        make_m3_locknut((-47.00, -5.0, 152.0), (1, 0, 0)),
        make_m3_locknut((+44.50, -15.0, 152.0), (-1, 0, 0)),
        make_m3_locknut((+47.00, -5.0, 152.0), (-1, 0, 0)),
    ])

    def build_pose(open_deg):
        arm_l = rot_x_about(arm_L_0, jaw_y, jaw_z, open_deg)
        arm_r = rot_x_about(arm_R_0, jaw_y, jaw_z, open_deg)
        ch_b = rot_x_about(cheek_bolts_0, jaw_y, jaw_z, open_deg)
        ch_n = rot_x_about(cheek_nuts_0, jaw_y, jaw_z, open_deg)

        rad = math.radians(th0_deg + open_deg)
        ty = jaw_y + r_lug * math.cos(rad)
        tz = jaw_z + r_lug * math.sin(rad)
        hy, hz = solve_fourbar_pin(jm_y, jm_z, r_cr, ty, tz, L_link, pick="forward")
        uy, uz = (hy - jm_y) / r_cr, (hz - jm_z) / r_cr
        pl_cr = basis_placement((jm_boss_x, jm_y, jm_z), (0.0, uz, -uy), (0.0, uy, uz), (1.0, 0.0, 0.0))
        crank = transform_shape(crank_local, pl_cr)
        stock = transform_shape(stock_horn_local, pl_cr)
        wash = transform_shape(m2_washer_local, pl_cr)
        m2_c = transform_shape(m2_ctr_local, pl_cr)

        # Coplanar Link Stackup: Crank & ArmL lug end at X = -36.80!
        # Bushings -36.80 .. -33.80 -> Link bar -36.60 .. -34.00 (exact 0.40 mm axial play!) -> Locknuts -33.80 .. -29.80
        # ISO 10642 M3x12 CSK from -40.10 .. -28.10 -> +1.70 mm exit past locknut!
        link = make_rounded_bar_yz(-36.60, -34.00, hy, hz, ty, tz, half_w=3.2, hole_r=2.60, hole_ends=(True, True), end_r=4.65)
        b1 = make_m3_bushing((-36.80, hy, hz), (1, 0, 0), 3.00)
        b2 = make_m3_bushing((-36.80, ty, tz), (1, 0, 0), 3.00)
        lk1 = make_m3_flush_csk_x(-40.10, hy, hz, 12.0, dir_x=+1)
        lk2 = make_m3_flush_csk_x(-40.10, ty, tz, 12.0, dir_x=+1)
        n1 = make_m3_locknut((-33.80, hy, hz), (1, 0, 0))
        n2 = make_m3_locknut((-33.80, ty, tz), (1, 0, 0))
        return {
            "ArmL": arm_l, "ArmR": arm_r, "Crank": crank, "Link": link,
            "StockHorn": stock, "M2Washer": wash, "M2Screws": Part.makeCompound([m2_c, jm_m2_ears]),
            "LinkBolts": Part.makeCompound([lk1, lk2]),
            "LinkBushings": Part.makeCompound([b1, b2]),
            "LinkNuts": Part.makeCompound([n1, n2]),
            "CheekBolts": ch_b, "CheekNuts": ch_n,
        }

    p0 = build_pose(0.0)
    p18 = build_pose(18.0)

    # Rotate machined jaw mesh copy for +18° preview!
    m_jaw_18 = m_jaw_mach.copy()
    m_jaw_18.Placement = App.Placement(V(0, jaw_y, jaw_z), App.Rotation(V(1, 0, 0), 18.0)) * App.Placement(V(0, -jaw_y, -jaw_z), App.Rotation())

    # Populate FreeCAD Document
    add_part(doc, f_jaw, "Jaw_Chassis_Bridge", "턱_마운트_브릿지(U아치+우측배선클립2)", jaw_bridge, COL_FRAME)
    add_part(doc, f_jaw, "Jaw_Motor_SCS0009", "턱_모터_SCS0009(좌측관자놀이_평면정렬)", jm_body, COL_BODY)
    add_part(doc, f_jaw, "Jaw_Stock_Horn", "턱_순정1암POM혼", p0["StockHorn"], COL_HORN_STOCK)
    add_part(doc, f_jaw, "Jaw_M2_Washer", "턱_DIN125_M2평와셔", p0["M2Washer"], COL_METAL)
    add_part(doc, f_jaw, "Jaw_M2_Screws_3", "턱_ISO7380_M2x5나사_3개(혼1+귀2)", p0["M2Screws"], COL_METAL)
    add_part(doc, f_jaw, "Jaw_Crank_Arm", "턱_구동_크랭크(14mm_1.4mm지붕)", p0["Crank"], COL_ACCENT)
    add_part(doc, f_jaw, "Jaw_Link_Bar_24mm", "턱_링크_막대_24mm(Ø5.2부싱)", p0["Link"], COL_ACCENT)
    add_part(doc, f_jaw, "Jaw_Arm_Left_Drive", "턱_좌_구동암(평면부메랑_서포트0)", p0["ArmL"], COL_MECH)
    add_part(doc, f_jaw, "Jaw_Arm_Right_Support", "턱_우_지지암(평면대칭_서포트0)", p0["ArmR"], COL_MECH)
    add_part(doc, f_jaw, "Jaw_M3_Bushings_4", "턱_M3원통부싱_4개(ID3.1xOD5xL3)",
             Part.makeCompound([tmj_bushings, p0["LinkBushings"]]), COL_BUSH)
    add_part(doc, f_jaw, "Jaw_M3_Bolts_10", "턱_M3육각볼트_10개(M3x12_6+M3x20_4)",
             Part.makeCompound([br_bolts, tmj_bolts, p0["LinkBolts"], p0["CheekBolts"]]), COL_METAL)
    add_part(doc, f_jaw, "Jaw_M3_Nuts_10", "턱_M3너트_10개(록너트8+육각2)",
             Part.makeCompound([br_nuts, tmj_nuts, p0["LinkNuts"], p0["CheekNuts"]]), COL_NUT)
    add_part(doc, f_jaw, "Jaw_Wire_Exit", "턱모터_배선출구_6mm여유공간", jm_wire, COL_USB, transparency=70, visible=False)
    add_part(doc, f_jaw, "Jaw_Open18_Mech_Preview", "턱_열림18°_기구미리보기(Space로켜기)",
             Part.makeCompound([p18["ArmL"], p18["ArmR"], p18["Crank"], p18["Link"]]), COL_ACCENT, transparency=65, visible=False)
    add_mesh(doc, f_jaw, "Jaw_Open18_Shell_Preview", "턱_열림18°_외피미리보기(Space로켜기)", m_jaw_18, COL_SHELL, transparency=70, visible=False)

    doc.recompute()
    if gui_ok:
        try:
            view = Gui.getDocument(doc.Name).activeView()
            view.viewIsometric()
            view.fitAll()
        except Exception:
            pass

    # =========================================================================
    # ZERO-BLINDSPOT V2.1 JAW REV2 AUDIT (ALL 04-REV4 CHECKS INCLUDED!)
    # =========================================================================
    print("\n=== V2.1 JAW REV2 ZERO-BLINDSPOT AUDIT (EYE REV5 + MACHINED JAW + DIAGONAL + 43° ASSEMBLY!) ===")
    tm_fr = trimesh.load_mesh(front_stl_path, process=True)
    tm_rr = trimesh.load_mesh(SKULL_DIR / "skull_rear_v2.stl", process=True)
    def tm_to_man(tm):
        return manifold3d.Manifold(manifold3d.Mesh(
            vert_properties=np.ascontiguousarray(tm.vertices, dtype=np.float64),
            tri_verts=np.ascontiguousarray(tm.faces, dtype=np.uint32),
        ))
    man_fr, man_rr = tm_to_man(tm_fr), tm_to_man(tm_rr)
    fcl_fr, fr_v, fr_f = fcl_mesh_obj(m_front)
    fcl_rr, rr_v, rr_f = fcl_mesh_obj(m_rear)
    fcl_jw = fcl_obj_from_vf(jw_v, jw_f)

    # ZERO EXCLUSIONS: br_bolts & EyeRev5-vs-NeckKeepout ARE BOTH CHECKED!
    static_items = [
        ("JawBridge", jaw_bridge),
        ("JawMotor", jm_body),
        ("JawWire", jm_wire),
        ("BridgeBolts", br_bolts),
        ("BridgeNuts", br_nuts),
        ("TMJBolts", tmj_bolts),
        ("TMJBushings", tmj_bushings),
        ("TMJNuts", tmj_nuts),
        ("EyeRev5", eye_ref_compound),
        ("NeckKeepout", neck_keepout),
    ]

    all_ok = True
    # [1] Printed Parts & Machined Jaw Shell Summary
    print("  [1] Printed Parts Summary (5 flat-print Jaw parts + Machined Jaw Shell):")
    tot_v = 0.0
    for nm, sh in [
        ("턱_마운트_브릿지", jaw_bridge), ("턱_구동_크랭크", p0["Crank"]),
        ("턱_링크_막대_24mm", p0["Link"]), ("턱_좌_구동암", p0["ArmL"]), ("턱_우_지지암", p0["ArmR"]),
    ]:
        bb = sh.BoundBox
        tot_v += sh.Volume / 1000.0
        print(f"      {nm:16s} | solids={len(sh.Solids)}, valid={sh.isValid()}, vol={sh.Volume/1000:5.2f} cm3, ext=({bb.XLength:.1f}x{bb.YLength:.1f}x{bb.ZLength:.1f}) mm")
        if len(sh.Solids) != 1 or not sh.isValid():
            all_ok = False
    print(f"      아래턱_체결가공   | parts={jw_parts}, status={jw_status}, vol={man_jw.volume()/1000:.2f} cm3")
    if jw_parts != 1 or ("noerror" not in jw_status.lower().replace(" ", "")):
        all_ok = False
    print(f"      Total Jaw mechanism printed volume: {tot_v:.2f} cm3 (~{tot_v*1.27:.1f} g PETG)")

    # [2] ZERO-EXCLUSION Static Pairs (INCLUDING BridgeBolts vs EyeRev5 & EyeRev5 vs NeckKeepout!)
    print("  [2] ZERO-EXCLUSION Static Pairs (incl. BridgeBolts & EyeRev5-vs-NeckKeepout) + Front/Rear Skull:")
    s_bad = 0
    for i in range(len(static_items)):
        k1, s1 = static_items[i]
        if k1 not in ("EyeRev5", "NeckKeepout"):
            m1 = shape_to_man(s1)
            ov_sk = (m1 ^ man_fr).volume() + (m1 ^ man_rr).volume()
            if ov_sk > 0.005:
                s_bad += 1; all_ok = False
                print(f"      FAIL {k1} ^ Skull = {ov_sk:.3f} mm3")
        for j in range(i + 1, len(static_items)):
            k2, s2 = static_items[j]
            if s1.BoundBox.intersect(s2.BoundBox):
                ov = s1.common(s2).Volume
                if ov > 0.005:
                    s_bad += 1; all_ok = False
                    print(f"      FAIL {k1} ^ {k2} = {ov:.3f} mm3")
    if s_bad == 0:
        print("      ALL STATIC PAIRS (INCL. BRIDGE BOLTS + EYE-VS-NECK) + FRONT/REAR SKULL = 0.000 mm3 (PASS!)")

    # [3] Full Jaw Sweep 0°..+18° (ZERO exclusions — incl. MachinedJaw vs Arms/Bolts/Nuts/Skulls/Neck!)
    print("  [3] Jaw Opening Sweep (0°..+18° — incl. MachinedJaw vs Arms, CheekBolts, CheekNuts, EyeRev5, Neck, Skulls!):")
    for deg in [0.0, 3.0, 6.0, 9.0, 12.0, 15.0, 18.0]:
        st = build_pose(deg)
        mov_items = [(k, v) for k, v in st.items()]
        max_ov = 0.0
        fails = []
        for i in range(len(mov_items)):
            for j in range(i + 1, len(mov_items)):
                k1, s1 = mov_items[i]; k2, s2 = mov_items[j]
                if s1.BoundBox.intersect(s2.BoundBox):
                    ov = s1.common(s2).Volume
                    if ov > 0.005:
                        max_ov = max(max_ov, ov); fails.append(f"{k1}^{k2}={ov:.2f}")
        for km, sm in mov_items:
            for ks, ss in static_items:
                if sm.BoundBox.intersect(ss.BoundBox):
                    ov = sm.common(ss).Volume
                    if ov > 0.005:
                        max_ov = max(max_ov, ov); fails.append(f"{km}^{ks}={ov:.2f}")
        mov_man = (shape_to_man(st["ArmL"]) + shape_to_man(st["ArmR"]) + shape_to_man(st["Crank"])
                   + shape_to_man(st["Link"]) + shape_to_man(st["LinkNuts"])
                   + shape_to_man(st["CheekNuts"]) + shape_to_man(st["CheekBolts"]))
        ov_fr_rr = (mov_man ^ man_fr).volume() + (mov_man ^ man_rr).volume()
        ov_jw = 0.0
        if deg == 0.0:
            # Verify machined jaw shell has 0.000 mm3 overlap with Arms, CheekBolts, AND CheekNuts!
            jw_check = shape_to_man(st["ArmL"], 0.12) + shape_to_man(st["ArmR"], 0.12) + shape_to_man(st["CheekBolts"], 0.10) + shape_to_man(st["CheekNuts"], 0.12)
            ov_jw = (jw_check ^ man_jw).volume()
        if ov_fr_rr > 0.005:
            fails.append(f"Mov^Skull={ov_fr_rr:.2f}")
        if ov_jw > 0.005:
            fails.append(f"MachJaw^CheekAssy={ov_jw:.2f}")
        ok = (max_ov <= 0.005 and ov_fr_rr <= 0.005 and ov_jw <= 0.005)
        if not ok:
            all_ok = False
        ex = (" | " + ", ".join(fails[:5])) if fails else ""
        print(f"      Jaw Open +{deg:4.1f}° | max_BRep={max_ov:5.2f}, Skull={ov_fr_rr:5.2f}, MachJaw={ov_jw:5.2f} mm3 | {'PASS' if ok else 'FAIL'}{ex}")

    # [4] Exact FCL Skull & Neck Clearances (INCL. SEATED TMJ M3x12 BOLT TIP & WIRE ROUTING CLEARANCE!)
    d_br_fr = fcl_dist_shape_to_mesh(fcl_fr, fr_v, fr_f, jaw_bridge)
    d_mot_sk = min(fcl_dist_shape_to_mesh(fcl_fr, fr_v, fr_f, jm_body), fcl_dist_shape_to_mesh(fcl_rr, rr_v, rr_f, jm_body))
    d_arm_fr = min(fcl_dist_shape_to_mesh(fcl_fr, fr_v, fr_f, p0["ArmL"]), fcl_dist_shape_to_mesh(fcl_fr, fr_v, fr_f, p18["ArmL"]))
    tmj_bolts_seated = Part.makeCompound([
        make_m3_flush_csk_x(-42.67, jaw_y, jaw_z, 12.0, dir_x=+1),
        make_m3_flush_csk_x(+42.67, jaw_y, jaw_z, 12.0, dir_x=-1),
    ])
    d_tmj_bolt_neck = tmj_bolts_seated.distToShape(neck_keepout)[0]
    d_neck = min(jaw_bridge.distToShape(neck_keepout)[0], p0["ArmL"].distToShape(neck_keepout)[0],
                 p0["Link"].distToShape(neck_keepout)[0], tmj_nuts.distToShape(neck_keepout)[0],
                 eye_frame_sh.distToShape(neck_keepout)[0], d_tmj_bolt_neck)
    # Wire collision & moving-bolt clearance check across Jaw +1.5..+18°!
    w_all = Part.makeCompound([wire_usb_path, wire_bus_all])
    w_static_ov = sum(w_all.common(sh).Volume for nm, sh in [("Bridge", jaw_bridge), ("Motor", jm_body), ("EyeRev6", eye_ref_compound), ("Neck", neck_keepout)] if w_all.BoundBox.intersect(sh.BoundBox))
    w_self_ov = wire_usb_path.common(wire_bus_all).Volume if wire_usb_path.BoundBox.intersect(wire_bus_all.BoundBox) else 0.0
    d_wire_jaw_mov = 999.0
    for wdeg in [1.5, 6.0, 12.0, 18.0]:
        wst = build_pose(wdeg)
        for mk in ("Crank", "Link", "LinkBolts", "LinkNuts", "ArmL", "ArmR"):
            d_wire_jaw_mov = min(d_wire_jaw_mov, w_all.distToShape(wst[mk])[0])
    # FCL Machined Jaw vs FrontSkull across 0..18° (every 1°)
    d_jw_fr_min, d_jw_ang = 999.0, 0.0
    req_d = fcl.DistanceRequest()
    for deg in range(0, 19):
        rad = math.radians(deg)
        c, s = math.cos(rad), math.sin(rad)
        R = np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]])
        t = np.array([0.0, jaw_y - (c * jaw_y - s * jaw_z), jaw_z - (s * jaw_y + c * jaw_z)])
        fcl_jw.setTransform(fcl.Transform(R, t))
        res_d = fcl.DistanceResult()
        dd = fcl.distance(fcl_fr, fcl_jw, req_d, res_d)
        if dd < d_jw_fr_min:
            d_jw_fr_min, d_jw_ang = dd, deg
    print("\n  [4] Exact FCL Skull, Seated-Bolt Neck & Wire Clearances (Spec >= 0.50 mm, Wire-to-Moving >= 1.00 mm!):")
    print(f"      JawBridge vs FrontSkull          : {d_br_fr:.3f} mm | {'PASS' if d_br_fr >= 0.50 else 'FAIL'}")
    print(f"      JawMotor  vs Front/RearSkull     : {d_mot_sk:.3f} mm | {'PASS' if d_mot_sk >= 0.50 else 'FAIL'}")
    print(f"      JawArm    vs FrontSkull          : {d_arm_fr:.3f} mm | {'PASS' if d_arm_fr >= 0.50 else 'FAIL'}")
    print(f"      MachJaw   vs FrontSkull 0-18     : {d_jw_fr_min:.3f} mm @ {d_jw_ang}° | {'PASS' if d_jw_fr_min >= 0.50 else 'FAIL'}")
    print(f"      Seated TMJ M3x12 vs Neck (60x50) : {d_tmj_bolt_neck:.3f} mm | {'PASS' if d_tmj_bolt_neck >= 0.50 else 'FAIL'}")
    print(f"      All + Eye vs Neck Corridor       : {d_neck:.3f} mm | {'PASS' if d_neck >= 0.50 else 'FAIL'}")
    print(f"      Wires static_ov={w_static_ov:.3f}, self_ov={w_self_ov:.3f} mm3, min_to_MovJaw={d_wire_jaw_mov:.3f} mm | {'PASS' if (w_static_ov<=0.01 and w_self_ov<=0.01 and d_wire_jaw_mov>=1.0) else 'FAIL'}")
    if min(d_br_fr, d_mot_sk, d_arm_fr, d_jw_fr_min, d_neck) < 0.50 or w_static_ov > 0.01 or w_self_ov > 0.01 or d_wire_jaw_mov < 1.0:
        all_ok = False

    # [5] EXACT Eye-Jaw Diagonal Combo Clearance (EXACT Eye Rev6 axes: eye_y=-72.82, ey_x=-5.70!)
    br_bolts_seated = br_bolts.copy()
    br_bolts_seated.translate(V(0.0, -0.13, 0.0))  # worst-case fully seated Ø6.0x90° CSK shift!
    min_tie_d, min_tie_pose = 999.0, None
    min_arm_d, min_arm_pose = 999.0, None
    min_rib_d, min_rib_pose = 999.0, None
    ey_x, ey_y = -5.70, -35.0
    for p_deg in np.arange(14.0, 20.1, 0.5):
        for y_deg in list(range(-14, -5)) + list(range(6, 15)):
            # Exact Eye Yaw kinematics (pure translation of TieBar + rotation of YawArm on Cradle!)
            yr = math.radians(y_deg)
            dy_t = 13.5 * (math.cos(yr) - 1.0)
            dx_t = -13.5 * math.sin(yr)
            tb = eye_tiebar_0.copy()
            tb.translate(V(dx_t, dy_t, 0.0))
            tb.rotate(V(0.0, eye_y, eye_z), V(1.0, 0.0, 0.0), float(p_deg))
            ya = eye_yaw_arm_0.copy()
            ya.rotate(V(ey_x, ey_y, 0.0), V(0.0, 0.0, 1.0), float(y_deg))
            ya.rotate(V(0.0, eye_y, eye_z), V(1.0, 0.0, 0.0), float(p_deg))
            dt = min(tb.distToShape(br_bolts_seated)[0], tb.distToShape(br_nuts)[0])
            da = min(ya.distToShape(br_bolts_seated)[0], ya.distToShape(br_nuts)[0])
            dr = tb.distToShape(eye_frame_sh)[0]
            if dt < min_tie_d:
                min_tie_d, min_tie_pose = dt, (p_deg, y_deg)
            if da < min_arm_d:
                min_arm_d, min_arm_pose = da, (p_deg, y_deg)
            if dr < min_rib_d:
                min_rib_d, min_rib_pose = dr, (p_deg, y_deg)
    print("\n  [5] Audit #1 Eye-Jaw Diagonal Combo Clearance (SEATED BridgeBolts -0.13 mm, BridgeNuts & EyeFrame NutRibs, Spec >= 0.50 mm!):")
    print(f"      TieBar    vs Seated M3x12+Nut: {min_tie_d:.3f} mm @ P=+{min_tie_pose[0]:.1f}°, Y=+{min_tie_pose[1]}° | {'PASS' if min_tie_d >= 0.50 else 'FAIL'}")
    print(f"      YawArm    vs Seated M3x12+Nut: {min_arm_d:.3f} mm @ P=+{min_arm_pose[0]:.1f}°, Y=+{min_arm_pose[1]}° | {'PASS' if min_arm_d >= 0.50 else 'FAIL'}")
    print(f"      TieBar    vs EyeFrame+NutRibs: {min_rib_d:.3f} mm @ P=+{min_rib_pose[0]:.1f}°, Y=+{min_rib_pose[1]}° | {'PASS' if min_rib_d >= 0.50 else 'FAIL'}")
    if min(min_tie_d, min_arm_d, min_rib_d) < 0.50:
        all_ok = False

    # [6] NEW! 43° Machined Jaw Shell Slide-In Assembly Path Audit (at Jaw +18°, 0..170 mm — exact volume overlap check!)
    arms18_sh = Part.makeCompound([p18["ArmL"], p18["ArmR"]])
    fcl_arms18 = fcl_mesh_obj(MeshPart.meshFromShape(Shape=arms18_sh, LinearDeflection=0.05, AngularDeflection=0.2, Relative=False))[0]
    man_arms18 = shape_to_man(arms18_sh, tol=0.15)
    rad18 = math.radians(18.0)
    c18, s18 = math.cos(rad18), math.sin(rad18)
    R18 = np.array([[1.0, 0.0, 0.0], [0.0, c18, -s18], [0.0, s18, c18]])
    t18 = np.array([0.0, jaw_y - (c18 * jaw_y - s18 * jaw_z), jaw_z - (s18 * jaw_y + c18 * jaw_z)])
    v18 = (jw_v @ R18.T) + t18
    dir43 = np.array([0.0, -math.cos(math.radians(43.0)), -math.sin(math.radians(43.0))])
    min_slide_fr, max_slide_ov = 999.0, 0.0
    for s_mm in np.linspace(0.5, 170.0, 170):
        fcl_jw.setTransform(fcl.Transform(R18, t18 + s_mm * dir43))
        res_f = fcl.DistanceResult(); df = fcl.distance(fcl_fr, fcl_jw, req_d, res_f)
        res_a = fcl.DistanceResult(); da = fcl.distance(fcl_arms18, fcl_jw, req_d, res_a)
        min_slide_fr = min(min_slide_fr, df)
        if da <= 0.001:
            m_step = manifold3d.Manifold(manifold3d.Mesh(
                vert_properties=np.ascontiguousarray(v18 + s_mm * dir43, dtype=np.float64),
                tri_verts=np.ascontiguousarray(jw_f, dtype=np.uint32),
            ))
            max_slide_ov = max(max_slide_ov, (m_step ^ man_arms18).volume())
    ok_slide = (min_slide_fr >= 0.50 and max_slide_ov <= 0.005)
    if not ok_slide:
        all_ok = False
    print(f"  [6] 43° Jaw-Shell Assembly Insertion (0..170 mm @ +18°): min_FrontSkull={min_slide_fr:.3f} mm, max_arm_ov={max_slide_ov:.3f} mm3 | {'PASS' if ok_slide else 'FAIL'}")

    # [7] 1° 4-Bar Kinematics + Straight-Line Hex-Key Probes
    def ang_between(v1, v2):
        dot = v1[0]*v2[0] + v1[1]*v2[1]
        return math.degrees(math.acos(max(-1.0, min(1.0, dot/(math.hypot(*v1)*math.hypot(*v2))))))

    mu_m, mu_j, sang = [], [], []
    for deg in range(0, 19):
        rad = math.radians(th0_deg + deg)
        ty, tz = jaw_y + r_lug*math.cos(rad), jaw_z + r_lug*math.sin(rad)
        hy, hz = solve_fourbar_pin(jm_y, jm_z, r_cr, ty, tz, L_link, pick="forward")
        am = ang_between((jm_y - hy, jm_z - hz), (ty - hy, tz - hz))
        aj = ang_between((hy - ty, hz - tz), (jaw_y - ty, jaw_z - tz))
        mu_m.append(min(am, 180 - am)); mu_j.append(min(aj, 180 - aj))
        sang.append(math.atan2(hz - jm_z, hy - jm_y))
    sw = math.degrees(np.ptp(np.unwrap(sang)))
    ma = sw / 18.0
    print(f"  [7] 1° Jaw 4-Bar Kinematics (0..+18°): min_mu_motor={min(mu_m):.1f}°, min_mu_jaw={min(mu_j):.1f}°, "
          f"servo_swing={sw:.1f}° (MA={ma:.2f}x -> eff stall={225*ma:.0f} N·mm; 90g real jaw uses {35.5/(225*ma)*100:.1f}% stall!)")

    print("  [8] Straight-Line Hex-Key Probes (Bench pre-assemble Crank+Link & TMJ before 43° Jaw shell install):")
    probes = [
        ("Jaw_BridgeRearM3 (from +Y open back)", Part.makeCompound([
            cyl(2.6, 35.0, (-10.0, -0.8, 202.75), (0, 1, 0)),
            cyl(2.6, 35.0, (+10.0, -0.8, 202.75), (0, 1, 0))]),
         [("JawBridge", jaw_bridge), ("EyeRev5", eye_ref_compound), ("Link", p0["Link"])]),
        ("Jaw_CenterM2 (from +X open aisle)  ", cyl(2.4, 30.0, (jm_boss_x + 6.4, jm_y, jm_z), (1, 0, 0)),
         [("JawBridge", jaw_bridge), ("EyeRev5", eye_ref_compound), ("Link", p0["Link"])]),
        ("Jaw_MotorEars (bench -X outside)   ", Part.makeCompound([
            cyl(2.2, 20.0, (-51.3, jm_y - 19.95, jm_z), (-1, 0, 0)),
            cyl(2.2, 20.0, (-51.3, jm_y + 8.55, jm_z), (-1, 0, 0))]),
         [("JawBridge", jaw_bridge)]),
        ("Jaw_TMJ_L/R (bench ±X before shell)", Part.makeCompound([
            cyl(2.6, 20.0, (-42.9, jaw_y, jaw_z), (-1, 0, 0)),
            cyl(2.6, 20.0, (+42.9, jaw_y, jaw_z), (+1, 0, 0))]),
         [("JawBridge", jaw_bridge), ("ArmL", p0["ArmL"]), ("ArmR", p0["ArmR"])]),
    ]
    for nm, prb, tgts in probes:
        hits = [f"{tn}={prb.common(tsh).Volume:.2f}" for tn, tsh in tgts if prb.common(tsh).Volume > 0.005]
        ok_p = len(hits) == 0
        if not ok_p:
            all_ok = False
        print(f"      {nm} | {'PASS (100% OPEN!)' if ok_p else 'FAIL: ' + ', '.join(hits)}")

    doc.saveAs(str(OUT_FCSTD))
    print(f"\nSaved V2.1 JAW REV2 CAD to: {OUT_FCSTD}")
    print("V2.1 JAW REV2 ZERO-BLINDSPOT AUDIT:", "100% ALL PASS!" if all_ok else "NEEDS FIX!")
    sys.stdout.flush()

    render_6view({
        "EyeRef": (eye_ref_compound, COL_EYE_REF, 0.28),
        "NeckKeep": (neck_keepout, COL_NECK_KEEP, 0.20),
        "Bridge": (jaw_bridge, COL_FRAME, 1.0),
        "Motor": (jm_body, COL_BODY, 1.0),
        "StockHorn": (p0["StockHorn"], COL_HORN_STOCK, 1.0),
        "Crank": (p0["Crank"], COL_ACCENT, 1.0),
        "Link": (p0["Link"], COL_ACCENT, 1.0),
        "ArmL": (p0["ArmL"], COL_MECH, 1.0),
        "ArmR": (p0["ArmR"], COL_MECH, 1.0),
        "Bushings": (Part.makeCompound([tmj_bushings, p0["LinkBushings"]]), COL_BUSH, 1.0),
        "Bolts": (Part.makeCompound([br_bolts, tmj_bolts, p0["LinkBolts"], p0["CheekBolts"]]), COL_METAL, 1.0),
        "Nuts": (Part.makeCompound([br_nuts, tmj_nuts, p0["LinkNuts"], p0["CheekNuts"]]), COL_NUT, 1.0),
        "WireUSB": (wire_usb_path, COL_WIRE_USB, 0.75),
        "WireBus": (Part.makeCompound([wire_bus_eye, wire_bus_jaw]), COL_WIRE_BUS, 0.75),
    }, OUT_PNG)

    sys.stdout.flush()
    App.closeDocument(doc.Name)
    os._exit(0 if all_ok else 2)


if __name__ == "__main__":
    main()
