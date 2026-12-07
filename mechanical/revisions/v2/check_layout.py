"""Measure the packaged Stage 1 layout, including failures against the locked reference."""
from argparse import ArgumentParser
from itertools import product
import json
from math import acos, asin, atan2, cos, degrees, radians, sin, tan
from pathlib import Path
import sys

import fcl
import numpy as np
from scipy.spatial import cKDTree
import trimesh as tr
from trimesh.collision import mesh_to_BVH
from trimesh.ray.ray_pyembree import RayMeshIntersector

X, Y, Z = np.eye(3)
ZERO = np.eye(4)
ORBIT_RELIEF_ACTORS = ("EyeYawArmL", "EyeYawArmR", "EyeTieL", "EyeTieR", "EyePitchLink")
RELIEF_ACTORS = (*ORBIT_RELIEF_ACTORS, "JawArmL")
JAW_STAY_GAP_MM = 0.50


def move(points, matrix):
    return tr.transform_points(np.reshape(points, (-1, 3)), matrix)


def rotation(deg, axis, pivot):
    return tr.transformations.rotation_matrix(radians(deg), axis, pivot)


def rod_pose(start, end, new_start, new_end):
    # Both pivot pins point along X, including when a link has an axial offset.
    neutral = atan2(*(end - start)[:0:-1])
    current = atan2(*(new_end - new_start)[:0:-1])
    aligned = rotation(degrees(current - neutral), X, (0, 0, 0))
    aligned[:3, 3] = new_start - aligned[:3, :3] @ start
    return aligned


def visible_depth(ray_models, origins, look):
    depth = np.full(len(origins), np.inf)
    travel = np.broadcast_to(-look, origins.shape)
    for ray in ray_models:
        points, ids, _ = ray.intersects_location(origins, travel, multiple_hits=False)
        np.minimum.at(depth, ids, (origins[ids] - points) @ look)
    return depth


