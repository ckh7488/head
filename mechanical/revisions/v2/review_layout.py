"""Check the visible scan surface, the P1S footprint, and pitch load."""
from argparse import ArgumentParser
from itertools import product
import json
from math import radians
from pathlib import Path

import numpy as np
import trimesh as tr
from trimesh.ray.ray_pyembree import RayMeshIntersector

from check_layout import Screen, ZERO, rotation

DENSITY_G_PER_MM3 = 0.00128
BEAD_MM = 0.42
ASSUMED_WALL_LINES = 3
ALPHA_RAD_S2 = radians(214.577)
WARM_B25_NM = 0.105
BUILD_XYZ = np.array((256., 256., 250.))
P2S_BUILD_XYZ = np.array((256., 256., 256.))
BRIM_MM = 5.
SHELL_NAMES = ("CraniumFront", "CraniumRear", "Mandible")


def visible_depth(models, origins, look):
    depth = np.full(len(origins), np.inf)
    direction = np.broadcast_to(-look, origins.shape)
    for ray in models:
        points, ids, _ = ray.intersects_location(origins, direction, multiple_hits=False)
        distance = (origins[ids] - points) @ look
        depth[ids] = np.minimum(depth[ids], distance)
    return depth


def exterior(screen, pitch_mm, quick=False):
    cran_ref = RayMeshIntersector(screen.mesh["ReferenceCranium"])
    cran_physical = [RayMeshIntersector(screen.mesh[k]) for k in SHELL_NAMES[:2]]
    # The same Ø34 neutral eyeballs and open lids are used on both sides of the
    # comparison. This tests material hidden by the installed eye and eye socket.
    eye = [RayMeshIntersector(screen.mesh[k]) for k in ("GlobeL", "GlobeR", "LidL", "LidR")]
    angles = ((a, 0) for a in range(-180, 180, 30)) if quick else [
        (a, e) for a, e in product(range(-180, 180, 30), (-15, 0, 15))
    ]
    angles = tuple(angles)
    reports = []
    for jaw_deg in (0, 13):
        jaw_transform = rotation(jaw_deg, screen.jaw_axis, screen.jaw)
        ref_jaw, new_jaw = [
            RayMeshIntersector(screen.mesh[k].copy().apply_transform(jaw_transform))
            for k in ("ReferenceMandible", "Mandible")
        ]
        master = [cran_ref, ref_jaw, *eye]
        revised = [*cran_physical, new_jaw, *eye]
        for az, el in angles:
            a, e = radians(az), radians(el)
            look = np.array((np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)))
            right = np.array((np.cos(a), np.sin(a), 0.))
            up = np.cross(look, right)
            h, v = np.meshgrid(np.arange(-149., 149.1, pitch_mm), np.arange(-175., 175.1, pitch_mm))
            origins = (np.array((0., 0., 98.)) + 500 * look
                       + h.ravel()[:, None] * right + v.ravel()[:, None] * up)
            before = visible_depth(master, origins, look)
            after = visible_depth(revised, origins, look)
            b_hit, a_hit = np.isfinite(before), np.isfinite(after)
            both = b_hit & a_hit
            diff = before[both] - after[both]
            deeper = np.flatnonzero(both)[diff < -.20]
            if len(deeper):
                witness = (origins[deeper] - before[deeper, None] * look).tolist()
                lo, hi = np.min(witness, axis=0).round(2), np.max(witness, axis=0).round(2)
            else:
                lo = hi = None
            reports.append({"azimuth_deg": az, "elevation_deg": el, "jaw_deg": jaw_deg,
                            "silhouette_pixels_removed": int(np.sum(b_hit & ~a_hit)),
                            "silhouette_pixels_added": int(np.sum(a_hit & ~b_hit)),
                            "front_pixels_recessed_gt_0p2_mm": int(np.sum(diff < -.20)),
                            "front_pixels_advanced_gt_0p2_mm": int(np.sum(diff > .20)),
                            "recessed_original_bounds_mm": None if lo is None else [lo.tolist(), hi.tolist()]})
    return {"grid_mm": pitch_mm, "views": reports,
            "max_removed_silhouette_mm2": max(r["silhouette_pixels_removed"] for r in reports) * pitch_mm**2,
            "max_recessed_visible_mm2": max(r["front_pixels_recessed_gt_0p2_mm"] for r in reports) * pitch_mm**2}


def print_fit(screen):
    rows = {}
    for name in SHELL_NAMES:
        mesh = screen.mesh[name]
        placed = mesh.extents + (2 * BRIM_MM, 2 * BRIM_MM, 0.)
        rows[name] = {"xyz_mm": mesh.extents.round(3).tolist(),
                      "with_5mm_brim_xy_and_z_mm": placed.round(3).tolist(),
                      "remaining_xyz_mm": (BUILD_XYZ - placed).round(3).tolist(),
                      "p2s_remaining_xyz_mm": (P2S_BUILD_XYZ - placed).round(3).tolist(),
                      "fits": bool(np.all(placed <= BUILD_XYZ)),
                      "p2s_fits": bool(np.all(placed <= P2S_BUILD_XYZ)),
                      "watertight": bool(mesh.is_watertight),
                      "volume_cm3": round(abs(mesh.volume) / 1e3, 3)}
    return {"printer_profile_envelope_mm": BUILD_XYZ.tolist(),
            "p2s_printer_profile_envelope_mm": P2S_BUILD_XYZ.tolist(), "parts": rows}


