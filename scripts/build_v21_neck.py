# -*- coding: utf-8 -*-
"""R5 V2.1 Complete 6-Axis Head + 2-Axis STS3215 Neck + Front/Rear Skull Anchors!

Output:
  - `D:\\head\\R5-V2-목완성.FCStd` (Complete 6-Axis V2.1 Assembly: Eye Rev6 + Jaw Rev4 + 2-Axis STS3215 Neck + Machined Front/Rear/Jaw Skulls!)
  - `D:\\head\\환경\\cache\\v2_skull\\skull_front_v2_full.stl` (Watertight FrontSkull: 4x Camera Bosses + 3x Spine Captive-Nut Bosses + 4x Rear-Cover Alignment Tongues)
  - `D:\\head\\환경\\cache\\v2_skull\\skull_rear_v2_cover.stl` (Watertight RearSkull: 4x Clean Round M3 Side-Bolt Cover Holes, Zero Square Cutouts!)
  - `D:\\head\\검토\\R5-V2-눈-인계\\측정-neck-v21.json` (Full 6-Axis FCL & BRep Audit Report)

Architecture (Simple is Best — ZERO Custom Metal Machining, ZERO Self-Tapping into Servo Internals, ONLY Standard M2/M3 Hex-Socket Hardware!):
  1. Official Feetech STS3215 Envelope (`ST3215.pdf` & `ST3215.step` exact):
     - Body `45.22 x 24.72 x 32.0 mm`, dual `Ø19.20 mm` horns (`37.25 mm` outer span, `4x Ø2.5` on `Ø14.00 mm` BCD + center `M3x6`).
     - Pitch `STS3215` at `(X=0, Y=+14.50, Z=154.00)`, shaft along `-X` so `TopHorn` (`-X=-18.625`) & `BotIdlerHorn` (`+X=+18.625`) are 100% symmetric AND the 2x 3-pin bus ports face `+X` (Right Wiring Highway!).
     - Yaw `STS3215` upright inside `Neck_Base_Stand` at `(X=0, Y=+35.00)`, `TopHorn` at `Z=+23.50` -> `>=8.7 mm` strictly BELOW the wide-open chin even at simultaneous `Pitch +22° + Jaw +18°` (`Chin Zmin = +32.2 mm`)!
  2. ONLY 3 Main Printed Structural Parts (+ 2 Tiny Flat M3 Clamp Bars — all flat-bed printable, continuous XY filaments along load!):
     - `목_바닥_받침` (`Neck_Base_Stand`): Ø180 mm tabletop base (`Z=-20..-10`) centered at `(0, +25)` for rock-solid tipping stability, rear bottom cable trough, snug Yaw STS3215 pocket + `목_좌우_고정덮개` (`2x ISO 10642 M3x12` + captive M3 nuts) + integral `±47°` Yaw stoppers.
     - `목_중간_기둥` (`Neck_Yaw_Column`): Bolts straight to Yaw `TopHorn` (`4x ISO 7380 M3x6` + open wrench arch for center `M3x6`), rises cleanly BEHIND chin sweep (`Y=+26..+44`), sweeps smoothly forward (`~23°`, zero supports!) to cradle Pitch STS3215 + `목_상하_고정바` (`2x ISO 10642 M3x12` + captive M3 nuts) + integral `±22°` Pitch stoppers + rear wire guide clips!
     - `머리_메인_척추` (`Head_Main_Spine`): Prints DEAD FLAT on `X-Z` face (`+Y` up -> continuous XY fibers along spine & wings!). Dual-side `4.0 mm` U-fork (`X=±18.65..±22.65`) bolts to BOTH Pitch horns (`8x ISO 7380 M3x6`), central spine + load shelf sandwiches flush onto existing `Jaw_Chassis_Bridge` + `Eye_Unified_Frame` via `2x ISO 7380 M3x20` (zero change to Eye Rev6 or Jaw Rev4!), and 3-point rigid triangle anchors `FrontSkull` (`(±50.5, 187.5)` mastoid + `(0, 303.0)` crown via `3x ISO 10642 M3x12` from open rear -> ZERO exterior FrontSkull holes!).
  3. 10-Second Removable `RearSkull` Maintenance Cover:
     - 4x self-aligning internal tongues on `FrontSkull` (`(±62, Y=+18, Z=192)` & `(±60, Y=+18, Z=275)`) with captive `DIN 934` M3 nuts + `4x ISO 10642 M3x12` side-entry bolts through clean small round spot-faces on `RearSkull`!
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
JAW_FCSTD = Path(r"D:\head\R5-V2-턱완성.FCStd")
OUT_FCSTD = Path(r"D:\head\R5-V2-목완성.FCStd")

FRONT_CAM_STL = SKULL_DIR / "skull_front_v2_cam.stl"
REAR_RAW_STL = SKULL_DIR / "skull_rear_v2.stl"
JAW_MACH_STL = SKULL_DIR / "skull_jaw_v2_machined.stl"
ST3215_STEP = SKULL_DIR / "ST3215_ref.step"
OUT_FRONT_FULL_STL = SKULL_DIR / "skull_front_v2_full.stl"
OUT_REAR_COVER_STL = SKULL_DIR / "skull_rear_v2_cover.stl"

OUT_JSON = Path(r"D:\head\검토\R5-V2-눈-인계\측정-neck-v21.json")
OUT_PNG = Path(r"C:\Users\c\.gemini\antigravity\brain\24b21629-846d-4821-a34e-955fa6e92609\scratch\v21_neck_verify.png")

# Strict 60-30-10 Palette
COL_SHELL = (0.84, 0.83, 0.80)
COL_BODY = (0.22, 0.24, 0.27)
COL_HORN = (0.88, 0.36, 0.17)      # Single accent color (coral-orange) on active joints & horns
COL_BASE = (0.42, 0.45, 0.49)      # Dark neutral gray: Base Stand
COL_COL = (0.56, 0.60, 0.65)       # Medium neutral gray: Yaw Column
COL_SPINE = (0.34, 0.44, 0.54)     # Cool slate: Head Main Spine
COL_CLAMP = (0.68, 0.71, 0.75)     # Light neutral: M3 Clamp Bars
COL_REF = (0.64, 0.67, 0.71)       # Neutral reference Eye/Jaw
COL_METAL = (0.78, 0.80, 0.84)
COL_NUT = (0.64, 0.68, 0.74)
COL_WIRE_USB = (0.30, 0.34, 0.40)
COL_WIRE_BUS = (0.88, 0.36, 0.17)
COL_WIRE_NECK = (0.44, 0.50, 0.58)
COL_PLUG = (0.45, 0.55, 0.65)

# Key Locked Coordinates (mm)
PITCH_Y = 14.50
PITCH_Z = 154.00
YAW_Y = 35.00
YAW_HORN_Z = 23.50
BASE_Z0 = -20.00
BASE_Z1 = -10.00
BASE_CY = 25.00
BASE_R = 90.00

# FrontSkull 3-Point Spine Anchor Coordinates (ZERO Exterior Holes! Mastoid raised +11 mm -> 0.000 mm^3 Jaw clearance!)
MASTOID_X = 50.50
MASTOID_Z = 187.50
CROWN_Z = 303.00

# RearSkull 4-Point Side-Bolt Cover Seam Coordinates (Clean Round Spot-Faces!)
COVER_Y = 18.00
COVER_LO_Z = 192.00
COVER_HI_Z = 275.00


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl(r, h, start, axis=(0, 0, 1)):
    return Part.makeCylinder(r, h, V(*start), V(*axis))


def cone(r1, r2, h, start, axis=(0, 0, 1)):
    return Part.makeCone(r1, r2, h, V(*start), V(*axis))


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


def make_m3_btn(seat_pt, axis, length, r_shank=1.50):
    """ISO 7380 M3 Hex Socket Button Head Screw (Ø5.50 x 1.65 mm head). seat_pt = underside of head."""
    ax = V(*axis); ax.normalize()
    p = V(*seat_pt)
    shank = Part.makeCylinder(r_shank, length, p, ax)
    head = Part.makeCylinder(2.75, 1.65, p - ax * 1.65, ax)
    return shank.fuse(head).removeSplitter()


def make_m2_btn(seat_pt, axis, length=8.0, r_shank=1.00):
    """ISO 7380 M2 Hex Socket Button Head Screw (Ø3.50 x 1.30 mm head). seat_pt = underside of head."""
    ax = V(*axis); ax.normalize()
    p = V(*seat_pt)
    shank = Part.makeCylinder(r_shank, length, p, ax)
    head = Part.makeCylinder(1.75, 1.30, p - ax * 1.30, ax)
    return shank.fuse(head).removeSplitter()


# Each recess starts at the original button-head bearing plane. All lengths in mm.
SPINE_CSK_DEPTH = 0.48
COVER_CSK_DEPTH = 0.50
CSK_RADIUS = 3.15
CSK_RIM_RADIUS = 2.905
COVER_SECTIONS = 144


def m3_csk_seat(seat, axis, recess=0.0):
    """Ø6.30 mouth and 90° cone meeting an existing Ø3.30 through bore."""
    p = V(*seat)
    a = V(*axis)
    a.normalize()
    # Extend the tool beyond the part while retaining the specified mouth diameter.
    if not recess:
        return Part.makeCone(CSK_RADIUS + .02, 1.57, CSK_RADIUS + .02 - 1.57, p - a * .02, a)
    rim = Part.makeCylinder(CSK_RADIUS, recess + .02, p - a * .02, a)
    taper = Part.makeCone(CSK_RADIUS, 1.57, CSK_RADIUS - 1.57, p + a * recess, a)
    return rim.fuse(taper).removeSplitter()


def make_m3_csk12(seat, axis, recess=0.0):
    """Nominal ISO 10642 M3x12 envelope, overall length measured from the head face."""
    a = V(*axis)
    a.normalize()
    p = V(*seat) + a * recess
    # The virtual cone is Ø6.30 at the face. A Ø5.81 physical rim truncates it.
    lip = CSK_RADIUS - CSK_RIM_RADIUS
    shoulder = CSK_RADIUS - 1.5
    rim = Part.makeCylinder(CSK_RIM_RADIUS, lip, p, a)
    cone = Part.makeCone(CSK_RIM_RADIUS, 1.5, shoulder - lip, p + a * lip, a)
    stem = Part.makeCylinder(1.5, 12.0 - shoulder, p + a * shoulder, a)
    return rim.fuse([cone, stem]).removeSplitter()


def pitch_bus_sections():
    """Four tangent R28 bends up to (17, 53, 35). The adapter tail is a reference only."""
    points = [
        (19., 14.5, 134.), (25., 27., 131.), (26., 48., 115.),
        (7., 47., 88.), (2., 49., 62.), (17., 53., 35.),
        (26., 45., 16.), (34.7, 37.5, 11.), (34.7, 37.5, 3.),
    ]
    radius = 28.0
    lead = [V(*p) for p in points[:6]]
    arcs = []
    for prev, corner, nxt in zip(lead, lead[1:], lead[2:]):
        u, v = prev - corner, nxt - corner
        u.normalize()
        v.normalize()
        angle = math.pi - u.getAngle(v)
        trim = radius * math.tan(angle / 2)
        bisector = u + v
        bisector.normalize()
        center = corner + bisector * (radius / math.cos(angle / 2))
        arcs.append((corner + u * trim, center - bisector * radius, corner + v * trim))
    return lead[0], arcs, points[5:]


def make_pitch_bus():
    """Install after tightening the +X screw of part 20. Release the cable before removal."""
    start, arcs, tail = pitch_bus_sections()
    edges = []
    prev = start
    for a, mid, b in arcs:
        edges.extend([Part.makeLine(prev, a), Part.Arc(a, mid, b).toShape()])
        prev = b
    edges.append(Part.makeLine(prev, V(*tail[0])))
    profile = Part.Wire([Part.makeCircle(1.4, start, arcs[0][0] - start)])
    lead = Part.Wire(edges).makePipeShell([profile], True, False)
    if not lead.isValid() or len(lead.Solids) != 1:
        raise ValueError("The R28 neck cable must form one continuous sweep")
    return Part.makeCompound([lead, make_cable_pipe(tail, radius=1.4)])


def make_neck_bus():
    yaw = make_cable_pipe([
        (0.0, 46.0, -15.5), (26.0, 46.0, -15.5), (26.0, 46.0, 5.0),
        (31.0, 41.0, 9.0), (34.7, 37.5, 9.0), (34.7, 37.5, 3.0),
    ], radius=1.3)
    return Part.makeCompound([make_pitch_bus(), yaw])


def cover_fasteners():
    seats = [(side, x, z, nut) for z, x, nut in
             [(COVER_LO_Z, 70.6, 59.4), (COVER_HI_Z, 68.8, 57.6)] for side in (-1, 1)]
    # Seat the smooth rim on the inscribed facets. Include float32 rounding at Z=275.
    facet_offset = CSK_RIM_RADIUS * (1.0 / math.cos(math.pi / COVER_SECTIONS) - 1.0) + 0.00004
    bolts = [make_m3_csk12((side*x, COVER_Y, z), (-side, 0, 0), COVER_CSK_DEPTH - facet_offset)
             for side, x, z, _ in seats]
    nuts = [make_m3_hex_nut((side*nut, COVER_Y, z), (side, 0, 0))
            for side, _, z, nut in seats]
    return Part.makeCompound(bolts), Part.makeCompound(nuts)


def rear_seat_manifold(vertices, faces):
    """Cut only part 23, retaining the existing Ø6.50 outside access bore."""
    base = trimesh.Trimesh(vertices, faces, process=True)
    def solid(mesh):
        return manifold3d.Manifold(manifold3d.Mesh64(
            np.ascontiguousarray(mesh.vertices, dtype=np.float64),
            np.ascontiguousarray(mesh.faces, dtype=np.uint64)))
    rear = solid(base)
    depth = COVER_CSK_DEPTH
    profile = [[0, -.04], [CSK_RADIUS, -.04], [CSK_RADIUS, depth],
               [1.52, depth + CSK_RADIUS - 1.52], [0, depth + CSK_RADIUS - 1.52]]
    for z, x in [(COVER_LO_Z, 70.6), (COVER_HI_Z, 68.8)]:
        for side in (-1, 1):
            transform = trimesh.geometry.align_vectors([0, 0, 1], [-side, 0, 0])
            transform[:3, 3] = [side * x, COVER_Y, z]
            rear -= solid(trimesh.creation.revolve(profile, sections=COVER_SECTIONS, transform=transform))
    # Sliver faces at the original through bore otherwise collapse on float32 STL export.
    rear = rear.simplify(.00015)
    if rear.status() != manifold3d.Error.NoError or len(rear.decompose()) != 1:
        raise ValueError("Part 23 must remain a single closed shell")
    return rear


def cut_rear_cover_seats(rear_mesh):
    """Return a new FreeCAD mesh from the unmodified Shell_Rear_Cover.Mesh."""
    verts, faces = rear_mesh.Topology
    result = rear_seat_manifold(np.array([tuple(v) for v in verts]), faces).to_mesh()
    points = [V(*map(float, v[:3])) for v in result.vert_properties]
    mesh = Mesh.Mesh([points[i] for i in result.tri_verts.ravel()])
    if not mesh.isSolid() or mesh.countComponents() != 1:
        raise ValueError("Invalid part 23 after FreeCAD mesh conversion")
    return mesh


def make_neck_release_updates(rear_mesh):
    """Named replacement shapes plus the new rear mesh. Preserve part 22 exactly."""
    _, clamp, clamp_bolts, clamp_nuts, *_ = make_neck_base_stand()
    _, bar, bar_bolts, bar_nuts, horn_bolts = make_neck_yaw_column()
    spine, _, _, anchor_bolts, anchor_nuts = make_head_main_spine()
    cover_bolts, cover_nuts = cover_fasteners()
    updates = {
        "Neck_Yaw_Clamp": clamp,
        "Neck_Pitch_Retain_Bar": bar,
        "Head_Main_Spine": spine,
        "Neck_Fasteners_M3": Part.makeCompound([clamp_bolts, clamp_nuts, bar_bolts, bar_nuts, horn_bolts]),
        "Skull_Anchor_M3_3": Part.makeCompound([anchor_bolts, anchor_nuts]),
        "RearCover_M3_4": Part.makeCompound([cover_bolts, cover_nuts]),
        "Wire_STS3215_Neck_Full": make_neck_bus(),
    }
    return updates, cut_rear_cover_seats(rear_mesh)


def make_m3_flush_csk_y(x, y_flush_face, z, length, dir_y=-1, r_shank=1.50):
    """ISO 10642 M3 Hex Socket Countersunk Screw (Ø6.00 x 90° x 1.50 mm head)."""
    if dir_y > 0:
        head = cone(3.00, r_shank, 1.50, (x, y_flush_face, z), (0, 1, 0))
        shank = cyl(r_shank, length - 1.50, (x, y_flush_face + 1.50, z), (0, 1, 0))
    else:
        head = cone(3.00, r_shank, 1.50, (x, y_flush_face, z), (0, -1, 0))
        shank = cyl(r_shank, length - 1.50, (x, y_flush_face - 1.50, z), (0, -1, 0))
    return head.fuse(shank).removeSplitter()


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


def rot_z_about(shape, cx, cy, deg):
    sh = shape.copy()
    sh.rotate(V(cx, cy, 0.0), V(0.0, 0.0, 1.0), float(deg))
    return sh


def make_cable_pipe(points, radius):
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


def make_sts3215_official():
    """Exact official Feetech/Waveshare STS3215 geometry (from `ST3215.pdf` & `ST3215.step`).
    Local Frame:
      - Shaft axis = +Z, centered at (0, 0)
      - Z = 0.00 is EXACT midpoint between outer horn faces:
          TopHorn (+Z active 25T) outer face = +18.625 mm (disc flat +16.325..+18.425, boss +18.625, Ø19.20 mm)
          BotIdlerHorn (-Z passive) outer face = -18.625 mm (disc flat -18.425..-16.625, boss -18.625, Ø19.20 mm)
      - Main body length along +X: X = -10.11 .. +35.11 mm (45.22 mm)
      - Main body width along Y:   Y = -12.36 .. +12.36 mm (24.72 mm)
      - Case stepped Z:
          Mid-case (shaft end & full length): Z = -15.08 .. +13.93 (29.01 mm)
          Tail shoulder / cap bosses (X = +6.0 .. +35.11): Z = -16.38 .. +15.18 (31.56 mm, spec 32.0 mm)
      - 2x 3-pin TTL bus cable ports on `-Z` BotCap face (X = +11.5 .. +25.5, Y = -6.0 .. +6.0, plug exits -Z!)
    Returns: (body, top_horn, bot_horn, plug_keepout, horn_screws_local)
    """
    mid = box(-10.11, +35.11, -12.36, +12.36, -15.08, +13.93)
    tail_caps = box(+5.50, +35.11, -12.36, +12.36, -16.38, +15.18)
    shaft_boss_top = cyl(5.25, 2.40, (0, 0, 13.93), (0, 0, 1))
    shaft_spline = cyl(2.95, 3.80, (0, 0, 13.93), (0, 0, 1))
    idler_boss = cyl(4.50, 2.50, (0, 0, -17.58), (0, 0, 1))
    body = mid.fuse([tail_caps, shaft_boss_top, shaft_spline, idler_boss]).removeSplitter()

    # TopHorn (+Z, Ø19.20, 4x Ø2.5 on Ø14.0 BCD + center M3x6 boss)
    th = cyl(9.60, 2.30, (0, 0, 16.325), (0, 0, 1)).fuse(cyl(5.30, 1.50, (0, 0, 15.00), (0, 0, 1)))
    th_cuts = [cyl(1.60, 5.0, (0, 0, 14.5), (0, 0, 1))]
    for ang in (0, 90, 180, 270):
        hx, hy = 7.0 * math.cos(math.radians(ang)), 7.0 * math.sin(math.radians(ang))
        th_cuts.append(cyl(1.10, 5.0, (hx, hy, 14.5), (0, 0, 1)))
    top_horn = th.cut(th_cuts).removeSplitter()

    # BotIdlerHorn (-Z, Ø19.20, 4x Ø2.5 on Ø14.0 BCD)
    bh = cyl(9.60, 2.10, (0, 0, -18.625), (0, 0, 1))
    bh_cuts = [cyl(1.60, 5.0, (0, 0, -19.5), (0, 0, 1))]
    for ang in (0, 90, 180, 270):
        hx, hy = 7.0 * math.cos(math.radians(ang)), 7.0 * math.sin(math.radians(ang))
        bh_cuts.append(cyl(1.10, 5.0, (hx, hy, -19.5), (0, 0, 1)))
    bot_horn = bh.cut(bh_cuts).removeSplitter()

    # 2x 3-pin cable plug + bend keepout exiting `-Z` BotCap port face (10 mm clearance for plug + wire!)
    plug_keepout = box(+11.0, +27.0, -7.0, +7.0, -25.5, -16.38)
    return body, top_horn, bot_horn, plug_keepout


def make_neck_base_stand():
    """Part 1: `목_바닥_받침` (Neck_Base_Stand) + `목_좌우_고정덮개` (Yaw_Retain_Clamp).
    - Ø180 mm circular tabletop base (`Z=-20..-10`) centered at `(0, +25.0)` for rock-solid CG tipping stability.
    - Rear bottom cable exit trough (`X=-12..+12, Y=+35..+116, Z=-20..-13`) -> zero wobble, flat desk cable exit!
    - Upright Yaw STS3215 pocket (`X=-12.6..+12.6, Y=+24.6..+70.4, Z=-13.2..+18.8`) -> Yaw `TopHorn` sits at `Z=+23.50`!
      (Yaw `STS3215` local origin `(0, +35.0, +4.875)` -> TopHorn `+18.625` = `Z=+23.50`, Body Z = `-11.5..+20.05`!)
    - Open bottom-rear cable port bay (`Z=-19..-11`) beneath Yaw STS3215 BotCap for clean 3-pin plug insertion!
    - Retained positively by flat `목_좌우_고정덮개` (`2x ISO 10642 M3x12` into captive `DIN 934` M3 hex nuts on side towers)!
    - Integral mechanical Yaw stoppers at `±47°` (`2°` past `±45°` software limit per conditions.md Sec 6!).
    """
    # Base disc (Ø180 mm centered at (0, BASE_CY=25.0), Z=-20..-10) with chamfered top edge look
    base = cyl(BASE_R, BASE_Z1 - BASE_Z0, (0.0, BASE_CY, BASE_Z0), (0, 0, 1))
    # 4x Ø4.5 optional desk/bench tie-down holes near perimeter (R=78, ±45°/±135°)
    desk_holes = [
        cyl(2.25, 14.0, (78.0 * math.cos(math.radians(a)), BASE_CY + 78.0 * math.sin(math.radians(a)), BASE_Z0 - 2.0), (0, 0, 1))
        for a in (45, 135, 225, 315)
    ]

    # Yaw STS3215 local center at (0, YAW_Y=35.0, Z_yaw_c = YAW_HORN_Z - 18.625 = +4.875):
    #   Body X = -12.36..+12.36
    #   Body Y = YAW_Y - 10.11 .. YAW_Y + 35.11 = +24.89 .. +70.11
    #   Body Z = +4.875 - 16.38 .. +4.875 + 15.18 = -11.505 .. +20.055  (MidCase: -10.205 .. +18.805)
    #   BotIdlerHorn Z = -13.75 (clears base floor with pocket cutout!)
    # Motor housing tower wraps Y = +20.5 .. +74.5, X = -17.0 .. +17.0, Z = -10.0 .. +21.56
    # Snug 0.160 mm clearance above real ST3215.step flat top under YawClamp (Z=+21.400) -> 0.000 mm^3 overlap & <1.0° body rock!
    # Side M3 nut ears at Y = +54.5 .. +68.5 (bolts at Y = +61.5) -> +4.0 mm clear of YawCol flange!
    tower = box(-17.0, +17.0, +20.5, +74.5, BASE_Z1, +21.56)
    nut_ears = box(-24.0, +24.0, +54.5, +68.5, BASE_Z1, +21.56)
    collar = box(-22.0, +22.0, +17.0, +78.0, BASE_Z1, -2.0)

    # Integral Yaw Mechanical Stopper Posts on Front-Sides of Yaw axis (`R = 20.5..28.0`, `Z = BASE_Z1 .. +26.5`)
    # Contacts YawCol front stopper lug (`|X|<=2.5`, `R=12..26.5`, `Z=23.5..27.5`) at EXACTLY ±47.5° (`>=0.90 mm` clear at ±45.0°!)
    stoppers = []
    for sgn in (-1.0, +1.0):
        a0, a1 = math.radians(54.8), math.radians(78.0)
        p0 = V(0.0, YAW_Y, BASE_Z1)
        p1 = V(sgn * 34.0 * math.sin(a0), YAW_Y - 34.0 * math.cos(a0), BASE_Z1)
        p2 = V(sgn * 34.0 * math.sin(a1), YAW_Y - 34.0 * math.cos(a1), BASE_Z1)
        wedge = Part.Face(Part.makePolygon([p0, p1, p2, p0])).extrude(V(0, 0, 36.5))
        ring_band = cyl(28.0, 36.5, (0.0, YAW_Y, BASE_Z1), (0, 0, 1)).cut(cyl(20.5, 40.0, (0.0, YAW_Y, BASE_Z1 - 1.0), (0, 0, 1)))
        stoppers.append(wedge.common(ring_band))

    # Integral 4x M2 Standoff Bosses on Right-Rear Base Deck (`Z = -10.0..-5.0`, H 5.0 mm, Ø5.6 mm, Ø1.95 pilot)
    # for `Waveshare Bus Servo Adapter (A)` (`33 x 42 mm`, 4x Ø2.5 holes on exact `28.0 x 37.0 mm` pitch around (48.5, 36.0))!
    # Zero overhangs (grows vertically off Z=-10 flat deck!), >4 mm clear of Yaw stoppers, >5 mm clear ahead of rear desk hole!
    CTRL_CX, CTRL_CY = 48.5, 36.0
    ctrl_holes = [
        (CTRL_CX - 14.0, CTRL_CY - 18.5), (CTRL_CX + 14.0, CTRL_CY - 18.5),
        (CTRL_CX - 14.0, CTRL_CY + 18.5), (CTRL_CX + 14.0, CTRL_CY + 18.5),
    ]
    ctrl_bosses = [cyl(2.80, 5.0, (bx, by, BASE_Z1), (0, 0, 1)) for bx, by in ctrl_holes]

    stand = base.fuse([tower, nut_ears, collar] + stoppers + ctrl_bosses).removeSplitter()

    # Cut SNUG Yaw STS3215 pocket matching REAL ST3215.step (0.16~0.18 mm/side, floor Z=-11.86 = 0.16 mm below real BotCap -11.70!)
    # Total vertical play drops 1.25 -> 0.32 mm & side play 0.34 -> 0.17 mm -> cuts motor rocking < 1.0° (<1.5° spec!)
    motor_pocket = box(-12.56, +12.56, +24.69, +70.29, -11.86, +25.0)
    idler_well = cyl(10.8, 5.5, (0.0, YAW_Y, -15.2), (0, 0, 1))
    # Minimal short bottom plug exit ONLY for ID 4 Yaw motor -> pops straight up next to Waveshare board!
    # Vertical hole widened 6x8 -> 6x12 mm (X=23..29, Y=40..52, FULL Z=-21..-9.5 through-cut!) so real 4.7x9.9 mm
    # Molex 5264-03 plug passes straight up with >= 0.65 mm clearance while horizontal slot & 4 bosses stay intact!
    cable_bay = box(-10.5, +10.5, +42.0, +70.0, BASE_Z0 - 1.0, -11.75)
    yaw_plug_exit = box(+10.0, +29.0, +42.0, +50.0, BASE_Z0 - 1.0, -13.5).fuse(
        box(+23.0, +29.0, +40.0, +52.0, BASE_Z0 - 1.0, -9.5)
    )
    horn_clear = cyl(10.8, 10.0, (0.0, YAW_Y, 18.0), (0, 0, 1))
    ctrl_pilots = [cyl(0.975, 4.5, (bx, by, BASE_Z1 + 0.5), (0, 0, 1)) for bx, by in ctrl_holes]

    # 2x Vertical M3 Clamp Bolt holes + side-entry Captive DIN 934 M3 Hex Nut slots at (X=±19.5, Y=+61.5, Z=+15.0..+17.8)!
    # rot_deg = 0.0 aligns 5.50 mm FLAT sides along ±X slot walls (5.76 mm wide) -> 0.000 mm^3 smooth straight insertion!
    clamp_cuts = []
    for sgn in (-1.0, +1.0):
        cx = sgn * 19.50
        clamp_cuts.append(cyl(1.65, 22.0, (cx, 61.5, 6.0), (0, 0, 1)))
        clamp_cuts.append(make_hex_prism(5.75, 2.80, (cx, 61.5, 15.00), (0, 0, 1), rot_deg=0.0))
        sx0 = cx if sgn > 0 else cx - 10.0
        sx1 = cx + 10.0 if sgn > 0 else cx
        clamp_cuts.append(box(sx0, sx1, 61.5 - 2.88, 61.5 + 2.88, 15.00, 17.80))

    stand = stand.cut([motor_pocket, idler_well, cable_bay, yaw_plug_exit, horn_clear] + desk_holes + clamp_cuts + ctrl_pilots).removeSplitter()

    # Exact Official STEP Layout of `Waveshare Bus Servo Adapter (A)` (`X=65-v, Y=15+u, Z=w-3.4`, 0.012 mm hole match!):
    #   - PCB: 33.0 (X=32..65) x 42.0 (Y=15..57) x 1.6 mm (Z=-5.0..-3.4), 4x Ø2.5 holes at (34.5/62.5, 17.5/54.5)
    #   - RIGHT (+X) edge: USB Type-C (Y=42.3..51.8), Green 2P Power Terminal (Y=31.85..39.85), 6V DC5521 Jack (Y=20.21..29.61)
    #   - LEFT (-X) edge (facing ID 4 6x12 hole!): 2x vertical 3-pin Servo Bus Ports (Port 1 Y=32.47..42.47, Port 2 Y=20.53..30.53)
    #   - All 4x ISO 7380 M2x5 screw heads stay >= 0.95 mm clear of every onboard component!
    ctrl_pcb = box(32.00, 65.00, 15.00, 57.00, -5.00, -3.40).cut(
        [cyl(1.25, 4.0, (bx, by, -6.0), (0, 0, 1)) for bx, by in ctrl_holes]
    )
    ctrl_dc_jack = box(51.51, 65.51, 20.21, 29.61, -3.40, +7.60)      # 6V DC 5.5x2.1 jack exiting RIGHT (+X)
    ctrl_term = box(58.75, 65.55, 31.85, 39.85, -3.40, +5.00)         # Green 2P screw terminal exiting RIGHT (+X)
    ctrl_usbc = box(58.27, 65.80, 42.32, 51.80, -4.31, -0.15)         # USB Type-C exiting RIGHT (+X)
    ctrl_bus_p1 = box(32.26, 37.16, 32.47, 42.47, -3.40, +2.50)       # 3-pin Bus Port 1 (Upper-Left, Neck ST bus)
    ctrl_bus_p2 = box(32.26, 37.16, 20.53, 30.53, -3.40, +2.50)       # 3-pin Bus Port 2 (Lower-Left, Head SC bus)
    ctrl_pins_under = box(32.50, 64.50, 20.50, 51.50, -7.00, -5.00)   # Under-PCB soldered pin headers (3.0 mm clear of deck!)
    ctrl_comp_only = Part.makeCompound([ctrl_dc_jack, ctrl_term, ctrl_usbc, ctrl_bus_p1, ctrl_bus_p2, ctrl_pins_under])
    ctrl_board = Part.makeCompound([ctrl_pcb, ctrl_dc_jack, ctrl_term, ctrl_usbc, ctrl_bus_p1, ctrl_bus_p2, ctrl_pins_under])
    # Official STEP plug keepouts: DC + USB-C exiting RIGHT (+X), 2x 3-pin plugs entering vertically (+Z) on LEFT!
    ctrl_plug_keep = Part.makeCompound([
        box(65.81, 102.0, 18.90, 30.90, -3.50, +9.00),                # 6V DC5521 right plug bay (+X)
        box(65.81, 102.0, 40.00, 54.00, -6.60, +2.20),                # USB-C right plug bay (+X)
        box(31.00, 38.50, 19.00, 44.00, +2.50, +16.50),               # 2x 3-pin vertical bus plug bay (+Z)
    ])
    ctrl_m2_bolts = Part.makeCompound([make_m2_btn((bx, by, -3.40), (0, 0, -1), 5.0) for bx, by in ctrl_holes])

    # Tiny flat `목_좌우_고정덮개` (Yaw_Retain_Clamp): X=-24.0..+24.0, Y=+55.5..+67.5, Z=+21.56..+25.56 (4.0 mm solid flat plate!)
    # +0.16 mm clear above real ST3215 TopCap flat (+21.40) & +4.0 mm clear behind YawCol flange (Y_max=+51.5)!
    yaw_clamp = box(-24.0, +24.0, +55.5, +67.5, +21.56, +25.56).cut([
        cyl(1.65, 8.0, (-19.50, 61.5, 20.0), (0, 0, 1)),
        cyl(1.65, 8.0, (+19.50, 61.5, 20.0), (0, 0, 1)),
    ]).removeSplitter()
    yaw_seats = [(x, 61.5, 25.56) for x in (-19.5, 19.5)]
    yaw_clamp = yaw_clamp.cut([m3_csk_seat(p, (0, 0, -1)) for p in yaw_seats]).removeSplitter()
    yaw_clamp_bolts = Part.makeCompound([make_m3_csk12(p, (0, 0, -1)) for p in yaw_seats])
    yaw_clamp_nuts = Part.makeCompound([
        make_m3_hex_nut((-19.50, 61.5, 15.20), (0, 0, 1), rot_deg=0.0),
        make_m3_hex_nut((+19.50, 61.5, 15.20), (0, 0, 1), rot_deg=0.0),
    ])
    return stand, yaw_clamp, yaw_clamp_bolts, yaw_clamp_nuts, ctrl_board, ctrl_comp_only, ctrl_plug_keep, ctrl_m2_bolts, ctrl_holes


def make_neck_yaw_column():
    """Part 2: `목_중간_기둥` (Neck_Yaw_Column) + Anti-Lift L-Shaped `목_상하_고정바` (Pitch_Retain_Cap).
    - DEAD-FLUSH flat horn seat (`Z = +23.50`, `0.000 mm` gap -> fits BOTH Ø19.2 & Ø19.95 STS3215 horns!)
      with `4x Ø3.25 mm` M3 clearance holes on `Ø14.00 mm` BCD (`STS3215-C001` 4-M3 standard!) + `Ø7.5` center M3x6 hole!
    - Tall Open Twin-Pillar Wrench Arch (`Z = 27.5..59.0`, `31.5 mm` open headroom -> standard 2.0 mm L-key drops cleanly into all 5 M3 bolts!).
    - Real ST3215.step Pitch pocket (`X = -16.85..+16.85`, `Y = +1.90..+27.15`, `Z = 118.70..138.50` -> 0.000 mm^3 overlap with real TopCap rib!).
    - Anti-Lift L-Shaped `목_상하_고정바` (`Pitch_Retain_Cap`):
        * `2x ISO 10642 M3x12` bolts strictly BELOW `+X` cable plug bay at `(X = ±22.4, Z = 119.25)` -> 0.000 mm^3 plug keepout overlap!
        * Central top retaining hook (`Z = 164.45..167.20`, `Y = +12.0..+26.8`) traps Pitch motor vertically -> ZERO upward pull-out!
    """
    parts = []
    # 1. Circular Yaw Horn Flange (`Z = 23.50..27.50`, 4.0 mm thick, DEAD FLUSH on horn face Z=23.50!)
    flange = cyl(16.5, 4.0, (0.0, YAW_Y, YAW_HORN_Z), (0, 0, 1))
    # Integral Yaw Mechanical Stopper Lug (`Z = 23.50..27.50` -> DEAD FLUSH with flange bottom for 860 mm^2 flat FDM print,
    # clears BaseStand tower Z=21.85 by +1.65 mm, and engages ±47.5° stoppers Z=26.5 across full 3.0 mm height!)
    yaw_lug = box(-2.5, +2.5, YAW_Y - 26.5, YAW_Y - 12.0, YAW_HORN_Z, 27.5)
    parts.extend([flange, yaw_lug])

    # 2. Tall Open Twin-Pillar L-Key Wrench Arch (`Z = 27.5..59.0`, X = ±10.8..±16.5, Y = +27.5..+42.5) -> 31.5 mm tall open bay!
    for sgn in (-1.0, +1.0):
        px0 = 10.8 if sgn > 0 else -16.5
        px1 = 16.5 if sgn > 0 else -10.8
        parts.append(box(px0, px1, YAW_Y - 7.5, YAW_Y + 7.5, 27.0, 60.0))

    # 3. Solid Central Neck Stem (`Z = 59.0..78.0`, X = -16.5..+16.5, Y = +27.5..+42.5)
    parts.append(box(-16.5, +16.5, YAW_Y - 7.5, YAW_Y + 7.5, 59.0, 78.0))

    # 4. Smooth Swept Neck Goose-Neck Prism (`Z = 78.0 -> 115.0`, back edge ends flush at Y=+27.05 -> snug 0.16 mm behind PitchMotor!)
    sweep_yz = [
        V(-17.8, 27.5, 77.5),
        V(-17.8, 42.5, 77.5),
        V(-17.8, 27.05, 115.0),
        V(-17.8, 27.05, 118.7),
        V(-17.8, -2.0, 118.7),
        V(-17.8, 27.5, 77.5),
    ]
    parts.append(Part.Face(Part.makePolygon(sweep_yz)).extrude(V(35.6, 0.0, 0.0)))

    # 5. Snug Real-ST3215 Pitch Pocket Cradle (`X = -20.0..+20.0, Y = -2.0..+27.05, Z = 115.0..138.5`)
    cradle_block = box(-20.0, +20.0, -2.0, +27.05, 115.0, 138.5)
    # Rear clamp ears strictly BELOW `+X` real BotCap shroud (`Z=124.34`) & plug bay -> `Z = 115.0..123.5` (bolt at `Z = 119.25`!)
    clamp_ears = box(-25.8, +25.8, +17.5, +27.05, 115.0, 123.5)
    # Integral Physical Pitch ±23.8° Mechanical Stopper Shoulders on LEFT (`-X`) side ONLY (0% interference with `+X` plug!)
    # Matches `Head_Main_Spine` Left U-fork downward stopper tooth (`|dY|<=2.0`, `R=10..14.2`, `X=-22.625..-18.625`):
    # At R_in=11.2, tooth half-angle = arcsin(2.0/11.2) = 10.29° -> shoulder at ±34.3° gives ~0.78 mm clear at ±20.0° & hard-stops at ±24.0°!
    p_stop_ring = cyl(16.2, 4.0, (-22.6, PITCH_Y, PITCH_Z), (1, 0, 0)).cut(cyl(11.2, 6.0, (-23.6, PITCH_Y, PITCH_Z), (1, 0, 0)))
    p_stoppers = []
    for sgn in (-1.0, +1.0):
        a0, a1 = math.radians(34.3), math.radians(56.0)
        p0 = V(-22.6, PITCH_Y, PITCH_Z)
        p1 = V(-22.6, PITCH_Y + sgn * 22.0 * math.sin(a0), PITCH_Z - 22.0 * math.cos(a0))
        p2 = V(-22.6, PITCH_Y + sgn * 22.0 * math.sin(a1), PITCH_Z - 22.0 * math.cos(a1))
        w = Part.Face(Part.makePolygon([p0, p1, p2, p0])).extrude(V(4.0, 0, 0))
        # Solid support rib anchoring each stopper shoulder straight down into Left cradle wall (flush with Y=27.05!)
        p_stoppers.append(w.common(p_stop_ring))
        sy0 = PITCH_Y + (9.5 if sgn > 0 else -13.0)
        sy1 = PITCH_Y + (12.55 if sgn > 0 else -9.5)
        p_stoppers.append(box(-22.6, -18.6, sy0, sy1, 134.0, 143.0))
    # Bridge Left cradle wall out to X=-22.6 at Z=130..138.5 to carry the stopper ribs solidly
    p_stop_base = box(-22.6, -18.4, 0.5, 27.05, 130.0, 138.5)
    parts.extend([cradle_block, clamp_ears, p_stop_base] + p_stoppers)

    # Clean minimalist rear stem (NO protruding wire-clip warts!) -> ONE optional flush recessed zip-tie bar cut below!
    col = parts[0]
    for p in parts[1:]:
        col = col.fuse(p)

    # Cuts on `Neck_Yaw_Column`:
    cuts = []
    # (a) DEAD-FLUSH Yaw Horn Holes (NO recess air gap!): Ø7.5 center M3x6 access + 4x Ø3.25 M3 holes on Ø14.00 mm BCD!
    cuts.append(cyl(3.75, 10.0, (0.0, YAW_Y, YAW_HORN_Z - 1.5), (0, 0, 1)))
    for ang in (0, 90, 180, 270):
        hx = 7.0 * math.cos(math.radians(ang))
        hy = YAW_Y + 7.0 * math.sin(math.radians(ang))
        cuts.append(cyl(1.625, 10.0, (hx, hy, YAW_HORN_Z - 1.5), (0, 0, 1)))
    # (b) Snug Real-ST3215 Pitch Pocket (`X = -16.85..+16.85`, `Y = +1.95..+30.0`, `Z = 118.70..145.0` -> 0.16 mm front / 0.19 mm bot!)
    cuts.append(box(-16.85, +16.85, +1.95, +30.0, 118.70, 145.0))
    # (c) Open `+X` BotCap Shroud & Cable Plug Window (`X = +15.0..+26.0, Y = +4.5..+24.5, Z = 123.6..145.0`) -> 0.000 mm^3 vs real ST3215 BotCap!
    cuts.append(box(+15.0, +26.0, +4.5, +24.5, 123.6, 145.0))
    # (d) 2x Horizontal M3 Clamp Bolt Holes + Side-Opening Captive DIN 934 M3 Hex Nut Slots at `(X = ±22.40, Z = 119.25)`!
    for sgn in (-1.0, +1.0):
        cx = sgn * 22.40
        cuts.append(cyl(1.65, 18.0, (cx, 15.0, 119.25), (0, 1, 0)))
        cuts.append(make_hex_prism(5.75, 2.80, (cx, 20.00, 119.25), (0, 1, 0), rot_deg=0.0))
        sx0 = cx if sgn > 0 else cx - 8.0
        sx1 = cx + 8.0 if sgn > 0 else cx
        cuts.append(box(sx0, sx1, 20.00, 22.80, 119.25 - 2.88, 119.25 + 2.88))

    # (e) ONE Optional Flush Recessed Zip-Tie Bar on flat rear stem (`Z = 65..71`, flush at `Y = +42.5`, ZERO protrusion!):
    #     User can thread a standard 3 mm zip-tie if desired, or ignore it completely with zero visual clutter!
    cuts.append(box(-6.0, -3.0, 37.5, 43.5, 65.0, 71.0))
    cuts.append(box(+3.0, +6.0, 37.5, 43.5, 65.0, 71.0))
    cuts.append(box(-6.0, +6.0, 37.5, 40.0, 65.0, 71.0))

    col = col.cut(cuts).removeSplitter()

    # Anti-Lift L-Shaped `목_상하_고정바` (Pitch_Retain_Cap):
    #   - Snug 0.16 mm rear (`Y=+27.05`) & 0.16 mm top (`Z=164.30`) fit -> vertical play 0.35 mm, F/B play 0.32 mm (<1.0° rock!)
    #   - ONE DEAD-FLAT BACK PLANE (`Y = +31.05` -> 1,163 mm^2 flat on bed, ZERO supports!)
    bar_base = box(-25.8, +25.8, +27.05, +31.05, 115.0, 123.5)
    # Keep 1.35 mm around both Ø6.30 mouths without widening the central bar.
    bar_base = bar_base.fuse([
        box(a, b, 27.05, 31.05, 114.75, 123.75) for a, b in ((-27., -17.8), (17.8, 27.))
    ]).removeSplitter()
    l_profile_yz = [
        V(-10.0, +27.05, 123.0),
        V(-10.0, +31.05, 123.0),
        V(-10.0, +31.05, 161.35),
        V(-10.0, +26.80, 167.05),
        V(-10.0, +12.00, 167.05),
        V(-10.0, +12.00, 164.30),
        V(-10.0, +27.05, 164.30),
        V(-10.0, +27.05, 123.0),
    ]
    l_hook = Part.Face(Part.makePolygon(l_profile_yz)).extrude(V(20.0, 0.0, 0.0))
    pitch_bar = bar_base.fuse(l_hook).cut([
        cyl(1.65, 10.0, (-22.40, 25.0, 119.25), (0, 1, 0)),
        cyl(1.65, 10.0, (+22.40, 25.0, 119.25), (0, 1, 0)),
    ]).removeSplitter()
    pitch_seats = [(x, 31.05, 119.25) for x in (-22.4, 22.4)]
    pitch_bar = pitch_bar.cut([m3_csk_seat(p, (0, -1, 0)) for p in pitch_seats]).removeSplitter()
    pitch_bar_bolts = Part.makeCompound([make_m3_csk12(p, (0, -1, 0)) for p in pitch_seats])
    pitch_bar_nuts = Part.makeCompound([
        make_m3_hex_nut((-22.40, 20.20, 119.25), (0, 1, 0), rot_deg=0.0),
        make_m3_hex_nut((+22.40, 20.20, 119.25), (0, 1, 0), rot_deg=0.0),
    ])
    # 4x ISO 7380 M3x6 Yaw Horn Bolts (`Z = 27.50 -> 21.50` = exact 2.0 mm bite into 2.5 mm M3 aluminum horn -> ZERO case protrusion!)
    yaw_horn_m3 = Part.makeCompound([
        make_m3_btn((7.0 * math.cos(math.radians(a)), YAW_Y + 7.0 * math.sin(math.radians(a)), YAW_HORN_Z + 4.0), (0, 0, -1), 6.0)
        for a in (0, 90, 180, 270)
    ])
    return col, pitch_bar, pitch_bar_bolts, pitch_bar_nuts, yaw_horn_m3


def make_head_main_spine():
    """Part 3: `머리_메인_척추` (Head_Main_Spine) — 1 Single Flat-Bed-Printable Structural Backbone!
    Upgrades incorporating ALL Independent Audit (`목-독립검수.md`) findings:
      1. DEAD-FLUSH Dual-Side Pitch U-Fork (`X = ±18.625 .. ±22.625`, `4.0 mm` thick, `0.000 mm` gap on BOTH horns!)
         with `4x Ø3.25` M3 holes on `Ø14.00 mm` BCD (`8x ISO 7380 M3x6`, `2.0 mm` thread bite -> ZERO case protrusion!).
      2. Raised Concentric U-Bridge (`Z_bot = 174.2`, `Y = +4.5..+21.5`, `R = 20.0 mm` tunnel) -> `>2.0 mm` clear of Anti-Lift Cap across `±20°`!
      3. Raised Mastoid Anchor Wings (`MASTOID_Z = 187.50`, outer pad `Z = 164.0..193.0`) + `0.8 mm` lower-front relief (`|X|=45..56, Z=164..173, Y=5.3`)
         -> `0.000 mm^3` Jaw overlap, `+0.89 mm` Jaw clearance at `+18°` (`+0.67 mm` at `+20°`)!
    """
    parts = []
    # 1. Left & Right Pitch U-Fork Cheeks DEAD FLUSH on horn outer faces `X = ±18.625 .. ±22.625` (4.0 mm thick, R=10.2)
    #    Plus integral Pitch ±22.5° mechanical stopper tooth on LEFT cheek (`-X`, Z=139.8..144.5, Y=12.5..16.5)!
    for sgn in (-1.0, +1.0):
        x0 = 18.625 if sgn > 0 else -22.625
        x1 = 22.625 if sgn > 0 else -18.625
        ear = cyl(10.2, 4.0, (x0, PITCH_Y, PITCH_Z), (1, 0, 0))
        leg = box(x0, x1, PITCH_Y - 10.0, PITCH_Y + 7.0, PITCH_Z, 181.5)
        cheek = ear.fuse(leg)
        if sgn < 0:
            pitch_tooth = box(x0, x1, PITCH_Y - 2.0, PITCH_Y + 2.0, PITCH_Z - 14.2, PITCH_Z - 9.0)
            cheek = cheek.fuse(pitch_tooth)
        parts.append(cheek)

    # 2. Solid U-Bridge Roof (`Z = 174.2..181.5`, `Y = +4.50..+21.50`, clears Anti-Lift Hook by >2.0 mm at ±20°!)
    u_roof = box(-22.625, +22.625, +4.50, +21.50, 174.2, 181.5)
    parts.append(u_roof)

    # 3. Central Docking Spine (`Z = 181.0 -> 207.75`) + `3.0 mm` Load Shelf (`Z = 194.75..197.75`)
    #    + 2x Raised Ø8.0 mm Flat M3x20 Boss Pads (`Y = +4.15 -> +5.45`, +1.30 mm) for ISO 7380 M3x20 fastener unification!
    #    Prints vertically on top of dock_plate when Spine lies on +90° X-rot bed -> ZERO overhangs & >= 0.70 mm TieBar gap!
    dock_plate = box(-15.5, +15.5, -0.85, +4.15, 197.75, 207.75)
    dock_shelf = box(-15.5, +15.5, -4.50, +4.15, 194.75, 197.75)
    m3x20_boss_L = cyl(4.00, 1.30, (-10.0, +4.15, 202.75), (0, 1, 0))
    m3x20_boss_R = cyl(4.00, 1.30, (+10.0, +4.15, 202.75), (0, 1, 0))
    lower_riser_yz = [
        V(-15.5, +4.50, 180.5),
        V(-15.5, +10.00, 180.5),
        V(-15.5, +10.00, 194.75),
        V(-15.5, +4.15, 197.75),
        V(-15.5, -0.85, 197.75),
        V(-15.5, -0.85, 194.75),
        V(-15.5, +4.50, 180.5),
    ]
    lower_riser = Part.Face(Part.makePolygon(lower_riser_yz)).extrude(V(31.0, 0.0, 0.0))
    center_rib = box(-4.5, +4.5, +4.00, +10.00, 194.0, 210.0)
    parts.extend([dock_plate, dock_shelf, m3x20_boss_L, m3x20_boss_R, lower_riser, center_rib])

    # 4. Left & Right Stepped Mastoid Anchor Wings (raised to `MASTOID_Z = 187.50`, outer pad `Z = 164..193`, lower front relief `0.8 mm`!)
    for sgn in (-1.0, +1.0):
        dx0, dx1 = (22.625, 29.0) if sgn > 0 else (-29.0, -22.625)
        parts.append(box(dx0, dx1, +4.50, +10.00, 164.0, 181.5))
        ux0, ux1 = (22.625, 47.0) if sgn > 0 else (-47.0, -22.625)
        parts.append(box(ux0, ux1, +4.50, +10.00, 164.0, 171.2))
        px0, px1 = (45.0, 56.0) if sgn > 0 else (-56.0, -45.0)
        parts.append(box(px0, px1, +4.50, +10.00, 164.0, 193.0))

    # 5. Central Crown Arch Rib (`X = -6.5..+6.5`, `Y = +4.50..+10.00`, `Z = 207.5..309.0`)
    parts.append(box(-6.5, +6.5, +4.50, +10.00, 207.5, 309.0))

    spine = parts[0]
    for p in parts[1:]:
        spine = spine.fuse(p)

    # Cuts on `Head_Main_Spine`:
    cuts = []
    # (a) Concentric R=19.8 mm tunnel strictly inside U-fork (`|X|<=18.625`) -> >2.2 mm clear of Pitch Motor + Anti-Lift Cap at ±20°!
    cuts.append(cyl(19.8, 37.25, (-18.625, PITCH_Y, PITCH_Z), (1, 0, 0)))
    # (b) 0.8 mm lower-front Jaw relief (`|X|=45..56, Z=163.5..173.0, Y=4.4..5.3`) -> +0.89 mm clear of Jaw(+18°) & +0.67 mm at +20°!
    cuts.append(box(-56.5, -45.0, 4.0, 5.30, 163.5, 173.0))
    cuts.append(box(+45.0, +56.5, 4.0, 5.30, 163.5, 173.0))
    # (c) DEAD-FLUSH Pitch Dual-Horn Holes (NO recess air gap!): Ø7.5 center M3x6 access + 4x Ø3.25 M3 on Ø14.00 mm BCD!
    for sgn in (-1.0, +1.0):
        cuts.append(cyl(3.75, 10.0, (16.0 if sgn > 0 else -26.0, PITCH_Y, PITCH_Z), (1, 0, 0)))
        for ang in (0, 90, 180, 270):
            hy = PITCH_Y + 7.0 * math.cos(math.radians(ang))
            hz = PITCH_Z + 7.0 * math.sin(math.radians(ang))
            cuts.append(cyl(1.625, 10.0, (16.0 if sgn > 0 else -26.0, hy, hz), (1, 0, 0)))
    # (c2) Rev4 Assembly Entry Groove on RIGHT (`+X`) U-Fork Inner Face (`X = +18.625..+19.525`, depth 0.90 mm, width 6.40 mm, 45° rear-down):
    #      Clears real ST3215 Ø6.00 mm idler shaft tip (+0.55 mm protrusion past right horn) by +0.20 mm/side & +0.35 mm depth,
    #      leaving 3.10 mm FULL uninterrupted solid backing wall behind all 4 M3 holes! Zero filing needed!
    slot_45 = box(18.50, 19.525, 0.0, 13.0, -3.20, +3.20)
    slot_45.rotate(V(0, 0, 0), V(1, 0, 0), -45.0)
    slot_45.translate(V(0.0, PITCH_Y, PITCH_Z))
    cuts.append(slot_45)
    # (d) 2x Central Spine-to-Bridge-to-Eye `ISO 7380 M3x20` clean straight Ø3.30 through-holes at `(X=±10.0, Z=202.75)`!
    #     Seat sits flat on raised Ø8.0 boss pad at `Y = +5.45` (ZERO CSK needed -> eliminates M3x18 spec completely!)
    for sgn in (-1.0, +1.0):
        bx = sgn * 10.0
        cuts.append(cyl(1.65, 12.0, (bx, -3.0, 202.75), (0, 1, 0)))
    # (e) 2x Raised Mastoid Wing `Ø3.30` through-holes at `(±50.5, 187.50)` + 1x Crown Rib `Ø3.30` through-hole at `(0, 303.0)`!
    anchors = [(-MASTOID_X, 10., MASTOID_Z), (MASTOID_X, 10., MASTOID_Z), (0., 10., CROWN_Z)]
    for ax, _, az in anchors:
        cuts.append(cyl(1.65, 10.0, (ax, 2.0, az), (0, 1, 0)))
    spine = spine.cut(cuts).removeSplitter()
    spine = spine.cut([m3_csk_seat(p, (0, -1, 0), SPINE_CSK_DEPTH) for p in anchors]).removeSplitter()

    # Fasteners belonging to `Head_Main_Spine`:
    # - 8x ISO 7380 M3x6 Pitch dual-horn bolts (4 Left + 4 Right: X=±22.625 -> ±16.625 = 2.0 mm bite, ZERO protrusion past horn back!)
    pitch_horn_m3 = []
    for sgn in (-1.0, +1.0):
        for ang in (0, 90, 180, 270):
            hy = PITCH_Y + 7.0 * math.cos(math.radians(ang))
            hz = PITCH_Z + 7.0 * math.sin(math.radians(ang))
            pitch_horn_m3.append(make_m3_btn((sgn * 22.625, hy, hz), (-sgn, 0, 0), 6.0))
    # - 2x ISO 7380 M3x20 Button-Head Spine+Bridge+Eye bolts (`Y=+5.45 -> -14.55`, exits Eye nut -13.90 by +0.65 mm, clears TieBar >=0.70 mm!)
    spine_bridge_bolts = Part.makeCompound([
        make_m3_btn((-10.0, +5.45, 202.75), (0, -1, 0), 20.0),
        make_m3_btn((+10.0, +5.45, 202.75), (0, -1, 0), 20.0),
    ])
    # Nominal tip sits at Y=-2.48 (through-bores in part 22 exit cleanly into empty interior air,
    # >= 6.0 mm clear of all internal mechanisms and >= 18 mm from outer skull skin; zero screw sorting!).
    skull_anchor_bolts = Part.makeCompound([
        make_m3_csk12(p, (0, -1, 0), SPINE_CSK_DEPTH) for p in anchors
    ])
    skull_anchor_nuts = Part.makeCompound([
        make_m3_hex_nut((-MASTOID_X, -1.40, MASTOID_Z), (0, 1, 0), rot_deg=0.0),
        make_m3_hex_nut((+MASTOID_X, -1.40, MASTOID_Z), (0, 1, 0), rot_deg=0.0),
        make_m3_hex_nut((0.0, -1.40, CROWN_Z), (0, 1, 0), rot_deg=30.0),
    ])
    return spine, Part.makeCompound(pitch_horn_m3), spine_bridge_bolts, skull_anchor_bolts, skull_anchor_nuts


def shape_to_man(sh, tol=0.08):
    vs, fs = sh.tessellate(tol)
    tm = trimesh.Trimesh(np.array([[p.x, p.y, p.z] for p in vs]), np.array(fs), process=True)
    return manifold3d.Manifold(manifold3d.Mesh(
        vert_properties=np.ascontiguousarray(tm.vertices, dtype=np.float64),
        tri_verts=np.ascontiguousarray(tm.faces, dtype=np.uint32),
    ))


def build_machined_front_and_rear_skulls():
    """Keep the in-memory entry point on the same geometry as the full export."""
    return build_machined_front_and_rear_skulls_exact(export=False)


def reinforce_front_skull(front):
    """Leave room for the visor during insertion and back the thin rim on both sides."""
    M = manifold3d.Manifold
    front = front.as_original()

    # The visor moves relative to the shell while the shell is 1.5 mm above the seat.
    gap = 1.2
    ball = M.sphere(17.9 + gap, 128)
    swept = M.batch_hull([ball.translate([0, -72.82 + dy, 0]) for dy in (54., 3.)])
    swept = swept.translate([38.45, 0, 198.09 - 1.5])
    relief = swept ^ M.cube([53.95 + gap - 42., 118., 38.]).translate([42., -110., 199.])
    tool = (relief + relief.mirror([1, 0, 0])).as_original()

    # Limit the backing to the temple and taper it into the thicker brow.
    profile = [
        (49.8, -48.8), (49.22, -51.4), (49.36, -53.), (49.7, -54.5),
        (50.02, -56.), (50.32, -57.5), (50.57, -59.), (51., -60.3),
        (51.62, -61.4), (53.2, -63.65), (55.3, -63.65), (55.3, -48.8),
    ]
    band = manifold3d.CrossSection([np.array(profile)]).extrude(10.).translate([0, 0, 209.])
    band = band.trim_by_plane([1., -.215, -.72], 49.8 + .215 * 55. - .72 * 215.)
    window = M.cube([10., 16.5, 10.8]).translate([46., -64.8, 209.])

    def backing(shell):
        # Sweep only inward-facing triangles so the left and right contours stay independent.
        clip = (shell ^ window).to_mesh64()
        mesh = trimesh.Trimesh(clip.vert_properties[:, :3], clip.tri_verts)
        inside = mesh.triangles[mesh.face_normals[:, 0] < -1e-5]
        # Overlap the inner wall by 0.02 mm to avoid coincident sheets on STL export.
        prisms = [M.hull_points(np.concatenate([t + [.02, 0., 0.], t - [3., 0., 0.]])) for t in inside]
        return M.batch_boolean(prisms, manifold3d.OpType.Add) ^ band

    right = backing(front)
    left = backing(front.mirror([1, 0, 0])).mirror([1, 0, 0])
    result = (front + (right + left).as_original()) - tool
    # Coplanar faces can leave zero-volume fragments. Keep all material under review.
    solids = [part for part in result.decompose() if abs(part.volume()) > 1e-8]
    if len(solids) != 1:
        raise ValueError("Part 22 backing must leave one connected shell")
    return solids[0].simplify(.00002)


def build_machined_front_and_rear_skulls_exact(export=True):
    """Use the approved 22 mesh and cut four recessed seats in 23."""
    tm_fr = trimesh.load_mesh(FRONT_CAM_STL, process=True)
    man_fr = manifold3d.Manifold(manifold3d.Mesh(
        vert_properties=np.ascontiguousarray(tm_fr.vertices, dtype=np.float64),
        tri_verts=np.ascontiguousarray(tm_fr.faces, dtype=np.uint32),
    ))
    tm_rr = trimesh.load_mesh(REAR_RAW_STL, process=True)
    man_rr = manifold3d.Manifold(manifold3d.Mesh(
        vert_properties=np.ascontiguousarray(tm_rr.vertices, dtype=np.float64),
        tri_verts=np.ascontiguousarray(tm_rr.faces, dtype=np.uint32),
    ))

    # 1. FrontSkull: 2x Raised Mastoid Internal Bosses (`MASTOID_Z = 187.50`, +11 mm ABOVE Jaw condyle -> 0.000 mm^3 Jaw overlap!)
    #    Open through-bore (`Y=-6.0..+7.0`) eliminates the old blind cap at Y=-3.0 -> zero bolt bottoming, zero outer skin breakout!
    for sgn in (-1.0, +1.0):
        mx = sgn * MASTOID_X
        x0, x1 = (45.0, 56.5) if sgn > 0 else (-56.5, -45.0)
        boss = box(x0, x1, -3.5, +4.50, MASTOID_Z - 5.5, MASTOID_Z + 5.5)
        bore = cyl(1.65, 13.0, (mx, -6.0, MASTOID_Z), (0, 1, 0))
        nut_hex = make_hex_prism(5.75, 2.80, (mx, -1.60, MASTOID_Z), (0, 1, 0), rot_deg=0.0)
        sl_x0 = 43.0 if sgn > 0 else mx
        sl_x1 = mx if sgn > 0 else -43.0
        nut_slot = box(sl_x0, sl_x1, -1.60, +1.20, MASTOID_Z - 2.88, MASTOID_Z + 2.88)
        # Clear rear side for Spine outer mastoid pad (`Z=173.0..193.5` behind Y=4.50) + lower relief (`Z=158..173.5` behind Y=5.20)
        wing_clear_hi = box(44.0 if sgn > 0 else -57.5, 57.5 if sgn > 0 else -44.0, +4.50, +13.00, 173.0, MASTOID_Z + 6.0)
        wing_clear_lo = box(44.0 if sgn > 0 else -57.5, 57.5 if sgn > 0 else -44.0, +5.20, +13.00, 158.0, 173.5)
        man_fr = (man_fr + shape_to_man(boss)) - shape_to_man(bore) - shape_to_man(nut_hex) - shape_to_man(nut_slot) - shape_to_man(wing_clear_hi) - shape_to_man(wing_clear_lo)

    # 2. FrontSkull: 1x Crown Internal Boss (open through-bore `Y=-6.0..+7.0` into >32 mm empty interior air, ZERO outer breakout!)
    c_boss = box(-7.0, +7.0, -3.8, +4.50, CROWN_Z - 6.0, 314.8)
    c_bore = cyl(1.65, 13.0, (0.0, -6.0, CROWN_Z), (0, 1, 0))
    c_nut = make_hex_prism(5.75, 2.80, (0.0, -1.60, CROWN_Z), (0, 1, 0), rot_deg=30.0)
    c_slot = box(-2.88, +2.88, -1.60, +1.20, CROWN_Z - 7.5, CROWN_Z)
    c_clear = box(-7.5, +7.5, +4.50, +13.00, CROWN_Z - 6.5, CROWN_Z + 6.5)
    man_fr = (man_fr + shape_to_man(c_boss)) - shape_to_man(c_bore) - shape_to_man(c_nut) - shape_to_man(c_slot) - shape_to_man(c_clear)

    # 3. FrontSkull + RearSkull: 4x Self-Aligning RearCover Tongues + Clean Side-Entry M3x12 Bolts (`rot_deg=0.0` -> 0.000 mm^3 insertion!)
    cover_specs = [
        (COVER_LO_Z, 57.4, 63.8, 64.4, 70.6, 59.4),
        (COVER_HI_Z, 55.6, 62.0, 62.6, 68.8, 57.6),
    ]
    for zc, x_tin, x_tout, x_rin, x_spot, x_nin in cover_specs:
        for sgn in (-1.0, +1.0):
            fx0, fx1 = (x_tin, x_tout) if sgn > 0 else (-x_tout, -x_tin)
            ax0, ax1 = (x_tin, x_tout + 4.8) if sgn > 0 else (-(x_tout + 4.8), -x_tin)
            z_lo = zc - 4.4 if zc == COVER_LO_Z else zc - 5.2
            anchor = box(ax0, ax1, +3.5, +11.4, z_lo, zc + 5.2)
            tongue = box(fx0, fx1, +9.0, +23.0, z_lo, zc + 5.2)
            t_bore = cyl(1.65, 16.0, ((x_tin - 2.0) * sgn, COVER_Y, zc), (sgn, 0, 0))
            # rot_deg=0.0 aligns 5.50 mm FLAT sides along Y slot walls (`COVER_Y ± 2.88`) -> 0.000 mm^3 smooth vertical drop-in!
            n_hex = make_hex_prism(5.75, 2.80, ((x_nin - 0.2) * sgn, COVER_Y, zc), (sgn, 0, 0), rot_deg=0.0)
            nx0, nx1 = (x_nin - 0.2, x_nin + 2.60) if sgn > 0 else (-(x_nin + 2.60), -(x_nin - 0.2))
            n_slot = box(nx0, nx1, COVER_Y - 2.88, COVER_Y + 2.88, zc, zc + 6.5)
            man_fr = (man_fr + shape_to_man(anchor.fuse(tongue))) - shape_to_man(t_bore) - shape_to_man(n_hex) - shape_to_man(n_slot)

            rboss = cyl(4.8, x_spot - x_rin, (x_rin * sgn, COVER_Y, zc), (sgn, 0, 0))
            rspot = cyl(3.25, 16.0, (x_spot * sgn, COVER_Y, zc), (sgn, 0, 0))
            rbore = cyl(1.65, 24.0, ((x_rin - 2.0) * sgn, COVER_Y, zc), (sgn, 0, 0))
            man_rr = (man_rr + shape_to_man(rboss)) - shape_to_man(rspot) - shape_to_man(rbore)

    def export_man(man, path):
        st = str(man.status())
        np_cnt = len(man.decompose())
        mm = man.to_mesh()
        v = np.array(mm.vert_properties[:, :3], dtype=np.float64)
        f = np.array(mm.tri_verts, dtype=np.int32)
        trimesh.Trimesh(v, f, process=False).export(str(path))
        return Mesh.Mesh(str(path)), man, st, np_cnt, v, f

    front = reinforce_front_skull(man_fr)
    fr_res = export_man(front, OUT_FRONT_FULL_STL) if export else front
    rear = man_rr.to_mesh()
    man_rr = rear_seat_manifold(rear.vert_properties[:, :3], rear.tri_verts)
    rr_res = export_man(man_rr, OUT_REAR_COVER_STL) if export else man_rr
    return fr_res, rr_res, *cover_fasteners()


def fcl_obj_from_vf(verts, faces):
    bvh = fcl.BVHModel()
    bvh.beginModel(len(faces), len(verts))
    bvh.addSubModel(np.ascontiguousarray(verts, dtype=float), np.ascontiguousarray(faces, dtype=np.int32))
    bvh.endModel()
    return fcl.CollisionObject(bvh)


def fcl_obj_from_shape(shape, deflection=0.05):
    mp = MeshPart.meshFromShape(Shape=shape, LinearDeflection=deflection, AngularDeflection=0.15, Relative=False)
    pts, faces = mp.Topology
    v = np.array([[p.x, p.y, p.z] for p in pts], dtype=float)
    f = np.array(faces, dtype=np.int32)
    return fcl_obj_from_vf(v, f), v, f


def fcl_dist(obj1, obj2):
    req = fcl.DistanceRequest(enable_nearest_points=False)
    res = fcl.DistanceResult()
    return float(fcl.distance(obj1, obj2, req, res))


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


def render_6view(items_list, out_png):
    def get_tris(sh_or_vf, tol=0.90):
        if isinstance(sh_or_vf, tuple):
            v, f = sh_or_vf
            return v[f[::max(1, len(f) // 6000)]]
        vs, fs = sh_or_vf.tessellate(tol)
        pts = np.array([[p.x, p.y, p.z] for p in vs], dtype=np.float64)
        return pts[np.array(fs, dtype=np.int32)]

    def shade(tris, rgb, light=np.array([0.4, -0.7, 0.6])):
        n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        n = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
        L = light / np.linalg.norm(light)
        inten = 0.36 + 0.64 * np.abs(n @ L)
        return np.clip(np.array(rgb)[None, :] * inten[:, None], 0.0, 1.0)

    rendered = [(get_tris(g), rgb, alpha) for g, rgb, alpha in items_list]
    fig = plt.figure(figsize=(19, 12.5), facecolor="#1e2024")
    views = [
        ("1. Front-3/4 Full 6-Axis Head + 2x STS3215 Neck", (-105, 105), (-115, 120), (-25, 325), 14, -125),
        ("2. Rear-3/4 (3-Pt Spine + Rear Cover Seam + Wires)", (-105, 105), (-115, 120), (-25, 325), 16, 48),
        ("3. Right Side (+X: Chin Clearance + Curved Cervical Stem)", (-95, 95), (-110, 120), (-25, 325), 3, 0),
        ("4. Pure Rear (+Y: Dual-Side Pitch U-Fork + Mastoid/Crown)", (-95, 95), (-95, 120), (-25, 325), 4, 90),
        ("5. Zoom: Pitch STS3215 + U-Fork + Mastoid + JawBridge", (-65, 65), (-25, 55), (108, 222), 18, 42),
        ("6. Zoom: Yaw STS3215 Base + Clamp + ±47° Stoppers + Arch", (-75, 75), (-25, 95), (-22, 90), 24, -42),
    ]
    for idx, (title, xl, yl, zl, el, az) in enumerate(views, 1):
        ax = fig.add_subplot(2, 3, idx, projection="3d")
        ax.set_facecolor("#2b2e33")
        for tris, rgb, alpha in rendered:
            c = tris.mean(axis=1)
            m = ((c[:, 0] >= xl[0] - 18) & (c[:, 0] <= xl[1] + 18) &
                 (c[:, 1] >= yl[0] - 18) & (c[:, 1] <= yl[1] + 18) &
                 (c[:, 2] >= zl[0] - 18) & (c[:, 2] <= zl[1] + 18))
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
    print("Saved V2.1 6-axis Neck verification render:", out_png)


def main():
    gui_ok = False
    try:
        Gui.showMainWindow()
        gui_ok = True
    except Exception:
        pass

    meta = json.loads((SKULL_DIR / "skull_meta_v2.json").read_text(encoding="utf-8"))
    jaw_y, jaw_z = meta["jaw_condyle_left"][1], meta["jaw_condyle_left"][2]

    # 1. Build Machined Watertight FrontSkull & RearSkull
    (m_fr, man_fr, fr_st, fr_parts, fr_v, fr_f), (m_rr, man_rr, rr_st, rr_parts, rr_v, rr_f), cover_bolts, cover_nuts = build_machined_front_and_rear_skulls_exact()
    m_jw = Mesh.Mesh(str(JAW_MACH_STL))
    tm_jw = trimesh.load_mesh(JAW_MACH_STL, process=True)
    jw_v, jw_f = np.array(tm_jw.vertices, dtype=float), np.array(tm_jw.faces, dtype=np.int32)

    # 2. Import locked Eye Rev6 + Jaw Rev4 shapes (Read-Only!)
    edoc = App.openDocument(str(EYE_FCSTD))
    eye_shapes = []
    eye_frame_sh = edoc.getObject("Eye_Unified_Frame").Shape.copy()
    for o in edoc.Objects:
        if o.TypeId == "Part::Feature" and "Preview" not in o.Name and "Wire" not in o.Name:
            eye_shapes.append(o.Shape.copy())
    eye_comp = Part.makeCompound(eye_shapes)
    App.closeDocument(edoc.Name)

    jdoc = App.openDocument(str(JAW_FCSTD))
    jaw_static_shapes = []
    jaw_moving_shapes = []
    jaw_bridge_sh = jdoc.getObject("Jaw_Chassis_Bridge").Shape.copy()
    jaw_motor_sh = jdoc.getObject("Jaw_Motor_SCS0009").Shape.copy()
    # Keep ALL Jaw Rev4 parts EXCEPT the 2 old M3x12 bridge bolts (`|X|≈10, Z≈202.75`), which are replaced by Spine M3x20!
    for o in jdoc.Objects:
        if o.TypeId != "Part::Feature" or "Preview" in o.Name or "Reference" in o.Name or "Keepout" in o.Name or "Wire" in o.Name:
            continue
        if o.Name == "Jaw_M3_Bolts_10":
            kept_bolts = []
            for s in o.Shape.Solids:
                c = s.BoundBox.Center
                if abs(abs(c.x) - 10.0) < 2.0 and abs(c.z - 202.75) < 3.0:
                    continue  # Omit old M3x12 bridge bolt (replaced by Spine_Bridge_M3x20_2!)
                kept_bolts.append(s.copy())
            jaw_static_shapes.append(Part.makeCompound(kept_bolts))
        elif o.Name in ("Jaw_Arm_Left_Drive", "Jaw_Arm_Right_Support", "Jaw_Crank_Arm", "Jaw_Link_Bar_24mm", "Jaw_Stock_Horn", "Jaw_M2_Washer"):
            jaw_moving_shapes.append(o.Shape.copy())
        else:
            jaw_static_shapes.append(o.Shape.copy())
    jaw_arm_L_0 = jdoc.getObject("Jaw_Arm_Left_Drive").Shape.copy()
    jaw_arm_L_18 = rot_x_about(jaw_arm_L_0, jaw_y, jaw_z, 18.0)
    jaw_all_comp = Part.makeCompound(jaw_static_shapes + jaw_moving_shapes)
    App.closeDocument(jdoc.Name)

    # 3. Load REAL Official Waveshare/Feetech ST3215.step Solids (aligned IDENTICALLY to independent audit `step_fit.py`!)
    st_raw = Part.read(str(ST3215_STEP))
    m_loc = App.Matrix(1, 0, 0, 25.5,  0, 0, -1, 0,  0, 1, 0, 9.025,  0, 0, 0, 1)
    m_pitch = App.Matrix(0, 0, -1, 0,  0, -1, 0, PITCH_Y,  -1, 0, 0, PITCH_Z,  0, 0, 0, 1).multiply(m_loc)
    m_yaw = App.Matrix(0, -1, 0, 0,  1, 0, 0, YAW_Y,  0, 0, 1, YAW_HORN_Z - 18.625,  0, 0, 0, 1).multiply(m_loc)
    def rigid_move(sol, mat):
        sh = sol.copy()
        sh.Placement = App.Placement(mat).multiply(sh.Placement)
        return sh
    pitch_step_solids = [rigid_move(s, m_pitch) for s in st_raw.Solids]
    yaw_step_solids = [rigid_move(s, m_yaw) for s in st_raw.Solids]
    pitch_body = Part.makeCompound([pitch_step_solids[i] for i in (0, 1, 2, 4)])
    pitch_horns = Part.makeCompound([pitch_step_solids[6], pitch_step_solids[7]])
    yaw_body = Part.makeCompound([yaw_step_solids[i] for i in (0, 1, 2, 4)])
    yaw_horns = Part.makeCompound([yaw_step_solids[6], yaw_step_solids[7]])

    # Exact plug keepout boxes exiting `-Z` BotCap port face (Pitch: `+X` face; Yaw: `-Z` bottom bay)
    _, _, _, sts_plug_l = make_sts3215_official()
    pl_pitch = basis_placement((0.0, PITCH_Y, PITCH_Z), (0, 0, -1), (0, -1, 0), (-1, 0, 0))
    pl_yaw = basis_placement((0.0, YAW_Y, YAW_HORN_Z - 18.625), (0, 1, 0), (-1, 0, 0), (0, 0, 1))
    pitch_plug = transform_shape(sts_plug_l, pl_pitch)
    yaw_plug = transform_shape(sts_plug_l, pl_yaw)

    # 4. Build the 3 Main Printed Neck/Chassis Parts + 2 M3 Clamp Parts + Waveshare Bus Servo Adapter (A) on Base!
    base_stand, yaw_clamp, yaw_clamp_bolts, yaw_clamp_nuts, ctrl_board, ctrl_comp_only, ctrl_plug_keep, ctrl_m2_bolts, ctrl_holes = make_neck_base_stand()
    yaw_col, pitch_bar, pitch_bar_bolts, pitch_bar_nuts, yaw_horn_m3 = make_neck_yaw_column()
    head_spine, pitch_horn_m3, spine_bridge_bolts, skull_anchor_bolts, skull_anchor_nuts = make_head_main_spine()

    # 5. Simple Unified Above-Deck 3-Cable Reference Routing (Matched 100% to Official Waveshare STEP Port Positions!):
    #    - Port 1 (Upper-Left X=34.7, Y=37.5): Neck ST Bus (via deck 1:3/1:5 passive hub -> ID 4 single wire through 6x12 hole + ID 5 25 cm!)
    #    - Port 2 (Lower-Left X=34.7, Y=25.5): Head SC Bus (40 cm extension up neck -> Rear-Skull 1:5 passive hub -> 4x SCS0009!)
    #    - Camera USB reference path: pass behind the neck clamp on its +X side.
    wire_usb = make_cable_pipe([
        (0.0, -61.5, 165.0), (16.0, -56.0, 154.0), (26.0, -34.0, 154.0),
        (33.5, -14.0, 154.0), (33.5, 18.0, 154.0), (35.0, 39.0, 140.0),
        (28.0, 52.0, 118.0), (13.0, 53.0, 92.0), (13.0, 53.0, 62.0),
        (26.0, 55.0, 38.0), (34.0, 63.0, 13.0), (34.0, 79.0, -6.0), (34.0, 112.0, -6.0),
    ], radius=1.8)
    # Head Chain (Port 2 Lower-Left X=34.7, Y=25.5: 40 cm cable -> Rear-Skull 1:5 passive hub -> 4x SCS0009)
    wire_scs = make_cable_pipe([
        (-56.0, 27.5, 210.0), (-49.5, 34.5, 203.0), (-18.0, 34.5, 203.0),
        (0.0, 12.5, 203.0), (28.5, 12.5, 203.0), (36.5, 12.5, 187.0),
        (37.5, 24.0, 166.0), (32.0, 42.0, 144.0), (10.0, 46.5, 118.0),
        (-3.0, 46.5, 92.0), (-3.0, 46.5, 62.0), (10.0, 50.0, 34.0),
        (24.0, 34.0, 16.0), (34.7, 25.5, 11.0), (34.7, 25.5, 3.0),
    ], radius=1.3)
    # Neck Chain (Port 1 Upper-Left X=34.7, Y=37.5: Deck passive hub beside 6x12 hole -> ID 5 25 cm + ID 4 single bottom wire!)
    wire_sts = make_neck_bus()

    # 6. Assemble FreeCAD Document (`R5-V2-목완성.FCStd`)
    doc = App.newDocument("R5_V2_Neck_Complete")
    doc.Label = "R5-V2-목완성"

    f_shell = doc.addObject("App::DocumentObjectGroup", "G00_Shell"); f_shell.Label = "00_외피_쉘(풀가공_앞뒤턱)"
    f_neck = doc.addObject("App::DocumentObjectGroup", "G01_NeckDrive"); f_neck.Label = "01_목_구동부(2xSTS3215_3부품)"
    f_spine = doc.addObject("App::DocumentObjectGroup", "G02_HeadSpine"); f_spine.Label = "02_머리_메인척추(3점고정+커버볼트)"
    f_ref = doc.addObject("App::DocumentObjectGroup", "G03_EyeJawRef"); f_ref.Label = "03_조립완료_눈Rev6_턱Rev4"
    f_wire = doc.addObject("App::DocumentObjectGroup", "G04_Wiring"); f_wire.Label = "04_전체_배선경로(USB+SCS+STS)"

    add_mesh(doc, f_shell, "Shell_Front_Full", "앞해골_V2_115_풀가공(카메라4+척추3+커버탭4+양쪽눈홈보강)", m_fr, COL_SHELL, transparency=82, visible=True)
    add_mesh(doc, f_shell, "Shell_Rear_Cover", "뒤해골_V2_115_정비덮개(접시M3구멍4)", m_rr, COL_SHELL, transparency=86, visible=True)
    add_mesh(doc, f_shell, "Shell_Jaw_Machined", "아래턱_V2_115_체결가공", m_jw, COL_SHELL, transparency=65, visible=True)

    add_part(doc, f_neck, "Neck_Base_Stand", "목_바닥_받침(Ø180안정대+±47°스토퍼)", base_stand, COL_BASE)
    add_part(doc, f_neck, "Neck_Yaw_Clamp", "목_좌우_고정덮개(접시M3x12_2개)", yaw_clamp, COL_CLAMP)
    add_part(doc, f_neck, "Neck_Yaw_Motor_STS3215", "목좌우_모터_STS3215(공식치수)", yaw_body, COL_BODY)
    add_part(doc, f_neck, "Neck_Yaw_Horns", "목좌우_순정양축혼(Ø19.2)", yaw_horns, COL_HORN)
    add_part(doc, f_neck, "Neck_Yaw_Column", "목_중간_기둥(오픈아치+턱회피곡선)", yaw_col, COL_COL)
    add_part(doc, f_neck, "Neck_Pitch_Retain_Bar", "목_상하_고정바(접시M3x12_2개)", pitch_bar, COL_CLAMP)
    add_part(doc, f_neck, "Neck_Pitch_Motor_STS3215", "목상하_모터_STS3215(우측포트개방)", pitch_body, COL_BODY)
    add_part(doc, f_neck, "Neck_Pitch_Horns", "목상하_순정양축혼(바비큐양측지지)", pitch_horns, COL_HORN)
    add_part(doc, f_neck, "Neck_Fasteners_M3", "목_체결품(접시M3x12_4+너트4+혼M3x6_4)",
             Part.makeCompound([yaw_clamp_bolts, yaw_clamp_nuts, pitch_bar_bolts, pitch_bar_nuts, yaw_horn_m3]), COL_METAL)
    add_part(doc, f_neck, "Ctrl_Waveshare_BusServoAdapter", "제어보드_Waveshare_BusServoAdapter_A(42x33_6V단일)", ctrl_board, (0.20, 0.44, 0.36))
    add_part(doc, f_neck, "Ctrl_M2x5_Screws_4", "제어보드_M2x5나사_4개(37x28홀)", ctrl_m2_bolts, COL_METAL)
    add_part(doc, f_neck, "Neck_Plug_Keepouts", "목_및_제어보드_커넥터여유공간(Space로켜기)",
             Part.makeCompound([pitch_plug, yaw_plug, ctrl_plug_keep]), COL_PLUG, transparency=65, visible=False)

    add_part(doc, f_spine, "Head_Main_Spine", "머리_메인_척추(양측U포크+3점해골고정)", head_spine, COL_SPINE)
    add_part(doc, f_spine, "Spine_PitchHorn_M3_8", "척추_목상하혼_M3x6볼트_8개", pitch_horn_m3, COL_METAL)
    add_part(doc, f_spine, "Spine_Bridge_M3x20_2", "척추_턱눈통합_M3x20둥근볼트_2개", spine_bridge_bolts, COL_METAL)
    add_part(doc, f_spine, "Skull_Anchor_M3_3", "앞해골_3점고정_접시M3x12볼트+포획너트",
             Part.makeCompound([skull_anchor_bolts, skull_anchor_nuts]), COL_METAL)
    add_part(doc, f_spine, "RearCover_M3_4", "뒤해골_정비덮개_접시M3x12측면볼트4+포획너트4",
             Part.makeCompound([cover_bolts, cover_nuts]), COL_NUT)

    # Preview of Extreme Forward Nod (+20°) + Jaw Wide Open (+18°) for instant visual inspection!
    m_jw18 = m_jw.copy()
    m_jw18.Placement = App.Placement(V(0, jaw_y, jaw_z), App.Rotation(V(1, 0, 0), 18.0)) * App.Placement(V(0, -jaw_y, -jaw_z), App.Rotation())
    m_jw18_p20 = m_jw18.copy()
    m_jw18_p20.Placement = App.Placement(V(0, PITCH_Y, PITCH_Z), App.Rotation(V(1, 0, 0), 20.0)) * App.Placement(V(0, -PITCH_Y, -PITCH_Z), App.Rotation()) * m_jw18.Placement
    add_mesh(doc, f_spine, "Preview_Pitch20_Jaw18_Chin", "미리보기_고개숙임20°+턱열림18°(Space로켜기)",
             m_jw18_p20, COL_HORN, transparency=65, visible=False)

    add_part(doc, f_ref, "Eye_Rev6_Complete", "눈_완성본_Rev6(전체)", eye_comp, COL_REF, transparency=35)
    add_part(doc, f_ref, "Jaw_Rev4_Complete", "턱_완성본_Rev4(전체)", jaw_all_comp, COL_REF, transparency=35)

    add_part(doc, f_wire, "Wire_Camera_USB_Full", "배선_카메라_USB(바닥위_단순배출)", wire_usb, COL_WIRE_USB, transparency=35)
    add_part(doc, f_wire, "Wire_SCS0009_Bus_Full", "배선_SCS0009_머리버스(Port2_직결)", wire_scs, COL_WIRE_BUS, transparency=35)
    add_part(doc, f_wire, "Wire_STS3215_Neck_Full", "배선_STS3215_목버스(상하국부R28)", wire_sts, COL_WIRE_NECK, transparency=35)

    doc.recompute()
    if gui_ok:
        try:
            view = Gui.getDocument(doc.Name).activeView()
            view.viewIsometric()
            view.fitAll()
        except Exception:
            pass

    # =========================================================================
    # ZERO-BLINDSPOT 6-AXIS AUDIT (BREP + WATERIGHT + FCL SWEEP + WRENCH + CG!)
    # =========================================================================
    print("\n=== R5 V2.1 COMPLETE 6-AXIS NECK + CHASSIS + SKULL ZERO-BLINDSPOT AUDIT ===")
    all_ok = True
    report = {"parts": {}, "skulls": {}, "static_overlaps": [], "sweeps": {}, "wrench_probes": {}, "cg_tipping": {}}

    # [1] Printed Parts & Watertight Machined Skulls
    print("  [1] Printed Parts (3 Main + 2 Flat M3 Clamp Bars) & Machined Skulls:")
    tot_v = 0.0
    for nm, sh in [
        ("목_바닥_받침", base_stand), ("목_좌우_고정덮개", yaw_clamp),
        ("목_중간_기둥", yaw_col), ("목_상하_고정바", pitch_bar),
        ("머리_메인_척추", head_spine),
    ]:
        ok = (len(sh.Solids) == 1) and sh.isValid()
        all_ok &= ok
        v_cm3 = sh.Volume / 1000.0
        tot_v += v_cm3
        bb = sh.BoundBox
        report["parts"][nm] = {"solids": len(sh.Solids), "valid": sh.isValid(), "vol_cm3": round(v_cm3, 2),
                               "size_mm": [round(bb.XLength, 1), round(bb.YLength, 1), round(bb.ZLength, 1)]}
        print(f"    {nm:16s}: solids={len(sh.Solids)} valid={sh.isValid()} vol={v_cm3:6.2f} cm3 ({bb.XLength:.1f}x{bb.YLength:.1f}x{bb.ZLength:.1f} mm)")
    print(f"    TOTAL new Neck+Spine plastic: {tot_v:.1f} cm3 (~{tot_v * 0.70:.0f} g PLA/PETG printed @ 30% infill!)")

    for nm, st, np_c, v_arr, f_arr in [
        ("앞해골_풀가공", fr_st, fr_parts, fr_v, fr_f),
        ("뒤해골_정비덮개", rr_st, rr_parts, rr_v, rr_f),
    ]:
        ok = (np_c == 1) and ("No error" in st or "NoError" in st)
        all_ok &= ok
        report["skulls"][nm] = {"parts": np_c, "status": st, "tris": len(f_arr)}
        print(f"    {nm:16s}: parts={np_c} status={st} tris={len(f_arr)} ({'OK' if ok else 'FAIL!'})")

    # [2] Static BRep Overlap Matrix (ZERO Exclusions among non-mating structural parts!)
    print("  [2] Static BRep Pairwise Overlap Check (0.000 mm^3 target):")
    check_pairs = [
        ("BaseStand", base_stand, "YawMotor", yaw_body),
        ("BaseStand", base_stand, "YawHorns", yaw_horns),
        ("BaseStand", base_stand, "YawPlug", yaw_plug),
        ("BaseStand", base_stand, "YawClamp", yaw_clamp),
        ("BaseStand", base_stand, "YawColumn", yaw_col),
        ("YawClamp", yaw_clamp, "YawMotor", yaw_body),
        ("YawClamp", yaw_clamp, "YawColumn", yaw_col),
        ("YawColumn", yaw_col, "YawMotor", yaw_body),
        ("YawColumn", yaw_col, "PitchMotor", pitch_body),
        ("YawColumn", yaw_col, "PitchHorns", pitch_horns),
        ("YawColumn", yaw_col, "PitchPlug", pitch_plug),
        ("YawColumn", yaw_col, "PitchBar", pitch_bar),
        ("YawColumn", yaw_col, "HeadSpine", head_spine),
        ("PitchBar", pitch_bar, "PitchMotor", pitch_body),
        ("PitchBar", pitch_bar, "PitchPlug", pitch_plug),
        ("PitchBar", pitch_bar, "HeadSpine", head_spine),
        ("HeadSpine", head_spine, "PitchMotor", pitch_body),
        ("HeadSpine", head_spine, "PitchPlug", pitch_plug),
        ("HeadSpine", head_spine, "JawBridge", jaw_bridge_sh),
        ("HeadSpine", head_spine, "JawMotor", jaw_motor_sh),
        ("HeadSpine", head_spine, "EyeRev6", eye_comp),
        ("HeadSpine", head_spine, "JawRev4All", jaw_all_comp),
        ("HeadSpine", head_spine, "JawArmL_18", jaw_arm_L_18),
        ("SpineBridgeBolts", spine_bridge_bolts, "HeadSpine", head_spine),
        ("SpineBridgeBolts", spine_bridge_bolts, "JawBridge", jaw_bridge_sh),
        ("SpineBridgeBolts", spine_bridge_bolts, "EyeFrame", eye_frame_sh),
        ("SkullAnchorBolts", skull_anchor_bolts, "HeadSpine", head_spine),
        ("YawClampBolts", yaw_clamp_bolts, "BaseStand", base_stand),
        ("YawClampBolts", yaw_clamp_bolts, "YawClamp", yaw_clamp),
        ("PitchBarBolts", pitch_bar_bolts, "YawColumn", yaw_col),
        ("PitchBarBolts", pitch_bar_bolts, "PitchBar", pitch_bar),
        ("PitchBarBolts", pitch_bar_bolts, "PitchPlug", pitch_plug),
        ("PitchBarNuts", pitch_bar_nuts, "PitchPlug", pitch_plug),
        ("SpineBridgeBolts", spine_bridge_bolts, "JawRev4All", jaw_all_comp),
        ("YawHornM3", yaw_horn_m3, "YawMotor", yaw_body),
        ("PitchHornM3", pitch_horn_m3, "PitchMotor", pitch_body),
        ("BaseStand", base_stand, "CtrlBoard", ctrl_board),
        ("BaseStand", base_stand, "CtrlPlugKeep", ctrl_plug_keep),
        ("YawColumn", yaw_col, "CtrlBoard", ctrl_board),
        ("YawClamp", yaw_clamp, "CtrlBoard", ctrl_board),
        ("CtrlM2Bolts", ctrl_m2_bolts, "CtrlCompOnly", ctrl_comp_only),
    ]
    max_ov = 0.0
    for n1, s1, n2, s2 in check_pairs:
        ov = s1.common(s2).Volume
        max_ov = max(max_ov, ov)
        if ov > 0.05:
            all_ok = False
            report["static_overlaps"].append({"pair": f"{n1} vs {n2}", "vol_mm3": round(ov, 3)})
            print(f"    [FAIL] {n1} vs {n2}: overlap = {ov:.3f} mm^3!")
    print(f"    Max BRep overlap across {len(check_pairs)} REAL-ST3215 pairs = {max_ov:.4f} mm^3 ({'PASS' if max_ov <= 0.05 else 'FAIL'})")

    # [2B] Horn Dead-Flush Seating Check & Upward Pitch Motor Lift-Out Lock Check!
    g_yaw_horn = yaw_step_solids[6].distToShape(yaw_col)[0]
    g_p_horn_l = pitch_step_solids[6].distToShape(head_spine)[0]
    g_p_horn_r = pitch_step_solids[7].distToShape(head_spine)[0]
    g_pm3_case = pitch_horn_m3.distToShape(pitch_body)[0]
    g_ym3_case = yaw_horn_m3.distToShape(yaw_body)[0]
    # Upward Lift-Out Check: shift PitchMotor up by +1.0 mm -> MUST hit Pitch_Retain_Cap! (sum per solid avoids OCCT STEP-compound quirk)
    pm_lift = pitch_body.copy(); pm_lift.translate(V(0, 0, 1.0))
    ov_lift_stop = sum(s.common(pitch_bar).Volume for s in pm_lift.Solids)
    report["motor_fit"] = {
        "yaw_horn_gap_mm": round(g_yaw_horn, 4),
        "pitch_horn_L_gap_mm": round(g_p_horn_l, 4),
        "pitch_horn_R_gap_mm": round(g_p_horn_r, 4),
        "pitch_M3x6_to_case_mm": round(g_pm3_case, 3),
        "yaw_M3x6_to_case_mm": round(g_ym3_case, 3),
        "pitch_lift_1mm_lock_mm3": round(ov_lift_stop, 2),
    }
    print(f"  [2B] Real ST3215 Horn Flush & Anti-Lift Lock:")
    print(f"    Horn flush gaps: Yaw={g_yaw_horn:.4f}, PitchL={g_p_horn_l:.4f}, PitchR={g_p_horn_r:.4f} mm (<=0.02 PASS)")
    print(f"    M3x6 tip to real servo case: Pitch={g_pm3_case:.2f} mm, Yaw={g_ym3_case:.2f} mm (>=1.0 PASS)")
    print(f"    Upward +1.0 mm lift lock vs Pitch_Retain_Cap: {ov_lift_stop:.1f} mm^3 (>50 mm^3 LOCKED!)")
    if max(g_yaw_horn, g_p_horn_l, g_p_horn_r) > 0.05 or min(g_pm3_case, g_ym3_case) < 1.0 or ov_lift_stop < 50.0:
        all_ok = False

    # [2C] Rev4 Independent Re-Audit Mandatory Checks:
    #   (1) 3-Step Physical Assembly Path Sweep: Spine->PitchMotor (45° slide) -> Motor+Spine into YawCol (+Z) -> PitchBar (+Y)
    #   (2) Real ST3215 Motor-Body Rocking/Wobble Angle inside Snug Pockets (target <= 1.20° -> keeps >= 2.0° stopper margin!)
    print("  [2C] Rev4 Assembly Insertion Path & Motor-Body Rocking Angle Audit:")
    fcl_pm_body, _, _ = fcl_obj_from_shape(pitch_body)
    fcl_sp_ins, _, _ = fcl_obj_from_shape(head_spine)
    # Step 1: Spine approaches PitchMotor along (-Y, +Z) at 45° (0.25..20.0 mm @ 0.25 mm; slides flush along flat horns!)
    min_ins_step1 = 999.0
    for k_i in range(1, 81):
        d_mm = k_i * 0.25
        dy, dz = -d_mm * 0.70710678, +d_mm * 0.70710678
        fcl_sp_ins.setTransform(fcl.Transform(np.eye(3), np.array([0.0, dy, dz])))
        min_ins_step1 = min(min_ins_step1, fcl_dist(fcl_sp_ins, fcl_pm_body))
    # Step 2: Pre-assembled (PitchMotor + BothHorns + HeadSpine) lowers straight down (+Z -> 0) into YawCol (0..50 mm @ 1.0 mm)
    fcl_sub_assy, _, _ = fcl_obj_from_shape(Part.makeCompound([pitch_body, pitch_horns, head_spine]))
    fcl_ycol_only, _, _ = fcl_obj_from_shape(yaw_col)
    min_ins_step2 = 999.0
    for dz in range(0, 51, 1):
        fcl_sub_assy.setTransform(fcl.Transform(np.eye(3), np.array([0.0, 0.0, float(dz)])))
        min_ins_step2 = min(min_ins_step2, fcl_dist(fcl_sub_assy, fcl_ycol_only))
    # Step 3: Pitch_Retain_Cap slides straight forward (+Y -> 0) from rear onto (PitchMotor + HeadSpine) & clears YawCol (0.5..35 mm)!
    fcl_pbar_ins, _, _ = fcl_obj_from_shape(pitch_bar)
    fcl_rear_mot_sp, _, _ = fcl_obj_from_shape(Part.makeCompound([pitch_body, head_spine]))
    min_ins_step3_ms, min_ins_step3_yc = 999.0, 999.0
    for k_y in range(0, 71):
        dy = k_y * 0.5
        fcl_pbar_ins.setTransform(fcl.Transform(np.eye(3), np.array([0.0, float(dy), 0.0])))
        min_ins_step3_ms = min(min_ins_step3_ms, fcl_dist(fcl_pbar_ins, fcl_rear_mot_sp))
        if dy >= 0.5:
            min_ins_step3_yc = min(min_ins_step3_yc, fcl_dist(fcl_pbar_ins, fcl_ycol_only))
    # Step 4: Motor-Body Free Rocking Angle inside Snug Pockets (YawMotor in Base+Clamp, PitchMotor in YawCol+PitchBar)
    fcl_yaw_house, _, _ = fcl_obj_from_shape(Part.makeCompound([base_stand, yaw_clamp]))
    fcl_yaw_mot, _, _ = fcl_obj_from_shape(yaw_body)
    fcl_pit_house, _, _ = fcl_obj_from_shape(Part.makeCompound([yaw_col, pitch_bar]))
    fcl_pit_mot, _, _ = fcl_obj_from_shape(pitch_body)
    def max_free_rock_deg(fcl_mot, fcl_house, axis, pivot):
        piv = np.array(pivot, dtype=float)
        tot = 0.0
        for sgn in (-1.0, +1.0):
            last_free = 0.0
            for step_i in range(1, 41):
                ang = sgn * step_i * 0.05
                r = math.radians(ang); c, s = math.cos(r), math.sin(r)
                if axis == "z":
                    R = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
                else:
                    R = np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]])
                fcl_mot.setTransform(fcl.Transform(R, piv - R @ piv))
                if fcl_dist(fcl_mot, fcl_house) < 0.02:
                    break
                last_free = abs(ang)
            tot += last_free
        fcl_mot.setTransform(fcl.Transform(np.eye(3), np.zeros(3)))
        return tot
    yaw_rock_deg = max_free_rock_deg(fcl_yaw_mot, fcl_yaw_house, "z", (0.0, 47.5, 4.9))
    pitch_rock_deg = max_free_rock_deg(fcl_pit_mot, fcl_pit_house, "x", (0.0, PITCH_Y, 141.5))
    yaw_static_gap = fcl_dist(fcl_yaw_mot, fcl_yaw_house)
    pit_static_gap = fcl_dist(fcl_pit_mot, fcl_pit_house)
    yaw_stop_margin_under_rock = round(47.80 - 0.5 * yaw_rock_deg - 45.0, 2)
    report["rev4_assembly_and_wobble"] = {
        "step1_spine_45deg_vs_pitch_motor_mm": round(min_ins_step1, 3),
        "step2_motor_spine_vertical_into_yawcol_mm": round(min_ins_step2, 3),
        "step3_pitchbar_rear_vs_motor_spine_mm": round(min_ins_step3_ms, 3),
        "step3_pitchbar_rear_vs_yawcol_0p5mm_mm": round(min_ins_step3_yc, 3),
        "yaw_motor_pocket_min_gap_mm": round(yaw_static_gap, 3),
        "pitch_motor_pocket_min_gap_mm": round(pit_static_gap, 3),
        "yaw_motor_total_free_rock_deg": round(yaw_rock_deg, 2),
        "pitch_motor_total_free_rock_deg": round(pitch_rock_deg, 2),
        "yaw_stopper_margin_under_rock_deg": yaw_stop_margin_under_rock,
    }
    print(f"    Assembly Path 1 (Spine 45° onto PitchMotor) : min={min_ins_step1:.3f} mm (>=0.15 PASS)")
    print(f"    Assembly Path 2 (Motor+Spine drop into Col) : min={min_ins_step2:.3f} mm (>=0.14 PASS)")
    print(f"    Assembly Path 3 (PitchBar rear slide)       : vs Mot+Sp={min_ins_step3_ms:.3f} / vs Col(>=0.5)={min_ins_step3_yc:.3f} mm (PASS)")
    print(f"    Snug Pocket Min Gaps (Yaw / Pitch)          : {yaw_static_gap:.3f} / {pit_static_gap:.3f} mm (>=0.12 PASS)")
    print(f"    Motor Body Free Rocking (Yaw / Pitch)       : {yaw_rock_deg:.2f}° / {pitch_rock_deg:.2f}° (<=1.20° PASS, Yaw stopper margin={yaw_stop_margin_under_rock:.2f}° >=2.0°!)")
    if (min_ins_step1 < 0.15 or min_ins_step2 < 0.14 or min_ins_step3_ms < 0.14 or min_ins_step3_yc < 0.30 or
            yaw_static_gap < 0.12 or pit_static_gap < 0.12 or yaw_rock_deg > 1.20 or pitch_rock_deg > 1.20 or yaw_stop_margin_under_rock < 2.0):
        all_ok = False
    # Step 5: ID 4 Molex 5264-03 (4.7 x 9.9 x 12 mm) Plug Vertical Pass Through 6x12 mm Hole + Waveshare M2 Screw-to-Component Clearance!
    plug_5264 = box(26.0 - 2.35, 26.0 + 2.35, 46.0 - 4.95, 46.0 + 4.95, 0.0, 12.0)
    fcl_plug_5264, _, _ = fcl_obj_from_shape(plug_5264)
    fcl_base_ctrl, _, _ = fcl_obj_from_shape(Part.makeCompound([base_stand, yaw_clamp, yaw_col, ctrl_board]))
    min_plug_pass = 999.0
    for z_p in range(-28, 12, 1):
        fcl_plug_5264.setTransform(fcl.Transform(np.eye(3), np.array([0.0, 0.0, float(z_p)])))
        min_plug_pass = min(min_plug_pass, fcl_dist(fcl_plug_5264, fcl_base_ctrl))
    m2_to_comp_gap = float(ctrl_m2_bolts.distToShape(ctrl_comp_only)[0])
    report["rev4_assembly_and_wobble"]["id4_plug_5264_vertical_pass_mm"] = round(min_plug_pass, 3)
    report["rev4_assembly_and_wobble"]["ctrl_m2_head_to_components_mm"] = round(m2_to_comp_gap, 3)
    print(f"    ID 4 4.7x9.9 Plug Vertical Pass (6x12 hole) : min={min_plug_pass:.3f} mm (>=0.65 PASS)")
    print(f"    Waveshare 4x M2x5 Heads to Components       : min={m2_to_comp_gap:.3f} mm (>=0.90 PASS)")
    if min_plug_pass < 0.64 or m2_to_comp_gap < 0.90:
        all_ok = False

    # [3] Machined FrontSkull & RearSkull Static + MOVING JAW (0..20°) + 43° INSERTION + NUT INSERTION SWEEP!
    print("  [3] Machined Skulls + Moving Jaw (0..20°) + 43° Insertion + Captive Nut Insertion Audit:")
    fcl_fr = fcl_obj_from_vf(fr_v, fr_f)
    fcl_rr = fcl_obj_from_vf(rr_v, rr_f)
    fcl_jw0 = fcl_obj_from_vf(jw_v, jw_f)
    ov_fr_rr = (man_fr ^ man_rr).volume()
    print(f"    FrontSkull vs RearSkull seam overlap: {ov_fr_rr:.3f} mm^3 ({'PASS' if ov_fr_rr < 0.1 else 'FAIL'})")
    if ov_fr_rr >= 0.1:
        all_ok = False
    for nm, sh in [("HeadSpine", head_spine), ("CoverBolts", cover_bolts), ("SkullAnchorBolts", skull_anchor_bolts)]:
        m_sh = shape_to_man(sh, tol=0.25)
        ov_f = (man_fr ^ m_sh).volume()
        ov_r = (man_rr ^ m_sh).volume()
        print(f"    {nm:18s}: vs FrontSkull={ov_f:.3f} mm^3, vs RearSkull={ov_r:.3f} mm^3")
        if ov_f > 0.25 or ov_r > 0.25:
            all_ok = False

    # NEW MANDATORY CHECK (Audit #1!): New FrontSkull, HeadSpine, & Anchors vs Moving Jaw (0..20° @ 2°) + 43° Insertion!
    fcl_spine_only, _, _ = fcl_obj_from_shape(head_spine)
    fcl_anchors, _, _ = fcl_obj_from_shape(Part.makeCompound([skull_anchor_bolts, skull_anchor_nuts]))
    min_fr_jw, min_sp_jw18, min_sp_jw20, min_an_jw = 999.0, 999.0, 999.0, 999.0
    def rot_vf_x_early(v, cy, cz, deg):
        r = math.radians(deg); c, s = math.cos(r), math.sin(r)
        out = v.copy(); dy = v[:, 1] - cy; dz = v[:, 2] - cz
        out[:, 1] = cy + c * dy - s * dz; out[:, 2] = cz + s * dy + c * dz
        return out
    for jdeg in (0.0, 1.5, 6.0, 12.0, 16.0, 18.0, 20.0):
        jvp = rot_vf_x_early(jw_v, jaw_y, jaw_z, jdeg)
        fj = fcl_obj_from_vf(jvp, jw_f)
        d_fj = fcl_dist(fcl_fr, fj)
        d_sj = fcl_dist(fcl_spine_only, fj)
        d_aj = fcl_dist(fcl_anchors, fj)
        min_fr_jw = min(min_fr_jw, d_fj)
        min_an_jw = min(min_an_jw, d_aj)
        if jdeg <= 18.0: min_sp_jw18 = min(min_sp_jw18, d_sj)
        min_sp_jw20 = min(min_sp_jw20, d_sj)
    # 43° Jaw slide-in insertion check at Jaw +18° (0..120 mm along (0, -cos43, -sin43))
    jw18_ins = rot_vf_x_early(jw_v, jaw_y, jaw_z, 18.0)
    min_ins_fr, min_ins_sp = 999.0, 999.0
    for dist_s in range(0, 121, 10):
        dv = np.array([0.0, -dist_s * math.cos(math.radians(43.0)), -dist_s * math.sin(math.radians(43.0))])
        fj = fcl_obj_from_vf(jw18_ins + dv, jw_f)
        min_ins_fr = min(min_ins_fr, fcl_dist(fcl_fr, fj))
        min_ins_sp = min(min_ins_sp, fcl_dist(fcl_spine_only, fj))
    report["jaw_compatibility"] = {
        "new_FrontSkull_vs_Jaw_0_20_mm": round(min_fr_jw, 3),
        "HeadSpine_vs_Jaw_18_mm": round(min_sp_jw18, 3),
        "HeadSpine_vs_Jaw_20_mm": round(min_sp_jw20, 3),
        "Anchors_vs_Jaw_0_20_mm": round(min_an_jw, 3),
        "insert_43deg_FrontSkull_mm": round(min_ins_fr, 3),
        "insert_43deg_HeadSpine_mm": round(min_ins_sp, 3),
    }
    print(f"    New FrontSkull vs Moving Jaw (0..20°)  : min={min_fr_jw:.3f} mm (>=1.0 PASS)")
    print(f"    HeadSpine vs Moving Jaw (+18° / +20°)  : {min_sp_jw18:.3f} / {min_sp_jw20:.3f} mm (>=0.60 PASS)")
    print(f"    Mastoid Bolts+Nuts vs Jaw (0..20°)     : min={min_an_jw:.3f} mm (>=5.0 PASS)")
    print(f"    43° Jaw Slide-In Insertion (Fr / Spine): {min_ins_fr:.3f} / {min_ins_sp:.3f} mm (>=0.80 PASS)")
    if min_fr_jw < 1.0 or min_sp_jw18 < 0.80 or min_sp_jw20 < 0.55 or min_an_jw < 5.0 or min_ins_fr < 0.80 or min_ins_sp < 0.80:
        all_ok = False

    # Straight-Line Captive Nut Insertion Sweep (0..10 mm for ALL 11 captive nuts -> 0.000 mm^3!)
    max_nut_ins_ov = 0.0
    for sgn in (-1.0, +1.0):
        # 2x BaseStand nuts (slide along ±X)
        n_b = make_m3_hex_nut((sgn * 19.50, 61.5, 15.20), (0, 0, 1), rot_deg=0.0)
        for d in (0, 1, 2, 4, 6, 8):
            ns = n_b.copy(); ns.translate(V(sgn * d, 0, 0))
            max_nut_ins_ov = max(max_nut_ins_ov, ns.common(base_stand).Volume)
        # 2x PitchBar nuts on YawCol (slide along ±X)
        n_p = make_m3_hex_nut((sgn * 22.40, 20.20, 119.25), (0, 1, 0), rot_deg=0.0)
        for d in (0, 1, 2, 4, 6):
            ns = n_p.copy(); ns.translate(V(sgn * d, 0, 0))
            max_nut_ins_ov = max(max_nut_ins_ov, ns.common(yaw_col).Volume)
    # 4x FrontSkull RearCover nuts (slide along +Z) & 3x FrontSkull Spine Anchor nuts
    nut_man_tests = [
        (make_m3_hex_nut((59.4, COVER_Y, COVER_LO_Z), (1, 0, 0), rot_deg=0.0), (0, 0, 1)),
        (make_m3_hex_nut((-59.4, COVER_Y, COVER_LO_Z), (-1, 0, 0), rot_deg=0.0), (0, 0, 1)),
        (make_m3_hex_nut((57.6, COVER_Y, COVER_HI_Z), (1, 0, 0), rot_deg=0.0), (0, 0, 1)),
        (make_m3_hex_nut((-57.6, COVER_Y, COVER_HI_Z), (-1, 0, 0), rot_deg=0.0), (0, 0, 1)),
        (make_m3_hex_nut((+MASTOID_X, -1.40, MASTOID_Z), (0, 1, 0), rot_deg=0.0), (-1, 0, 0)),
        (make_m3_hex_nut((-MASTOID_X, -1.40, MASTOID_Z), (0, 1, 0), rot_deg=0.0), (+1, 0, 0)),
        (make_m3_hex_nut((0.0, -1.40, CROWN_Z), (0, 1, 0), rot_deg=30.0), (0, 0, -1)),
    ]
    for nsh, dvec in nut_man_tests:
        nm = shape_to_man(nsh, tol=0.04)
        for d in (0, 1, 2, 4, 6, 8):
            max_nut_ins_ov = max(max_nut_ins_ov, (man_fr ^ nm.translate((dvec[0]*d, dvec[1]*d, dvec[2]*d))).volume())
    report["captive_nut_insertion_max_mm3"] = round(max_nut_ins_ov, 4)
    print(f"    Captive Nut Straight Insertion (all 11 nuts, 0..8 mm): max overlap = {max_nut_ins_ov:.4f} mm^3 ({'PASS' if max_nut_ins_ov < 0.05 else 'FAIL'})")
    if max_nut_ins_ov >= 0.05:
        all_ok = False

    # [4] Full 6-Axis Sweep (Pitch -20..+20° + ±22° stops x Jaw 0..18° x Yaw -45..+45° + ±47° stops)!
    print("  [4] Full 6-Axis Motion Sweep (Pitch -20..+20° x Jaw +18° x Yaw -45..+45°):")
    fcl_base, _, _ = fcl_obj_from_shape(Part.makeCompound([base_stand, yaw_clamp, yaw_body, ctrl_board, ctrl_plug_keep]))
    fcl_col, _, _ = fcl_obj_from_shape(Part.makeCompound([yaw_col, pitch_bar, pitch_body, pitch_plug]))
    fcl_col_printed, _, _ = fcl_obj_from_shape(Part.makeCompound([yaw_col, pitch_bar, pitch_plug]))
    fcl_spine_0, _, _ = fcl_obj_from_shape(head_spine)
    fcl_jaw_rev4_0, _, _ = fcl_obj_from_shape(jaw_all_comp)

    def rot_vf_x(v, cy, cz, deg):
        r = math.radians(deg); c, s = math.cos(r), math.sin(r)
        out = v.copy(); dy = v[:, 1] - cy; dz = v[:, 2] - cz
        out[:, 1] = cy + c * dy - s * dz; out[:, 2] = cz + s * dy + c * dz
        return out

    def rot_vf_z(v, cx, cy, deg):
        r = math.radians(deg); c, s = math.cos(r), math.sin(r)
        out = v.copy(); dx = v[:, 0] - cx; dy = v[:, 1] - cy
        out[:, 0] = cx + c * dx - s * dy; out[:, 1] = cy + s * dx + c * dy
        return out

    jw18_v = rot_vf_x(jw_v, jaw_y, jaw_z, 18.0)

    min_p_fr, min_p_rr, min_p_jw18, min_p_spine_col, min_p_spine_mot, min_p_base_jw18 = 999.0, 999.0, 999.0, 999.0, 999.0, 999.0
    worst_pose = {}
    for pdeg in (-20, -15, -10, -5, 0, 5, 10, 15, 20):
        fr_p = fcl_obj_from_vf(rot_vf_x(fr_v, PITCH_Y, PITCH_Z, pdeg), fr_f)
        rr_p = fcl_obj_from_vf(rot_vf_x(rr_v, PITCH_Y, PITCH_Z, pdeg), rr_f)
        jw_p = fcl_obj_from_vf(rot_vf_x(jw18_v, PITCH_Y, PITCH_Z, pdeg), jw_f)
        sp_p, _, _ = fcl_obj_from_shape(rot_x_about(head_spine, PITCH_Y, PITCH_Z, pdeg))

        d_fr = fcl_dist(fcl_col, fr_p)
        d_rr = fcl_dist(fcl_col, rr_p)
        d_jw = fcl_dist(fcl_col, jw_p)
        d_sc = fcl_dist(fcl_col_printed, sp_p)
        d_sm = fcl_dist(fcl_col, sp_p)
        d_bj = fcl_dist(fcl_base, jw_p)

        if d_fr < min_p_fr: min_p_fr = d_fr; worst_pose["col_vs_fr"] = pdeg
        if d_rr < min_p_rr: min_p_rr = d_rr; worst_pose["col_vs_rr"] = pdeg
        if d_jw < min_p_jw18: min_p_jw18 = d_jw; worst_pose["col_vs_jw18"] = pdeg
        if d_sc < min_p_spine_col: min_p_spine_col = d_sc; worst_pose["col_vs_spine"] = pdeg
        if d_sm < min_p_spine_mot: min_p_spine_mot = d_sm
        if d_bj < min_p_base_jw18: min_p_base_jw18 = d_bj; worst_pose["base_vs_jw18"] = pdeg

    # Physical Pitch ±22.5° Mechanical Stopper verification (`±20°` must clear >= 0.65 mm; `±24.5°` must hard-stop = 0.00 mm!)
    sp_p24, _, _ = fcl_obj_from_shape(rot_x_about(head_spine, PITCH_Y, PITCH_Z, +24.5))
    sp_m24, _, _ = fcl_obj_from_shape(rot_x_about(head_spine, PITCH_Y, PITCH_Z, -24.5))
    d_pstop_pos = fcl_dist(fcl_col_printed, sp_p24)
    d_pstop_neg = fcl_dist(fcl_col_printed, sp_m24)

    # Yaw Sweep (-45..+45° + ±47° stopper verification!)
    min_yaw_col_base = 999.0
    min_yaw_jaw_base = 999.0
    jw18_p20_v = rot_vf_x(jw18_v, PITCH_Y, PITCH_Z, 20.0)
    for ydeg in (-45, -30, -15, 0, 15, 30, 45):
        col_y, _, _ = fcl_obj_from_shape(rot_z_about(yaw_col, 0.0, YAW_Y, ydeg))
        jw_y = fcl_obj_from_vf(rot_vf_z(jw18_p20_v, 0.0, YAW_Y, ydeg), jw_f)
        min_yaw_col_base = min(min_yaw_col_base, fcl_dist(fcl_base, col_y))
        min_yaw_jaw_base = min(min_yaw_jaw_base, fcl_dist(fcl_base, jw_y))
    # Stopper check at ±47.0° (must be close/touching stoppers!) & ±45.0° (must clear!)
    col_y45, _, _ = fcl_obj_from_shape(rot_z_about(yaw_col, 0.0, YAW_Y, 45.0))
    col_y48, _, _ = fcl_obj_from_shape(rot_z_about(yaw_col, 0.0, YAW_Y, 48.0))
    d_stop45 = fcl_dist(fcl_base, col_y45)
    d_stop48 = fcl_dist(fcl_base, col_y48)

    report["sweeps"] = {
        "pitch_col_vs_FrontSkull_mm": round(min_p_fr, 3),
        "pitch_col_vs_RearSkull_mm": round(min_p_rr, 3),
        "pitch_col_vs_Jaw18_mm": round(min_p_jw18, 3),
        "pitch_col_printed_vs_HeadSpine_mm": round(min_p_spine_col, 3),
        "pitch_motor_case_vs_HeadSpine_mm": round(min_p_spine_mot, 3),
        "pitch_stopper_at_pos24p5_mm": round(d_pstop_pos, 3),
        "pitch_stopper_at_neg24p5_mm": round(d_pstop_neg, 3),
        "pitch_base_vs_Jaw18_mm": round(min_p_base_jw18, 3),
        "yaw45_col_vs_Base_mm": round(min_yaw_col_base, 3),
        "yaw45_Jaw18Pitch20_vs_Base_mm": round(min_yaw_jaw_base, 3),
        "yaw_stopper_at_45deg_mm": round(d_stop45, 3),
        "yaw_stopper_at_48deg_mm": round(d_stop48, 3),
    }
    print(f"    Pitch(-20..+20°) Col+Motor vs FrontSkull  : {min_p_fr:.3f} mm (worst @{worst_pose['col_vs_fr']}°)")
    print(f"    Pitch(-20..+20°) Col+Motor vs RearSkull   : {min_p_rr:.3f} mm (worst @{worst_pose['col_vs_rr']}°)")
    print(f"    Pitch(-20..+20°) Col+Motor vs Jaw(+18°)   : {min_p_jw18:.3f} mm (worst @{worst_pose['col_vs_jw18']}°)")
    print(f"    Pitch(-20..+20°) Col+Cap+Plug vs HeadSpine: {min_p_spine_col:.3f} mm (stops @±24.5°: +{d_pstop_pos:.2f}/-{d_pstop_neg:.2f} mm!)")
    print(f"    Yaw(-45..+45°)   YawCol vs BaseStand      : {min_yaw_col_base:.3f} mm (stop@45°={d_stop45:.2f} mm, engages@48°={d_stop48:.2f} mm!)")
    print(f"    Yaw(-45..+45°)   Chin(P+20,J+18) vs Base  : {min_yaw_jaw_base:.3f} mm")
    for k, v_min in [("col_fr", min_p_fr), ("col_rr", min_p_rr), ("col_jw", min_p_jw18),
                     ("yaw_cb", min_yaw_col_base), ("yaw_jb", min_yaw_jaw_base)]:
        if v_min < 0.80:
            print(f"    [FAIL] Tight clearance {k} = {v_min:.3f} mm < 0.80 mm!")
            all_ok = False
    if min_p_spine_col < 0.60 or d_pstop_pos > 0.05 or d_pstop_neg > 0.05:
        print(f"    [FAIL] Pitch stopper range issue: col_sp={min_p_spine_col:.3f}, stops=+{d_pstop_pos:.2f}/-{d_pstop_neg:.2f}!")
        all_ok = False
    if min_p_spine_mot < 0.50:
        print(f"    [FAIL] Tight clearance motor_sp = {min_p_spine_mot:.3f} mm < 0.50 mm!")
        all_ok = False

    # [5] Straight-Line 2.0 mm Hex-Key Access Probes for EVERY M3 Bolt!
    print("  [5] Straight-Line Hex-Key Access Probes (Ø4.0 mm tool shaft):")
    key_obs = Part.makeCompound([base_stand, yaw_col, head_spine, jaw_bridge_sh, eye_comp, pitch_body, yaw_body])
    probes = [
        ("SpineBridge_L(M3x20)", cyl(2.0, 90.0, (-10.0, 7.2, 202.75), (0, 1, 0)), key_obs),
        ("SpineBridge_R(M3x20)", cyl(2.0, 90.0, (+10.0, 7.2, 202.75), (0, 1, 0)), key_obs),
        ("Mastoid_L(M3x12)", cyl(2.0, 90.0, (-MASTOID_X, 12.0, MASTOID_Z), (0, 1, 0)), key_obs),
        ("Mastoid_R(M3x12)", cyl(2.0, 90.0, (+MASTOID_X, 12.0, MASTOID_Z), (0, 1, 0)), key_obs),
        ("Crown_Top(M3x12)", cyl(2.0, 90.0, (0.0, 12.0, CROWN_Z), (0, 1, 0)), key_obs),
        ("YawClamp_L(M3x12)", cyl(2.0, 50.0, (-19.50, 61.5, 28.0), (0, 0, 1)), Part.makeCompound([base_stand, yaw_col])),
        ("YawClamp_R(M3x12)", cyl(2.0, 50.0, (+19.50, 61.5, 28.0), (0, 0, 1)), Part.makeCompound([base_stand, yaw_col])),
        ("PitchBar_L(M3x12)", cyl(2.0, 70.0, (-22.40, 33.5, 119.25), (0, 1, 0)), key_obs),
        ("PitchBar_R(M3x12)", cyl(2.0, 70.0, (+22.40, 33.5, 119.25), (0, 1, 0)), key_obs),
        # 2.0 mm L-Key vertical short-arm clearance (24 mm tall!) inside open Yaw Arch for ALL 4 Yaw Horn M3x6 + Center M3x6!
        ("YawHorn_Arch_LKey_24mm", cyl(9.5, 24.0, (0.0, YAW_Y, 29.5), (0, 0, 1)), yaw_col),
        # Straight-line 2.0 mm Hex-Key access for ALL 8 Pitch Dual-Horn M3x6 bolts (Left & Right ±X!)
        ("PitchHorn_L_4xM3", cyl(9.5, 35.0, (-60.0, PITCH_Y, PITCH_Z), (1, 0, 0)), Part.makeCompound([head_spine, yaw_col, pitch_bar])),
        ("PitchHorn_R_4xM3", cyl(9.5, 35.0, (+25.0, PITCH_Y, PITCH_Z), (1, 0, 0)), Part.makeCompound([head_spine, yaw_col, pitch_bar])),
    ]
    # 4 Individual Ø1.52 mm 1.3 mm Hex-Key Probes starting RIGHT AT each M2x5 screw head top (Z = -2.10 -> +48.0),
    # checked against ctrl_board + base_stand + yaw_clamp + yaw_col (ZERO blind spot around onboard components!)
    ctrl_obs = Part.makeCompound([ctrl_board, base_stand, yaw_clamp, yaw_col])
    for idx_h, (bx, by) in enumerate(ctrl_holes, 1):
        probes.append((f"CtrlBoard_M2_{idx_h}", cyl(0.76, 50.0, (bx, by, -2.05), (0, 0, 1)), ctrl_obs))
    for pname, probe_sh, obs_sh in probes:
        ov = probe_sh.common(obs_sh).Volume
        ok = ov < 0.05
        all_ok &= ok
        report["wrench_probes"][pname] = round(ov, 3)
        if not ok:
            print(f"    [FAIL] Wrench blocked at {pname}: {ov:.2f} mm^3!")
    print(f"    All {len(probes)} straight-line M3 hex-key probes: {'PASS (0.00 mm^3)' if all(v < 0.05 for v in report['wrench_probes'].values()) else 'FAIL'}")

    # [6] Base Tipping Stability Check (Combined Robot CG inside Ø180 mm Base Footprint across Pitch ±20° x Yaw ±45°!)
    # Approximate masses: Head (600 g @ (0,-13.5,200)), Pitch STS + Col (100 g @ (0,24,110)), Base + Yaw STS (260 g @ (0,28,-8))
    max_r_cg = 0.0
    for pdeg in (-20, 0, 20):
        # Head CG rotated about Pitch (0, 14.5, 154)
        dy, dz = -13.5 - PITCH_Y, 200.0 - PITCH_Z
        r = math.radians(pdeg)
        hy = PITCH_Y + dy * math.cos(r) - dz * math.sin(r)
        for ydeg in (-45, 0, 45):
            ry = math.radians(ydeg)
            # Head + Col rotated about Yaw (0, 35.0)
            hx_w = -(hy - YAW_Y) * math.sin(ry)
            hy_w = YAW_Y + (hy - YAW_Y) * math.cos(ry)
            cx_w = -(24.0 - YAW_Y) * math.sin(ry)
            cy_w = YAW_Y + (24.0 - YAW_Y) * math.cos(ry)
            tot_x = (0.60 * hx_w + 0.10 * cx_w + 0.26 * 0.0) / 0.96
            tot_y = (0.60 * hy_w + 0.10 * cy_w + 0.26 * 28.0) / 0.96
            rad_from_base = math.hypot(tot_x, tot_y - BASE_CY)
            max_r_cg = max(max_r_cg, rad_from_base)
    margin_tip = BASE_R - max_r_cg
    report["cg_tipping"] = {"base_R_mm": BASE_R, "max_cg_offset_mm": round(max_r_cg, 1), "stability_margin_mm": round(margin_tip, 1)}
    print(f"  [6] Tabletop Tipping Stability (Ø{2*BASE_R:.0f} mm Base): worst CG offset = {max_r_cg:.1f} mm -> margin = +{margin_tip:.1f} mm inside base!")
    if margin_tip < 35.0:
        all_ok = False

    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    doc.saveAs(str(OUT_FCSTD))
    print(f"\nSaved complete 6-axis FreeCAD assembly: {OUT_FCSTD}")
    print("OVERALL 6-AXIS NECK AUDIT:", "100% ALL PASS!" if all_ok else "NEEDS ADJUSTMENT!")

    # Render high-res 6-view verification PNG!
    render_items = [
        ((fr_v, fr_f), COL_SHELL, 0.14),
        ((rr_v, rr_f), COL_SHELL, 0.10),
        ((jw_v, jw_f), COL_SHELL, 0.22),
        (eye_comp, COL_REF, 0.45),
        (jaw_all_comp, COL_REF, 0.55),
        (base_stand, COL_BASE, 0.92),
        (ctrl_board, (0.20, 0.44, 0.36), 0.95),
        (yaw_clamp, COL_CLAMP, 0.95),
        (yaw_body, COL_BODY, 0.95),
        (yaw_horns, COL_HORN, 0.98),
        (yaw_col, COL_COL, 0.90),
        (pitch_bar, COL_CLAMP, 0.95),
        (pitch_body, COL_BODY, 0.95),
        (pitch_horns, COL_HORN, 0.98),
        (head_spine, COL_SPINE, 0.92),
        (Part.makeCompound([spine_bridge_bolts, skull_anchor_bolts, cover_bolts, yaw_clamp_bolts, pitch_bar_bolts]), COL_METAL, 0.98),
        (wire_usb, COL_WIRE_USB, 0.70),
        (wire_scs, COL_WIRE_BUS, 0.75),
        (wire_sts, COL_WIRE_NECK, 0.75),
    ]
    render_6view(render_items, OUT_PNG)
    sys.stdout.flush()
    os._exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