class Screen:
    def __init__(self, export):
        self.data = data = json.loads((export / "layout-input.json").read_text(encoding="utf-8"))
        self.links = data["linkage"]
        self.mesh = {key: tr.load_mesh(export / f"{key}.stl") for key in data["parts"]}
        self.engine = {}
        self.gap = data["required_gap_mm"]
        self.request = fcl.DistanceRequest(enable_nearest_points=True)
        self.pitch = np.array(data["neck_pitch_pivot"])
        self.base = np.array(data["base_yaw_pivot"])
        self.jaw = np.array(data["jaw_pivot"])
        self.jaw_axis = np.array(data["jaw_axis"])
        self.jaw_drive = data["jaw_drive"]
        self.eyes = np.array(data["eye_centers"])
        self.eye_line = np.array(self.links["eye_pitch_pivot"])
        self.camera = np.array(data["camera_front"])

    def object(self, key, matrix):
        if key not in self.engine:
            self.engine[key] = fcl.CollisionObject(mesh_to_BVH(self.mesh[key]))
        obj = self.engine[key]
        obj.setTransform(fcl.Transform(matrix[:3, :3], matrix[:3, 3]))
        return obj

    def measure(self, a, b, poses):
        least = None
        below = count = 0
        for named, ta, tb in poses:
            result = fcl.DistanceResult()
            gap = max(0., fcl.distance(self.object(a, ta), self.object(b, tb), self.request, result))
            count += 1
            below += gap < self.gap
            if least is None or gap < least[0]:
                locations = np.asarray(result.nearest_points, dtype=float)
                least = gap, named, locations
        gap, named, locations = least
        return {"parts": [a, b], "min_mm": round(gap, 4), "pose_deg": named,
                "points_mm": np.round(locations, 3).tolist(), "samples": count,
                "under_1p5_mm": below, "intersects": gap == 0.}

    def pitch_link(self, angle):
        centre = np.array(self.links["eye_pitch_motor_pivot"])
        start, end = np.array(self.links["eye_pitch_link_pins"])
        target, = move(end, rotation(angle, X, self.eye_line))
        delta = target[1:] - centre[1:]
        radius_vector = start[1:] - centre[1:]
        radius = np.linalg.norm(radius_vector)
        length = np.linalg.norm((end - start)[1:])
        reach = np.linalg.norm(delta)
        term = (radius**2 + reach**2 - length**2) / (2 * radius * reach)
        if abs(term) > 1:
            return None
        bearing, neutral = atan2(*delta[::-1]), atan2(*radius_vector[::-1])
        solutions = [bearing + sign * acos(term) for sign in (-1, 1)]
        angles = [atan2(sin(a - neutral), cos(a - neutral)) for a in solutions]
        horn = degrees(min(angles, key=abs))
        pin, = move(start, rotation(horn, X, centre))
        lever, line = pin[1:] - centre[1:], target[1:] - pin[1:]
        cross = abs(lever[0] * line[1] - lever[1] * line[0])
        transmission = degrees(asin(min(1., cross / (radius * np.linalg.norm(line)))))
        return pin, target, horn, transmission

    def eye_pose(self, side, pitch, yaw):
        return rotation(pitch, X, self.eye_line) @ rotation(yaw, Z, self.eyes[int(side == "R")])

    def eye_tie_pose(self, pitch, yaw):
        axis = self.links["eye_yaw_motor_pivot"]
        pin = np.array(self.links["eye_yaw_motor_pin"])
        offset = move(pin, rotation(yaw, Z, axis))[0] - pin
        return rotation(pitch, X, self.eye_line) @ tr.transformations.translation_matrix(offset)

    def lid_link_pose(self, side, angle):
        start, end = np.array(self.links["blink_links"][side])
        first, = move(start, rotation(angle, X, self.links["blink_shaft_pivot"]))
        second, = move(end, rotation(angle, X, self.eye_line))
        return rod_pose(start, end, first, second)

    def jaw_link_pose(self, angle):
        arm = np.array(self.jaw_drive["throw"])
        grown, = move(self.jaw + arm, rotation(angle, self.jaw_axis, self.jaw))
        return tr.transformations.translation_matrix(grown - (self.jaw + arm))

    def relief_poses(self, actor):
        if actor == "EyePitchLink":
            pins = np.array(self.links["eye_pitch_link_pins"])
            for p in np.linspace(-8, 8, 65):
                case = self.pitch_link(float(p))
                if case is None:
                    raise ValueError(f"Eye pitch link cannot reach {p:g}°")
                yield {"eye_pitch": float(p), "servo_horn": round(case[2], 4)}, rod_pose(*pins, *case[:2])
        elif actor == "JawArmL":
            for j in np.linspace(0, 13, 53):
                yield {"jaw": float(j)}, rotation(j, self.jaw_axis, self.jaw)
        else:
            for p, y in product(np.linspace(-8, 8, 33), range(-20, 21)):
                pose = self.eye_tie_pose(p, y) if actor.startswith("EyeTie") else self.eye_pose(actor[-1], p, y)
                yield {"eye_pitch": float(p), "eye_yaw": y}, pose

    def scoped_clearance(self):
        rows = [
            self.measure(a, "Cranium", ((angles, pose, ZERO) for angles, pose in self.relief_poses(a)))
            for a in RELIEF_ACTORS
        ]
        for side in ("L", "R"):
            rows.append(self.measure("BlinkLidLink" + side, "OrbitSupport" + side, (
                ({"blink": float(j)}, self.lid_link_pose(side, j), ZERO) for j in np.linspace(-1, 91, 185)
            )))
        stay_samples = np.linspace(0, 13, 261)
        row = self.measure("Mandible", "JawStayR", (
            ({"jaw": float(j)}, rotation(j, self.jaw_axis, self.jaw), ZERO) for j in stay_samples
        ))
        # A point on the mandible can move at most its hinge radius times the
        # rotation to the closest 0.05° sample.
        offsets = self.mesh["Mandible"].vertices - self.jaw
        radius = np.linalg.norm(np.cross(offsets, self.jaw_axis), axis=1).max()
        lower = row["min_mm"] - 0.00005 - radius * radians(0.025)
        row.update({"required_mm": JAW_STAY_GAP_MM, "between_samples_lower_bound_mm": round(lower, 4)})
        rows.append(row)
        return {"pairs": rows, "passed": not any(row["intersects"] for row in rows) and lower >= JAW_STAY_GAP_MM}

    def sweep(self):
        results = {"M1": [], "M2": [], "M3": [], "M4": [], "M5": []}

        def fixed():
            yield {}, ZERO, ZERO

        for label, a, b in (
            ("M2", "HeadSpine", "Cranium"),
            ("M2", "CrossHead", "Cranium"), ("M2", "VaultRail", "Cranium"),
            ("M2", "OrbitSupportL", "Cranium"), ("M2", "OrbitSupportR", "Cranium"),
            ("M2", "JawStayL", "Cranium"), ("M2", "JawStayR", "Cranium"),
            ("M3", "ID2EyePitch", "Cranium"), ("M4", "ID3Blink", "Cranium"),
            ("M5", "NoseCameraBoard", "Cranium"), ("M5", "NoseCameraLens", "Cranium"),
            ("M5", "NoseCameraPlug", "Cranium"), ("M5", "NoseCameraCarrier", "Cranium"),
            ("M5", "ID6Jaw", "Cranium"), ("M5", "JawBearing", "Cranium"),
            ("M5", "NoseCameraBoard", "ID1EyeYaw"),
        ):
            results[label].append(self.measure(a, b, fixed()))

        # Relative pitch with the yoke as reference. Yaw cancels for these pairs.
        pitch_samples = range(-15, 7)
        for a, b in (("Cranium", "Yoke07"), ("Cranium", "ID5Pitch"), ("Cranium", "ID5PlugGuide"),
                     ("CrossHead", "Yoke07"), ("HeadSpine", "Yoke07"), ("CrossHead", "ID5Pitch")):
            poses = (({"neck_pitch": p}, rotation(p, X, self.pitch), ZERO) for p in pitch_samples)
            results["M1"].append(self.measure(a, b, poses))
        for a, b in (("YawRotor", "TopDeck"), ("YawRotor", "BearingSeat"), ("Mast", "TopDeck")):
            poses = (({"neck_yaw": y}, rotation(y, Z, self.base), ZERO) for y in range(-55, 56, 5))
            results["M1"].append(self.measure(a, b, poses))
        for a in ("Mandible", "JawArmL", "JawArmR"):
            for b in ("Cranium", "ID6Jaw", "NoseCameraCarrier", "JawStayL", "JawStayR"):
                poses = (({"jaw": j}, rotation(j, self.jaw_axis, self.jaw), ZERO) for j in range(14))
                results["M5"].append(self.measure(a, b, poses))
        for b in ("Cranium", "Mandible", "JawStayL", "NoseCameraCarrier"):
            poses = (({"jaw": j}, self.jaw_link_pose(j),
                      rotation(j, self.jaw_axis, self.jaw) if b == "Mandible" else ZERO)
                     for j in range(14))
            results["M5"].append(self.measure("JawDriveLink", b, poses))
        for a, pivot in (("JawMotorHorn", self.jaw_drive["motor_pivot"]),
                         ("JawDrivenHorn", self.jaw_drive["hinge_crank"])):
            poses = (({"jaw": j}, rotation(j, self.jaw_axis, pivot), ZERO) for j in range(14))
            results["M5"].append(self.measure(a, "Cranium", poses))
        for a, b in (("Mandible", "TopDeck"), ("Mandible", "Yoke07"), ("JawArmR", "ID5PlugGuide"),
                     ("ID6Jaw", "Yoke07")):
            poses = (
                ({"neck_yaw": y, "neck_pitch": p, "jaw": j},
                 (rotation(y, Z, self.base) if b == "TopDeck" else ZERO)
                 @ rotation(p, X, self.pitch)
                 @ (rotation(j, self.jaw_axis, self.jaw) if a != "ID6Jaw" else ZERO), ZERO)
                for y, p, j in product(range(-55, 56, 11) if b == "TopDeck" else (0,),
                                       (-15, -9, -3, 0, 3, 6), (0,) if a == "ID6Jaw" else (0, 3, 6, 9, 13))
            )
            results["M5"].append(self.measure(a, b, poses))

        eye_samples = list(product(range(-8, 9, 4), range(-20, 21, 5)))
        blink_samples = (-1, *range(0, 91, 5), 91)
        for side in ("L", "R"):
            for prefix, b in (("Globe", "Cranium"), ("EyeYawArm", "Cranium"),
                              ("EyeYawArm", "OrbitSupport" + side), ("Globe", "NoseCameraBoard"),
                              ("Pupil", "Cranium")):
                poses = (({"eye_pitch": p, "eye_yaw": y}, self.eye_pose(side, p, y), ZERO)
                         for p, y in eye_samples)
                results["M3"].append(self.measure(prefix + side, b, poses))
            for a, b in (("Lid" + side, "Cranium"), ("BlinkLidLink" + side, "Cranium"),
                         ("BlinkLidLink" + side, "OrbitSupport" + side)):
                poses = (({"blink": j}, self.lid_link_pose(side, j) if a.startswith("Blink")
                          else rotation(j, X, self.eye_line), ZERO) for j in blink_samples)
                results["M4"].append(self.measure(a, b, poses))
            poses = (({"blink": j, "eye_pitch": p, "eye_yaw": y},
                      rotation(j, X, self.eye_line), self.eye_pose(side, p, y))
                     for j, p, y in product(blink_samples, (-8, 0, 8), (-20, 0, 20)))
            results["M4"].append(self.measure("Lid" + side, "Globe" + side, poses))
            poses = (({"blink": j, "eye_pitch": p, "eye_yaw": y},
                      rotation(j, X, self.eye_line), self.eye_pose(side, p, y))
                     for j, p, y in product(blink_samples, (-8, 0, 8), (-20, 0, 20)))
            results["M4"].append(self.measure("Lid" + side, "Pupil" + side, poses))

        for a, b in (("ID1EyeYaw", "Cranium"), ("EyeYawPlate", "Cranium"), ("ID1EyeYaw", "ID3Blink"),
                     ("ID1EyeYaw", "VaultRail"), ("ID1EyeYaw", "ID2EyePitch")):
            poses = (({"eye_pitch": p}, rotation(p, X, self.eye_line), ZERO) for p in range(-8, 9, 1))
            results["M3"].append(self.measure(a, b, poses))
        for key in ("EyeTieL", "EyeTieR"):
            poses = (
                ({"eye_pitch": p, "eye_yaw": y}, self.eye_tie_pose(p, y), ZERO) for p, y in eye_samples
            )
            results["M3"].append(self.measure(key, "Cranium", poses))
        for b in ("Cranium", "ID3Blink", "OrbitSupportR"):
            start, end = np.array(self.links["eye_pitch_link_pins"])
            poses = (
                ({"eye_pitch": p, "servo_horn": round(case[2], 2)},
                 rod_pose(start, end, *case[:2]), ZERO)
                for p in range(-8, 9) if (case := self.pitch_link(p)) is not None
            )
            results["M3"].append(self.measure("EyePitchLink", b, poses))
        for a, b in (("BlinkShaft4", "Cranium"), ("BlinkCrankL", "Cranium"),
                     ("BlinkCrankR", "Cranium"), ("BlinkCrankR", "ID2EyePitch")):
            poses = (({"blink": j}, rotation(j, X, self.links["blink_shaft_pivot"]), ZERO)
                     for j in blink_samples)
            results["M4"].append(self.measure(a, b, poses))
        return results

    def camera_screen(self):
        horizontal = degrees(atan2(0.8, 1.5))
        h, v = np.meshgrid(np.linspace(-horizontal, horizontal, 25), np.linspace(-12., 12., 13))
        directions = np.c_[np.tan(np.radians(h.ravel())), -np.ones(h.size), np.tan(np.radians(v.ravel()))]
        origin = np.tile(self.camera - 0.05 * Y, (len(directions), 1))
        rows = {}
        for angle in (0, 6, 13):
            for name in ("Cranium", "Mandible", "NoseCameraCarrier"):
                mesh = self.mesh[name]
                if name == "Mandible":
                    mesh = mesh.copy().apply_transform(rotation(angle, self.jaw_axis, self.jaw))
                hits = RayMeshIntersector(mesh).intersects_any(origin, directions)
                rows[f"{name}@{angle}"] = int(np.count_nonzero(hits))
        return {"origin_mm": self.camera.tolist(), "horizontal_deg": round(horizontal, 3),
                "vertical_deg": 12., "ray_count": len(directions), "blocked": rows}

    def lid_screen(self):
        rows = []
        skull = RayMeshIntersector(self.mesh["Cranium"])
        for side, pitch, yaw in product(("L", "R"), (-8, 0, 8), (-20, 0, 20)):
            pupil = self.mesh["Pupil" + side].copy().apply_transform(self.eye_pose(side, pitch, yaw))
            lo, hi = pupil.bounds
            zs = np.linspace(lo[2] + 0.02, hi[2] - 0.02, 151)
            origins = np.c_[np.full(151, (lo[0] + hi[0]) / 2), np.full(151, -220.), zs]
            directions = np.broadcast_to(Y, origins.shape)

            def first_hit(ray):
                loc, idx, _ = ray.intersects_location(origins, directions, multiple_hits=False)
                depths = np.full(len(origins), np.inf)
                depths[idx] = loc[:, 1]
                return depths

            pupil_y = first_hit(RayMeshIntersector(pupil))
            skull_y = first_hit(skull)
            in_pupil = np.isfinite(pupil_y)
            row = {"side": side, "eye_pitch_deg": pitch, "eye_yaw_deg": yaw,
                   "screen_vertical_pupil_mm": round((hi[2] - lo[2]) * np.mean(in_pupil), 3)}
            for phase, angle in (("open", 0), ("closed", 91)):
                lid = self.mesh["Lid" + side].copy().apply_transform(rotation(angle, X, self.eye_line))
                lid_y = first_hit(RayMeshIntersector(lid))
                seen = (pupil_y < np.minimum(skull_y, lid_y)) & in_pupil
                covered_by_lid = (lid_y < pupil_y) & in_pupil
                row[phase] = {"visible_pct": round(100 * seen.sum() / in_pupil.sum(), 2),
                              "lid_cover_pct": round(100 * covered_by_lid.sum() / in_pupil.sum(), 2)}
            rows.append(row)
        return rows

    def anatomy_identity(self, source_dir):
        matrix = np.array(self.data["source_to_v2"])
        result = {}
        for key, row in self.data["sources"].items():
            name = row["url"].rsplit("/", 1)[-1]
            path = source_dir / name
            if not path.exists():
                path = source_dir / ("01_Male-" + name)
            source = tr.load_mesh(path)
            scaled = move(source.vertices, matrix)
            reference = "ReferenceCranium" if key == "Cranium" and "ReferenceCranium" in self.mesh else key
            actual = self.mesh[reference]
            error = max(cKDTree(scaled).query(actual.vertices)[0].max(),
                        cKDTree(actual.vertices).query(scaled)[0].max())
            result[key] = {"raw_faces": len(source.faces), "v2_faces": len(actual.faces),
                           "max_roundtrip_mm": round(error, 8), "v2_watertight": actual.is_watertight}
            if len(source.faces) != len(actual.faces) or error > 0.0001:
                raise ValueError(f"Reference was changed: {key} {error:.6f} mm")
        return result

    def summary(self, source_dir):
        anatomy = self.anatomy_identity(source_dir)
        candidate = self.mesh["Mandible"].vertices
        near_middle = candidate[(abs(candidate[:, 0]) <= 8) & (candidate[:, 1] < -80)]
        chin = near_middle[near_middle[:, 2].argmin()]
        down_at_13, = move(chin, rotation(13, self.jaw_axis, self.jaw))
        pitch = {p: (None if (case := self.pitch_link(p)) is None else
                     {"horn_deg": round(case[2], 4), "transmission_deg": round(case[3], 4)})
                 for p in range(-8, 9)}
        print("Screening physical pairs...", flush=True)
        gaps = self.sweep()
        print("Tracing camera and pupil rays...", flush=True)
        result = {**self.data, "checker_versions": {"python": sys.version.split()[0],
                "numpy": np.__version__, "trimesh": tr.__version__, "fcl": fcl.__version__},
                "contents": {"anatomy": anatomy, "sampled_clearance": gaps,
                "camera": self.camera_screen(), "pupil_height": self.lid_screen(),
                "pitch_link": pitch, "chin": {"closed_mm": chin.tolist(),
                "open_13_deg_mm": down_at_13.tolist(),
                "drop_at_13_deg_mm": round(chin[2] - down_at_13[2], 4)},
                "jaw_drive_centre_distance_mm": float(np.linalg.norm(
                    np.subtract(self.jaw_drive["motor_pivot"], self.jaw_drive["hinge_crank"])))}}
        if "ReferenceCranium" in self.mesh:
            print("Checking nine specified pairs and the restored interfaces...", flush=True)
            result["contents"]["scoped_clearance"] = self.scoped_clearance()
            result["contents"]["functional_reference"] = self.functional_reference(gaps)
            print("Comparing the installed exterior to the locked reference...", flush=True)
            result["contents"]["exterior_comparison"] = self.exterior_reference()
        return result

    def functional_reference(self, gaps):
        def jaw_poses():
            return (({"jaw": float(j)}, rotation(j, self.jaw_axis, self.jaw), ZERO)
                    for j in np.linspace(0, 13, 53))

        original = self.measure("Mandible", "ReferenceCranium", jaw_poses())
        physical = self.measure("Mandible", "Cranium", jaw_poses())
        unchanged = (original["min_mm"], original["pose_deg"], original["points_mm"]) == (
            physical["min_mm"], physical["pose_deg"], physical["points_mm"])
        return {"original_jaw_gap": original, "physical_jaw_gap": physical,
                "jaw_nearest_contact_matches": unchanged,
                "yaw_rotor_top_deck": next(row for row in gaps["M1"]
                                           if row["parts"] == ["YawRotor", "TopDeck"]),
                "lid_globe_gaps": [row for row in gaps["M4"] if row["parts"][0].startswith("Lid")
                                   and row["parts"][1].startswith("Globe")]}

    def exterior_reference(self):
        reference = RayMeshIntersector(self.mesh["ReferenceCranium"])
        physical = RayMeshIntersector(self.mesh["Cranium"])
        boxes = self.data["relief"]["cut_boxes_mm"]
        corners = np.array([xyz for box in boxes.values() for xyz in product(*zip(*box))])
        stock = [RayMeshIntersector(self.mesh[name]) for name in (
            "NoseCameraBoard", "NoseCameraCarrier", "NoseCameraLens", "ID3Blink",
            "TopDeck", "Mast", "HeadSpine", "VaultRail",
        )]
        pitch = 0.8
        rows = []
        for az, el in product(range(-180, 180, 30), (-30, -15, 0, 15, 30)):
            a, e = radians(az), radians(el)
            look = np.array((sin(a) * cos(e), -cos(a) * cos(e), sin(e)))
            right = np.array((cos(a), sin(a), 0.))
            up = np.cross(look, right)
            projected = corners @ np.column_stack((right, up))
            lo = np.floor(projected.min(axis=0) / pitch) * pitch
            hi = np.ceil(projected.max(axis=0) / pitch) * pitch
            h, v = np.meshgrid(np.arange(lo[0], hi[0] + pitch, pitch),
                               np.arange(lo[1], hi[1] + pitch, pitch))
            origins = 400 * look + h.ravel()[:, None] * right + v.ravel()[:, None] * up
            cran0 = visible_depth([reference], origins, look)
            cran1 = visible_depth([physical], origins, look)
            for phase, jaw, blink, pitch_eye, yaw in (
                ("neutral", 0, 0, 0, 0), ("open", 13, 0, 8, 20), ("closed_lids", 13, 91, -8, -20),
            ):
                eyes = [RayMeshIntersector(self.mesh["Globe" + side].copy().apply_transform(
                    self.eye_pose(side, pitch_eye, yaw))) for side in ("L", "R")]
                lids = [RayMeshIntersector(self.mesh["Lid" + side].copy().apply_transform(
                    rotation(blink, X, self.eye_line))) for side in ("L", "R")]
                mandible = RayMeshIntersector(self.mesh["Mandible"].copy().apply_transform(
                    rotation(jaw, self.jaw_axis, self.jaw)))
                same = visible_depth([*stock, *eyes, *lids, mandible], origins, look)
                before = np.minimum(cran0, same)
                after = np.minimum(cran1, same)
                b, a = np.isfinite(before), np.isfinite(after)
                mask = b & a
                difference = after[mask] - before[mask]
                changed = np.flatnonzero(mask)[difference > .2]
                positions = origins[changed] - before[changed, None] * look
                rows.append({"azimuth_deg": az, "elevation_deg": el, "pose": phase,
                             "rays": len(origins), "lost_silhouette_rays": int(np.count_nonzero(b & ~a)),
                             "recessed_rays_over_0p2_mm": len(changed),
                             "visible_change_bounds_mm": None if not len(changed) else np.round(
                                 [positions.min(axis=0), positions.max(axis=0)], 3).tolist()})
        return {"grid_mm": pitch, "views": rows,
                "lost_silhouette_rays": sum(row["lost_silhouette_rays"] for row in rows),
                "recessed_rays_over_0p2_mm": sum(row["recessed_rays_over_0p2_mm"] for row in rows),
                "recessed_rays_over_0p2_mm_at_eye_level": sum(row["recessed_rays_over_0p2_mm"]
                                                             for row in rows if abs(row["elevation_deg"]) <= 15)}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("sources", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = Screen(args.export).summary(args.sources)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    rows = [r for rs in result["contents"]["sampled_clearance"].values() for r in rs]
    print(f"Stage 1 screen: {len(rows)} pair checks, {sum(r['samples'] for r in rows)} poses, "
          f"{sum(r['under_1p5_mm'] > 0 for r in rows)} checks below the 1.50 mm target")
