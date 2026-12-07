"""Generate a FreeCAD chassis preview from the frozen R5 V2 datums and a list of seats."""

import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from math import hypot, isfinite
from pathlib import Path


ROOT = Path(__file__).resolve().parent
FROZEN = ROOT.parent / "reference/interfaces-09-frozen.json"
WALL_MM = 3.0
TAB_MM = 6.0
UP = (0.0, 0.0, 1.0)

# The old shaft collar starts at |X| = 60.06 mm, beyond the frozen 688 centre.
# Its six-millimetre preview preserves the shaft axis. The cross pin is detailed at CAD release.
SHAFT_COLLAR_START_X_MM = 60.06
SHAFT_BORE_ALLOWANCE_MM = 0.3

DEMO = [
    {"id": "demo_bolt", "center_xyz_mm": [-30, -36, 146],
     "into_chassis_xyz": [0, 0, -1], "bore_diameter_mm": 3.6},
    {"id": "demo_bearing", "center_xyz_mm": [31, -30, 134],
     "into_chassis_xyz": [1, 0, 0], "bore_diameter_mm": 10, "depth_mm": 7},
]


@dataclass(frozen=True)
class Seat:
    id: str
    datum: tuple[float, float, float]
    axis: tuple[float, float, float]
    bore_mm: float
    depth_mm: float = TAB_MM
    offset_mm: float = 0.0
    slot_extra_x_mm: float = 0.0


def frozen_seats():
    contents = FROZEN.read_bytes()
    source = json.loads(contents)
    if (source["revision"], source["units"], source["interface_freeze"]["state"]) != (
        "r5-v2-int-chassis-09", "mm", "frozen"
    ):
        raise ValueError("Expected the frozen 09 interface in mm")
    shell = source["shell_to_chassis"]
    seats = [
        Seat(f"shell_boss_{i}", tuple(point), UP, 3.6)
        for i, point in enumerate(shell["boss_seats_xyz_mm"], start=1)
    ]
    pins = shell["alignment_pins"]
    pin_axis = tuple(pins["axis"])
    if pin_axis != UP:
        raise ValueError("The frozen shell pin relief runs along X on a +Z pin")
    for point in pins["centers_xyz_mm"]:
        right = point[0] > 0
        seats.append(Seat("shell_pin_R" if right else "shell_pin_L", tuple(point), pin_axis,
                          pins["diameter_mm"] + .3, slot_extra_x_mm=.9 if right else 0.))

    pitch_axis = tuple(source["coordinate_system"]["pitch_axis"])
    for shaft in source["modules"]["neck"]["attachment"]["axes"]:
        point = tuple(shaft["bearing_center_xyz_mm"])
        outward = tuple(v if point[0] > 0 else -v for v in pitch_axis)
        seats.append(Seat(shaft["name"], point, outward,
                          shaft["shaft_diameter_mm"] + SHAFT_BORE_ALLOWANCE_MM,
                          offset_mm=SHAFT_COLLAR_START_X_MM - abs(point[0])))
    return seats, sha256(contents).hexdigest()


def xyz(value, label):
    if (not isinstance(value, (list, tuple)) or len(value) != 3
            or any(type(n) not in (int, float) or not isfinite(n) for n in value)):
        raise ValueError(f"{label} must have three finite numbers")
    return tuple(float(n) for n in value)


def module_seats(rows, reserved):
    if not isinstance(rows, list):
        raise ValueError("The point input must be a JSON list")
    used = {seat.id for seat in reserved}
    seats = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Every point must be a JSON object")
        name = row.get("id")
        if not isinstance(name, str) or not name.strip() or name in used:
            raise ValueError(f"Empty or duplicate seat id: {name!r}")
        used.add(name)
        point = xyz(row.get("center_xyz_mm"), f"{name}.center_xyz_mm")
        axis = xyz(row.get("into_chassis_xyz"), f"{name}.into_chassis_xyz")
        length = hypot(*axis)
        if length < 1e-9:
            raise ValueError(f"{name}.into_chassis_xyz cannot be zero")
        bore = row.get("bore_diameter_mm")
        depth = row.get("depth_mm", TAB_MM)
        if type(bore) not in (float, int) or not isfinite(bore) or bore <= 0:
            raise ValueError(f"{name}.bore_diameter_mm must be positive")
        if type(depth) not in (float, int) or not isfinite(depth) or depth < WALL_MM:
            raise ValueError(f"{name}.depth_mm must be at least {WALL_MM:g} mm")
        seats.append(Seat(name, point, tuple(n / length for n in axis), bore, depth))
    return seats


def seat_shapes(seat):
    from FreeCAD import Vector
    import Part

    axis = Vector(*seat.axis)
    face = Vector(*seat.datum) + seat.offset_mm * axis
    radius = seat.bore_mm / 2
    extra = seat.slot_extra_x_mm
    outer = Part.makeCylinder(radius + WALL_MM + extra / 2, seat.depth_mm, face, axis)
    height = seat.depth_mm + .2
    if extra:
        base = face + Vector(-extra / 2, 0, -.1)
        bore = Part.makeCylinder(radius, height, base).fuse([
            Part.makeCylinder(radius, height, base + Vector(extra, 0, 0)),
            Part.makeBox(extra, 2 * radius, height, base + Vector(0, -radius, 0)),
        ])
    else:
        bore = Part.makeCylinder(radius, height, face - .1 * axis, axis)
    return face, outer, bore