def service_access(screen):
    tools = screen.data.get("tool_paths", {})
    rows = []
    selected = ("CoverHex1", "CoverHex2", "CoverSpanner1", "CoverSpanner2",
                "RearSpanner", "RearSpannerL", "EyeYawJST", "EyePitchJST", "BlinkJST", "CameraBolts")
    for name in selected:
        if name not in tools:
            continue
        tool = tools[name]
        start, seat = np.asarray(tool["from_mm"]), np.asarray(tool["to_mm"])
        with_cover = name.startswith("Cover")
        if not with_cover:
            start[1] = max(start[1], 62.)
        if name.startswith("CoverSpanner"):
            # Open-jaw wrench slides upward. Its 2 mm thickness lies along the
            # bolt axis, so the tool is thinner in Y than its head width.
            screen.mesh[name] = tr.creation.box((9., 2., abs(start[2] - seat[2])))
            screen.mesh[name].apply_translation((start + seat) / 2)
        else:
            screen.mesh[name] = tr.creation.cylinder(radius=tool["diameter_mm"] / 2,
                                                    segment=np.array([start, seat]), sections=32)
        obstacles = ["CraniumFront", "CrossHead", "HeadSpine", "Yoke07"]
        if with_cover:
            obstacles.append("CraniumRear")
        else:
            obstacles.extend(("ID1EyeYaw", "ID2EyePitch", "ID3Blink"))
            if not name.startswith("RearSpanner"):
                obstacles.append("VaultRail")
        cases = [screen.measure(name, b, [({}, ZERO, ZERO)]) for b in obstacles]
        rows.append({"path": name, "from_mm": start.tolist(), "to_mm": seat.tolist(),
                     "diameter_mm": tool["diameter_mm"], "cover_installed": with_cover,
                     "closest": min(cases, key=lambda r: r["min_mm"]),
                     "touches": [r["parts"][1] for r in cases if r["intersects"]]})
    pull = ((.5, 1., 2., 5., *range(10, 71, 5)))
    withdrawal = []
    for name in ("CraniumFront", "CrossHead", "VaultRail", "HeadSpine", "Yoke07", "ID5Pitch",
                 "JawStayL", "JawStayR", "OrbitSupportL", "OrbitSupportR"):
        poses = (({"withdraw_y_mm": y}, tr.transformations.translation_matrix((0, y, 0)), ZERO)
                 for y in pull)
        withdrawal.append(screen.measure("CraniumRear", name, poses))
    return {"tool_cylinders": rows, "rear_withdrawal": withdrawal}


def mass_row(screen, name, mass_g, group, mesh=None):
    m = screen.mesh[name] if mesh is None else mesh
    if m.is_volume:
        center = m.center_mass
        inertia_per_kg = m.moment_inertia[0, 0] / m.volume * 1e-6
    else:
        center = m.bounds.mean(axis=0)
        inertia_per_kg = (m.extents[1]**2 + m.extents[2]**2) / 12e6
    return {"name": name, "mass_g": float(mass_g), "com_mm": center.tolist(),
            "Ixx_cg_kg_m2": float(mass_g / 1e3 * inertia_per_kg), "group": group}


def pitch_mass(screen, infill, sliced):
    rows = []
    for name in SHELL_NAMES:
        mesh = screen.mesh[name]
        v = mesh.volume
        if name in sliced:
            grams, group = sliced[name], "P1S estimated filament, part only"
        else:
            walls = min(v, mesh.area * BEAD_MM * ASSUMED_WALL_LINES)
            grams = (walls + infill * (v - walls)) * DENSITY_G_PER_MM3
            group = "PETG modeled walls + infill"
        rows.append(mass_row(screen, name, grams, group))
    printed = (
        "CrossHead", "HeadSpine", "VaultRail", "OrbitSupportL", "OrbitSupportR", "JawStayL", "JawStayR",
        "GlobeL", "GlobeR", "LidL", "LidR", "EyeTieL", "EyeTieR", "EyeYawArmL", "EyeYawArmR",
        "BlinkLidLinkL", "BlinkLidLinkR", "EyePitchLink", "JawDriveLink", "JawArmL", "JawArmR",
        "NoseCameraCarrier", "JawDrivenHorn", "JawMotorHorn", "EyeYawHornExtension",
    )
    for name in printed:
        mesh = screen.mesh[name]
        # Part envelopes use 60% material. Compound overlap and detailed pockets
        # are unresolved; the multiplier is a placement assumption.
        v = abs(mesh.volume) if abs(mesh.volume) > 1 else float(np.prod(mesh.extents))
        rows.append(mass_row(screen, name, .60 * v * DENSITY_G_PER_MM3, "printed envelope 60%"))
    for name in ("ID1EyeYaw", "ID2EyePitch", "ID3Blink", "ID6Jaw"):
        rows.append(mass_row(screen, name, 18., "ROBOTIS 18 g"))
    for name, grams in (("NoseCameraBoard", 7.), ("NoseCameraLens", 6.),
                        ("NoseCameraPlug", 2.), ("PitchShaftL", 8.),
                        ("PitchShaftR", 14.), ("PitchCoupling", 5.), ("BlinkShaft4", 11.)):
        rows.append(mass_row(screen, name, grams, "catalogue geometry estimate"))
    for name, grams, center in (
        ("Bearing and fastener allowance", 25., (0., -23., 107.)),
        ("Head side cables", 18., (7., -26., 102.)),
    ):
        rows.append({"name": name, "mass_g": grams, "com_mm": list(center),
                     "Ixx_cg_kg_m2": 0., "group": "allowance"})
    return rows


