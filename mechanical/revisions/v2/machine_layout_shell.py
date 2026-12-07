"""Produce the local clearances from the exported Stage 1 layout."""
from argparse import ArgumentParser
from hashlib import file_digest
from io import BytesIO
import json
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh as tr

from check_layout import ORBIT_RELIEF_ACTORS, RELIEF_ACTORS, Screen, move


ORBIT_BOX = ((-56., -94., 104.), (56., -31., 180.))
JAW_ARM_BOX = ((-55., -29., 56.), (-34., -2., 90.))
BONE_PASSAGE_MARGIN = 0.62
BLINK_NOTCH_MARGIN = 0.50


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def as_solid(mesh, name):
    body = mf.Manifold(mf.Mesh64(np.asarray(mesh.vertices, dtype="d"),
                                 np.asarray(mesh.faces, dtype="Q")))
    if body.is_empty():
        raise ValueError(f"{name}: mesh is not a solid ({body.status()})")
    return body


def mesh_of(body):
    raw = body.to_mesh64()
    return tr.Trimesh(vertices=raw.vert_properties[:, :3], faces=raw.tri_verts,
                      process=False)


def union(solids):
    return mf.Manifold.batch_boolean(solids, mf.OpType.Add)


def region(limits):
    low, high = np.asarray(limits)
    return mf.Manifold.cube(high - low).translate(low)


def swept_hull(vertices, poses, pad):
    travel = np.vstack([move(vertices, pose) for pose in poses])
    return mf.Manifold.hull_points(travel).minkowski_sum(pad)


def bone_passage(screen, actor):
    poses = [pose for _, pose in screen.relief_poses(actor)]
    path = screen.links["swept_paths"].get(actor)
    limits = ORBIT_BOX if actor in ORBIT_RELIEF_ACTORS else JAW_ARM_BOX
    if path:
        points = np.array(path["points_mm"])
        pad = mf.Manifold.sphere(path["radius_mm"] + BONE_PASSAGE_MARGIN, 32)
        tools = [swept_hull(seg, poses, pad) for seg in zip(points, points[1:])]
    else:
        pad = mf.Manifold.sphere(BONE_PASSAGE_MARGIN, 32)
        parts = screen.mesh[actor].split()
        tools = [swept_hull(part.vertices, poses, pad) for part in parts]
    return union(tools) ^ region(limits)


def notch_support(screen, side):
    name = f"OrbitSupport{side}"
    stock = union([as_solid(component, name) for component in screen.mesh[name].split()])
    blade = screen.mesh[f"BlinkLidLink{side}"].convex_hull.vertices
    pad = mf.Manifold.sphere(BLINK_NOTCH_MARGIN, 32)
    poses = [screen.lid_link_pose(side, angle) for angle in range(-1, 92)]
    tool = union([swept_hull(blade, poses[i:i + 9], pad) for i in range(0, len(poses) - 1, 8)])
    remaining = stock - tool
    if len(remaining.decompose()) != 1:
        raise ValueError(f"{name}: notch interrupts the support")
    return stock, remaining


def export_solid(body, path):
    if body.status() != mf.Error.NoError or not body.volume() > 0:
        raise ValueError(f"{path.stem}: invalid subtraction")
    # Binary STL uses float32 coordinates. Remove numerical slivers before
    # checking the closed mesh that FreeCAD will actually read.
    for tolerance in (0.0001, 0.0003, 0.001):
        mesh = mesh_of(body.set_tolerance(tolerance))
        data = tr.exchange.stl.export_stl(mesh)
        written = tr.load_mesh(BytesIO(data), file_type="stl")
        if written.is_volume:
            path.write_bytes(data)
            return {"sha256": digest(path), "faces": len(written.faces),
                    "volume_mm3": round(written.volume, 4), "bounds_mm": written.bounds.tolist()}
    raise ValueError(f"{path.stem}: exported STL is not a closed solid")


def build_relief(directory, output):
    screen = Screen(directory)
    cranium = as_solid(screen.mesh["Cranium"], "Cranium")
    record = {"bone_passage_margin_mm": BONE_PASSAGE_MARGIN,
              "blink_notch_margin_mm": BLINK_NOTCH_MARGIN,
              "cut_boxes_mm": {"orbit": ORBIT_BOX, "jaw_arm": JAW_ARM_BOX},
              "source": {}, "removed_mm3_by_actor": {}, "output": {}}
    tools = []
    for actor in RELIEF_ACTORS:
        tool = bone_passage(screen, actor)
        amount = (cranium ^ tool).volume()
        print(f"{actor}: {amount:.3f} mm³ of cranium in its clearance envelope", flush=True)
        record["removed_mm3_by_actor"][actor] = round(amount, 4)
        tools.append(tool)
    cleared = cranium - union(tools)
    if len(cleared.decompose()) != len(cranium.decompose()):
        raise ValueError("Local passages changed the number of cranium solids")
    record["removed_cranium_mm3"] = round(cranium.volume() - cleared.volume(), 4)
    output.mkdir(parents=True, exist_ok=True)
    record["output"]["Cranium"] = export_solid(cleared, output / "Cranium.stl")
    for side in ("L", "R"):
        name = f"OrbitSupport{side}"
        stock, notched = notch_support(screen, side)
        result = export_solid(notched, output / f"{name}.stl")
        record["output"][name] = {**result, "notch_volume_mm3": round(stock.volume() - notched.volume(), 4)}
    for name in ("Cranium", "OrbitSupportL", "OrbitSupportR", *RELIEF_ACTORS, "BlinkLidLinkL", "BlinkLidLinkR"):
        record["source"][name] = digest(directory / f"{name}.stl")
    (output / "relief.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build_relief(args.export, args.output)