def build_chassis(fixed, modules):
    from FreeCAD import Vector
    import Part

    seats = [*fixed, *modules]
    pads, bores, faces, middles = [], [], [], []
    for seat in seats:
        axis = Vector(*seat.axis)
        face, pad, bore = seat_shapes(seat)
        faces.append(face)
        middles.append(face + (seat.depth_mm / 2) * axis)
        pads.append(pad)
        bores.append(bore)

    def distance(i, j):
        return (middles[j] - middles[i]).Length

    # Connect the fixed seats first so module requests cannot move their rib layout.
    count_fixed = len(fixed)
    remaining = set(range(1, count_fixed))
    joined = [0]
    edges = []
    while remaining:
        a, b = min(((i, j) for i in joined for j in remaining),
                   key=lambda ij: (distance(*ij), *ij))
        edges.append((a, b))
        joined.append(b)
        remaining.remove(b)
    for j in range(count_fixed, len(seats)):
        edges.append((min(range(count_fixed), key=lambda i: distance(i, j)), j))

    ribs = []
    for a, b in edges:
        delta = middles[b] - middles[a]
        if delta.Length < 1e-6:
            raise ValueError(f"Coincident rib endpoints: {seats[a].id}, {seats[b].id}")
        depth = min(TAB_MM, seats[a].depth_mm, seats[b].depth_mm)
        # Avoid tangent faces where a rib meets the rim of a 6 mm tab.
        radius = max(WALL_MM / 2, depth / 2 - .1)
        ribs.append(Part.makeCylinder(radius, delta.Length, middles[a], delta))

    for i, (seat, pad, bore) in enumerate(zip(seats, pads, bores)):
        wall = pad.cut(bore)
        for j, other in enumerate(bores):
            if i != j and wall.BoundBox.intersect(other.BoundBox) and wall.common(other).Volume > 1e-5:
                raise ValueError(f"Bore {seats[j].id} cuts the 3 mm wall at {seat.id}")
    solid = pads[0].fuse([*pads[1:], *ribs], 1e-5).cut(bores, 1e-5).removeSplitter()
    if not solid.isValid() or len(solid.Solids) != 1 or solid.Volume <= 0:
        raise ValueError("The ribs and seats did not form one valid solid")
    return solid, {
        "fixed_datums_xyz_mm": {seat.id: seat.datum for seat in fixed},
        "pad_faces_xyz_mm": {seat.id: list(face) for seat, face in zip(seats, faces)},
        "ribs": [[seats[a].id, seats[b].id] for a, b in edges],
        "volume_mm3": round(solid.Volume, 3),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--points", type=Path, help="JSON attachment list in neutral assembly coordinates (mm)")
    source.add_argument("--demo", action="store_true", help="build with two synthetic seats")
    source.add_argument("--v5", action="store_true", help="run the section 18 placement and CAD checks")
    source.add_argument("--stage19", action="store_true", help="apply the section 19-2 mounting-seat rules")
    source.add_argument("--stage21", action="store_true", help="route ribs against the two released mesh assemblies")
    parser.add_argument("--correction", type=Path, help="section 19-2 physical-audit correction file")
    parser.add_argument("--out", type=Path,
                        help="output directory inside chassis")
    args = parser.parse_args()
    default = "v6" if args.stage21 else "v5/19-2" if args.stage19 else "v5" if args.v5 else "preview"
    dest = (ROOT / (args.out or default)).resolve()
    if not dest.is_relative_to(ROOT):
        parser.error("--out must resolve inside the chassis folder")
    if args.stage21:
        from subprocess import run

        result = run(["C:/Python312/python.exe", "-B", "-u", str(ROOT/"v6/route21.py"), "--out", str(dest)])
        parser.exit(result.returncode)

    try:
        fixed, digest = frozen_seats()
        if args.v5 or args.stage19:
            from v5.build_frames import run

            run(fixed, digest, dest, stage19=args.stage19, correction=args.correction)
            return
        rows = DEMO if args.demo else json.loads(args.points.read_text(encoding="utf-8-sig"))
        modules = module_seats(rows, fixed)
        solid, report = build_chassis(fixed, modules)
        import MeshPart

        mesh = MeshPart.meshFromShape(Shape=solid, LinearDeflection=.05,
                                      AngularDeflection=.12, Relative=False)
        if not mesh.isSolid():
            raise ValueError("Preview STL is not closed")
        dest.mkdir(parents=True, exist_ok=True)
        solid.exportStep(str(dest / "ChassisPreview.step"))
        mesh.write(str(dest / "ChassisPreview.stl"))
    except (ImportError, KeyError, OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f"{error}\n")

    print(json.dumps({"mode": "demo" if args.demo else "points",
                      "frozen_sha256": digest, "solid_count": len(solid.Solids),
                      "stl_closed": True, **report}, indent=2))


if __name__ == "__main__":
    main()