def load_cases(rows, pivot, bounds=(-15., 6.)):
    masses = np.array([r["mass_g"] for r in rows]) / 1e3
    centers_mm = np.array([r["com_mm"] for r in rows])
    locations = (centers_mm - pivot) / 1000.
    inertia = np.sum(np.array([r["Ixx_cg_kg_m2"] for r in rows])
                     + masses * np.sum(locations[:, 1:]**2, axis=1))
    angles = np.linspace(*bounds, 211)
    yz = np.average(locations[:, 1:], axis=0, weights=masses)
    p = np.radians(angles)
    torque = -masses.sum() * 9.80665 * (yz[0] * np.cos(p) - yz[1] * np.sin(p))
    maxcase = int(np.argmax(abs(torque)))
    return {"pivot_mm": list(pivot), "mass_kg": float(masses.sum()),
            "com_mm": np.average(centers_mm, axis=0, weights=masses).tolist(),
            "com_relative_mm": (np.average(centers_mm, axis=0, weights=masses) - pivot).tolist(),
            "Ixx_kg_m2": float(inertia),
            "static_at_zero_Nm": float(-masses.sum() * 9.80665 * yz[0]),
            "static_peak_Nm": float(abs(torque[maxcase])), "static_peak_at_deg": float(angles[maxcase]),
            "acceleration_Nm": float(inertia * ALPHA_RAD_S2),
            "peak_gravity_plus_acceleration_Nm": float(abs(torque[maxcase]) + inertia * ALPHA_RAD_S2)}


def estimate_pitch(screen, sliced):
    rows = pitch_mass(screen, .15, sliced)
    pivot = screen.pitch
    datum = load_cases(rows, pivot)
    center = np.asarray(datum["com_mm"])
    mass = datum["mass_kg"]
    # Balance neutral at a rear mounting point, then evaluate all pitch angles.
    ballast_at = np.array((0., 104., 132.))
    ballast_mass = max(0., mass * (pivot[1] - center[1]) / (ballast_at[1] - pivot[1]))
    balanced = load_cases(rows + [{"name": "Counterweight", "mass_g": ballast_mass * 1e3,
                                  "com_mm": ballast_at.tolist(), "Ixx_cg_kg_m2": 0.}], pivot)
    near_y = pivot.copy()
    near_y[1] = center[1] + (center[2] - pivot[2]) * np.tan(radians(4.5))
    lifted = np.array((pivot[0], center[1] + 18. * np.tan(radians(4.5)), center[2] - 18.))
    return {"rows": rows, "nominal": datum, "rear_balance_neutral": balanced,
            "rear_weight_g": float(ballast_mass * 1.e3), "rear_weight_location_mm": ballast_at.tolist(),
            "shift_y_only": load_cases(rows, near_y), "shift_y_and_z": load_cases(rows, lifted),
            "abs_angular_acceleration_deg_s2": 214.577, "b25_warm_example_Nm": WARM_B25_NM,
            "static_sensitivity": {str(x): load_cases(pitch_mass(screen, x, {}), pivot)
                                   for x in (.10, .15, .25)},
            "assumptions": {"petg_g_per_mm3": DENSITY_G_PER_MM3, "bead_mm": BEAD_MM,
                            "wall_lines": ASSUMED_WALL_LINES, "nominal_infill": .15}}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("cad", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--filament-grams", type=Path)
    parser.add_argument("--clearance", type=Path, help="Merge evidence checked against the same saved CAD")
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    screen = Screen(args.cad)
    sliced = json.loads(args.filament_grams.read_text()) if args.filament_grams else {}
    result = {"cad_sha256": screen.data["cad_sha256"], "print_fit": print_fit(screen),
              "pitch_load": estimate_pitch(screen, sliced), "service": service_access(screen)}
    print("P1S bounds and pitch estimate computed", flush=True)
    result["exterior"] = exterior(screen, .90 if args.quick else .65, args.quick)
    print("Exterior maximum silhouette removal:", result["exterior"]["max_removed_silhouette_mm2"], flush=True)
    if args.clearance:
        report = json.loads(args.clearance.read_text(encoding="utf-8"))
        if result.pop("cad_sha256") != report["cad_sha256"]:
            raise ValueError("Clearance report belongs to a different CAD file")
        report["contents"].update(result)
        result = report
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
