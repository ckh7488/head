"""Build the R5 V2 Stage 1 placement document in FreeCAD (dimensions in mm).

The source directory must contain the two unmodified BoneHub STLs. With
--export, write the exact meshes in the layout for the separate fit screen.
"""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from math import atan2, degrees
from pathlib import Path

import FreeCAD as App
import Mesh
import Part
import numpy as np

from physics.export_cad import tessellate, world_mesh, world_shape

ROOT = Path(__file__).resolve().parent
REV = ROOT / "revisions/v2"
B26 = ROOT / "revisions/b26/R5-B26-Assembly.FCStd"
B26_HASH = "2a50f5a128e886066cbee5a17bb285c53e91470169ff114774c941640e6bced0"
BONEHUB = (
    "https://huggingface.co/datasets/BoneHub/visible-human-3d-models"
    "/resolve/9cdfccfc74a42ea657c2adf055513e6371239f49"
    "/visible_human_3d_models/CT/Mesh/01_Male/SKULL/"
)
SOURCES = {
    "Cranium": ("SKULL_CRANIAL_MAXILLA.stl",
                "cbd75bace69d687d5cddf2fb9550818614ad277c692351ed747eaca426d487c5"),
    "Mandible": ("SKULL_MANDIBLE.stl",
                 "8095c784bf179f4daf4d979952840a12dfc2f150c5ae2901e2a682214e373e6f"),
}
SCALE = 1.30
LID_SCALE = 1.048
ANCHOR = np.array((0., 0., 112.))
BASE_YAW = np.array((0., 36., -108.))
NECK = np.array((0., 36., 33.))
EYES = np.array(((-42., -99., 119.), (42., -99., 119.)))
OLD_EYES = np.array(((-34., -39., 119.), (34., -39., 119.)))
JAW = np.array((0., -8., 79.5))
JAW_DIR = np.array((132.5, 2.5, -9.0))
JAW_DIR /= np.linalg.norm(JAW_DIR)
JAW_MOTOR_SHIFT = np.array((12., -12., -43.))
JAW_CRANK_PHASE = -165.
CAMERA = np.array((0., -101., 93.))
GAP = 1.50
MOTIONS = {"neck_yaw": [-55., 55.], "neck_pitch": [-15., 6.],
           "eye_yaw": [-20., 20.], "eye_pitch": [-8., 8.],
           "lid": [-1., 91.], "jaw": [0., 13.]}
COLORS = {
    "base": (0.45, 0.51, 0.59), "frame": (0.16, 0.35, 0.45),
    "motor": (0.10, 0.17, 0.24), "stock": (0.65, 0.72, 0.77),
    "eye": (0.89, 0.93, 0.93), "iris": (0.18, 0.49, 0.51),
    "lid": (0.16, 0.50, 0.61), "jaw": (0.78, 0.55, 0.37),
    "board": (0.27, 0.57, 0.42), "bone": (0.87, 0.84, 0.76),
    "axis": (0.25, 0.38, 0.51), "access": (0.73, 0.39, 0.16),
}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def vector(point):
    return App.Vector(*map(float, point))


def transform(matrix):
    return App.Matrix(*np.asarray(matrix, dtype=float).ravel())


def translation(offset):
    return App.Placement(vector(offset), App.Rotation())


def rod(start, end, radius):
    a, b = vector(start), vector(end)
    return Part.makeCylinder(radius, (b - a).Length, a, b - a)


def bent_rod(points, radius):
    segments = [rod(a, b, radius) for a, b in zip(points, points[1:])]
    joints = [Part.makeSphere(radius, vector(p)) for p in points[1:-1]]
    return Part.makeCompound(segments + joints)


def box(low, high):
    return Part.makeBox(*map(float, np.subtract(high, low)), vector(low))


def bounds(geometry):
    b = geometry.BoundBox
    return [[b.XMin, b.YMin, b.ZMin], [b.XMax, b.YMax, b.ZMax]]


def bone_path(directory, source_name, expected):
    options = (directory / source_name, directory / f"01_Male-{source_name}")
    source = next((path for path in options if path.is_file()), options[0])
    if digest(source) != expected:
        raise ValueError(f"Unexpected source hash for {source.name}")
    return source


def source_transform():
    record = json.loads((ROOT / "inputs/anatomy/registration.json").read_text(encoding="utf-8"))
    affine = np.asarray(record["cranium_source_to_r5"])
    original_anchor = np.linalg.solve(affine[:3, :3], ANCHOR - affine[:3, 3])
    u, _, vt = np.linalg.svd(affine[:3, :3])
    rotation = u @ vt
    if not np.isclose(np.linalg.det(rotation), 1):
        raise ValueError("Reference must be aligned with a proper rotation")
    matrix = np.eye(4)
    matrix[:3, :3] = SCALE * rotation
    matrix[:3, 3] = ANCHOR - SCALE * rotation @ original_anchor
    return original_anchor, matrix


class Layout:
    def __init__(self, document, baseline, export):
        self.doc = document
        self.baseline = baseline
        self.export = export
        self.rows = {}
        self.groups = {}
        for key, label in (
            ("M1", "M1   Base and neck"), ("M2", "M2   Head frame"),
            ("M3", "M3   Eyes"), ("M4", "M4   Eyelids"),
            ("M5", "M5   Jaw and nose camera"), ("Ref", "Locked anatomy"),
            ("Axes", "Axes and optical direction"),
            ("Service", "Tool and connector access from service side"),
            ("Openings", "Candidate splits and internal passages"),
            ("Witness", "Comparison poses"),
        ):
            group = document.addObject("App::DocumentObjectGroup", key)
            group.Label = label
            self.groups[key] = group

    def add(self, group, name, label, geometry, motion, color,
            origin=None, opacity=100, visible=True, solid=True, mapping=None):
        is_mesh = isinstance(geometry, Mesh.Mesh)
        obj = self.doc.addObject("Mesh::Feature" if is_mesh else "Part::Feature", name)
        self.groups[group].addObject(obj)
        obj.Label = label
        if is_mesh:
            obj.Mesh = geometry
        else:
            obj.Shape = geometry
        obj.addProperty("App::PropertyString", "Motion", "Layout").Motion = motion
        if origin:
            obj.addProperty("App::PropertyString", "B26Object", "Layout").B26Object = origin
        if obj.ViewObject:
            if solid or is_mesh:
                obj.ViewObject.ShapeColor = COLORS[color]
                obj.ViewObject.Transparency = 100 - opacity
                if not is_mesh:
                    obj.ViewObject.DisplayMode = "Flat Lines"
                    obj.ViewObject.LineColor = tuple(c * 0.58 for c in COLORS[color])
            else:
                obj.ViewObject.LineColor = COLORS[color]
                obj.ViewObject.LineWidth = 2.0
            obj.ViewObject.Visibility = visible
        if solid:
            self.rows[name] = {"label": label, "module": group, "motion": motion,
                               "b26": origin, "color": color,
                               "b26_transform": mapping}
        return obj

    def copy(self, group, name, origin, motion, shift=(0., 0., 0.), color="stock",
             placement=None, opacity=100):
        source = self.baseline.getObject(origin)
        rigid = placement if placement is not None else translation(shift)
        is_mesh = source.TypeId == "Mesh::Feature"
        geometry = world_mesh(source) if is_mesh else world_shape(source)
        if is_mesh:
            geometry.transform(rigid.toMatrix())
        else:
            geometry.Placement = rigid.multiply(geometry.Placement)
        matrix = np.array(rigid.toMatrix().A).reshape(4, 4)
        self.add(group, name, source.Label, geometry, motion, color, origin,
                 opacity=opacity, mapping=matrix.tolist())

    def copy_group(self, group, motion, shift, items):
        for name, source, color in items:
            self.copy(group, name, source, motion, shift, color)

    def center(self, origin):
        obj = self.baseline.getObject(origin)
        return np.array(list(world_shape(obj).BoundBox.Center))

    def guide(self, group, name, label, points, visible):
        wire = Part.makePolygon([vector(p) for p in points])
        return self.add(group, name, label, wire, "guide",
                        "axis" if group == "Axes" else "access", visible=visible, solid=False)

    def shaft_axis(self, name, label, at, direction, half_length):
        self.guide("Axes", name, label,
                   (at - half_length * np.asarray(direction),
                    at + half_length * np.asarray(direction)), True)

    def approach(self, name, label, seat, outward, length, diameter):
        # Guides show the entry end and arrowhead at the seat. Diameter is the
        # reserved straight tool cylinder used for packaging, in millimetres.
        seat, direction = np.asarray(seat), np.asarray(outward)
        lateral = np.cross(direction, (0., 0., 1.))
        if np.linalg.norm(lateral) < 0.1:
            lateral = np.array((1., 0., 0.))
        start = seat + length * direction
        points = (start, seat, seat + 5 * direction + 2 * lateral,
                  seat, seat + 5 * direction - 2 * lateral)
        guide = self.guide("Service", name, label, points, False)
        guide.addProperty("App::PropertyLength", "ReserveDiameter", "Layout").ReserveDiameter = diameter

    def write_meshes(self, document):
        self.export.mkdir(parents=True, exist_ok=True)
        for name, record in self.rows.items():
            obj = document.getObject(name)
            mesh = world_mesh(obj) if obj.TypeId == "Mesh::Feature" else tessellate(world_shape(obj))
            mesh.write(str(self.export / f"{name}.stl"))
            record["bounds_mm"] = bounds(mesh)


def anatomy(layout, source_dir, matrix, relief):
    for name, (filename, expected) in SOURCES.items():
        scan = Mesh.Mesh(str(bone_path(source_dir, filename, expected)))
        scan.transform(transform(matrix))
        if name == "Cranium" and relief:
            layout.add("Ref", "ReferenceCranium", "Cranium · BoneHub 1.30× (locked reference)",
                       scan, "reference", "bone", opacity=44, visible=False)
            scan = Mesh.Mesh(str(relief / "Cranium.stl"))
        label = ("Cranium · BoneHub 1.30× with internal link passages" if name == "Cranium" and relief
                 else f"{name} · BoneHub 1.30× (locked reference)")
        layout.add("Ref", name, label, scan, "jaw" if name == "Mandible" else "head",
                   "jaw" if name == "Mandible" else "bone", opacity=44)
        if name == "Mandible":
            opened = scan.copy()
            motion = App.Placement(App.Vector(), App.Rotation(vector(JAW_DIR), MOTIONS["jaw"][1]),
                                   vector(JAW))
            opened.transform(motion.toMatrix())
            layout.add("Witness", "JawOpened", "Lower jaw at +13°", opened,
                       "guide", "jaw", opacity=24, visible=False, solid=False)
    layout.guide("Openings", "RearSplit", "Rear cover split study · Y=+72 at centre",
                 ((-78, 72, 95), (-78, 72, 171), (-49, 72, 212), (0, 72, 232),
                  (49, 72, 212), (78, 72, 171), (78, 72, 95)), False)
    layout.guide("Openings", "BasePassage", "Neck passage study · 24 × 32 at the base",
                 ((-12, 20, 58), (-12, 52, 58), (12, 52, 58), (12, 20, 58), (-12, 20, 58)),
                 False)


def neck_and_frame(layout):
    base_shift = BASE_YAW - (0., 0., -43.)
    neck_shift = NECK - ANCHOR
    layout.copy_group("M1", "base", base_shift, (
        ("Base", "Part000", "base"), ("BearingSeat", "Part001", "base"),
        ("YawBearing6816", "Part006", "stock"),
        ("YawBracketL", "Part008", "base"), ("YawBracketR", "Part009", "base"),
        ("ID4Yaw", "Part017", "motor"), ("HubA5", "HubPCB", "board"),
        ("OpenRB", "Part069", "board"), ("OpenRBUSB", "OpenRBUSB", "stock"),
        ("PowerService", "A4XT60ExternalSocket", "stock"),
        *[(f"A5{key}", f"HubBody{key}", "stock") for key in ("J1", "J2", "J3", "J4", "J5", "J6", "J7", "J8")],
        ("A5Plug5V", "A4J1FemaleEnvelope", "stock"), ("A5Plug12V", "A4J2FemaleEnvelope", "stock"),
    ))
    layout.copy("M1", "TopDeck", "Part002", "base", base_shift, "base")
    layout.copy("M1", "YawRotor", "Part007", "pan", base_shift, "frame")
    layout.copy_group("M1", "pan", neck_shift, (
        ("Yoke07", "Part011", "frame"), ("PitchBearingL688", "Part012", "stock"),
        ("PitchBearingR688", "Part014", "stock"), ("ID5Pitch", "Part018", "motor"),
        ("ID5PlugGuide", "ID5EHKeeper", "stock"),
    ))
    layout.copy_group("M2", "head", neck_shift, (
        ("PitchShaftL", "Part013", "stock"), ("PitchShaftR", "Part015", "stock"),
        ("PitchCoupling", "Part016", "stock"),
    ))
    layout.add("M1", "Mast", "Mast placement · wall and cable channel to design",
               box((-19, 48, BASE_YAW[2] + 14), (19, 68, NECK[2] - 45)),
               "pan", "frame")
    # The two cheeks sit outside the yoke. The bridge returns through the clear
    # strip above the pitch motor and below the occipital bone.
    cheeks = []
    for low, high in ((-68, -62), (62, 68)):
        cheek = box((low, 28.5, 25.5), (high, 76, 47))
        cheeks.append(cheek.cut(rod((low - 1, 36, 33), (high + 1, 36, 33), 4.1)))
    rear = box((-67, 71, 42), (67, 78, 47))
    rear_riser = box((-5, 71, 45), (5, 77, 53))
    bridge = box((-5, 36, 50), (5, 76, 55))
    layout.add("M2", "CrossHead", "Head cross bar and outboard pitch shaft cheeks",
               Part.makeCompound([rear, rear_riser, bridge, *cheeks]), "head", "frame")
    layout.add("M2", "HeadSpine", "Head frame through foramen magnum · D18 space",
               rod((0, 36, 53), (0, 36, 145), 9.0), "head", "frame")
    layout.add("M2", "VaultRail", "Rear mount rail · open M3 seats to design",
               box((-36, 29, 143), (36, 49, 151)), "head", "frame")
    layout.guide("Service", "CableRun", "Camera harness · routing study with open rear cover",
                 (CAMERA + (7, 34, -10), (19, -31, 76), (15, 8, 83),
                  (8, 32, 71), (8, 38, 54), (9, 53, -13),
                  (9, 51, BASE_YAW[2] + 15), (30, 102, BASE_YAW[2] - 20)), False)
    layout.approach("BottomSocket", "Base feet · M3 2.5 mm hex key from below",
                    (22, 52, BASE_YAW[2] - 23), (0, 0, -1), 42, 2.5)
    layout.approach("BaseSpanner", "Base feet · 5.5 mm nut socket from above",
                    (22, 52, BASE_YAW[2] - 12), (0, 0, 1), 36, 8.4)
    layout.approach("YawPlug", "ID4 JST · lateral access before top deck",
                    (-13, 56, BASE_YAW[2] - 19), (-1, 0, 0), 28, 9)
    layout.approach("PitchPlug", "ID5 JST · approach from rear",
                    (15, 58, NECK[2] - 13), (0, 1, 0), 35, 9)
    layout.approach("RearSpanner", "Head rail · M3 socket from rear cover",
                    (26, 49, 147), (0, 1, 0), 48, 8.4)
    layout.shaft_axis("YawAxis", "Neck yaw ±55° about +Z", BASE_YAW, (0, 0, 1), 31)
    layout.shaft_axis("NeckPitchAxis", "Neck pitch −15°…+6° about +X", NECK, (1, 0, 0), 70)


def eye_and_blink(layout, rig, relief):
    eye_shift = EYES - OLD_EYES
    wrist = EYES.mean(axis=0)
    common = eye_shift.mean(axis=0)
    yaw_axis = np.array((-5.8, 10., 169.))
    yaw_offset = yaw_axis - rig["eye_yaw"]["pivot_mm"]
    pitch_axis = np.array((46., -30., 169.))
    pitch_offset = pitch_axis - rig["eye_pitch"]["servo_axis_mm"]
    layout.copy_group("M3", "eye_pitch", yaw_offset, (
        ("ID1EyeYaw", "Part038", "motor"), ("EyeYawPlate", "Part039", "frame"),
    ))
    layout.copy_group("M3", "eye_yaw_horn", yaw_offset, (
        ("EyeYawHorn", "Part040", "stock"), ("EyeYawHornPin", "EyeYawDrivePivot", "stock"),
    ))
    layout.copy_group("M3", "head", pitch_offset, (
        ("ID2EyePitch", "Part041", "motor"), ("EyePitchPlate", "Part042", "frame"),
    ))
    layout.copy_group("M3", "eye_pitch_horn", pitch_offset, (
        ("EyePitchHorn", "Part043", "stock"), ("EyePitchHornPin", "EyePitchLinkHornPin", "stock"),
    ))
    yaw_pin = layout.center("EyeYawDrivePivot") + yaw_offset
    pitch_motor_pin = layout.center("EyePitchLinkHornPin") + pitch_offset
    pitch_cradle_pin = layout.center("EyePitchLinkCradlePin") + common
    pitch_cradle_pin[0] = 29.
    pitch_points = np.array((pitch_motor_pin, (27., -57., 124.), pitch_cradle_pin))
    layout.add("M3", "EyePitchLink", "Eye pitch link · rear orbital path",
               bent_rod(pitch_points, 2.), "eye_pitch_link", "frame")
    layout.add("M3", "EyePitchCradlePin", "Eye pitch cradle link pin · D2",
               rod(pitch_cradle_pin + (-2, 0, 0), pitch_cradle_pin + (2, 0, 0), 1),
               "eye_pitch", "stock")
    blink_shift = common + (0., 44., 0.)
    layout.copy_group("M4", "head", blink_shift, (
        ("ID3Blink", "Part045", "motor"), ("BlinkMotorPlate", "Part046", "frame"),
        ("BlinkBearingL", "Part050", "stock"), ("BlinkBearingR", "Part052", "stock"),
    ))
    layout.copy("M4", "BlinkHorn", "Part047", "blink_horn", blink_shift)
    layout.copy_group("M4", "blink_shaft", blink_shift, (
        ("BlinkShaft4", "Part048", "stock"), ("BlinkCrankL", "Part053", "stock"),
        ("BlinkCrankDrive", "Part054", "stock"), ("BlinkCrankR", "Part055", "stock"),
    ))
    layout.copy("M4", "BlinkDriveLink", "Part056", "blink_drive_link", blink_shift, "lid")
    shaft = np.array((0., *rig["blink"]["shaft_yz_mm"])) + blink_shift
    blink_axis = np.array((0., *rig["blink"]["servo_yz_mm"])) + blink_shift
    tie_ends, blink_links, swept_paths = [], {}, {}
    swept_paths["EyePitchLink"] = {"points_mm": pitch_points.tolist(), "radius_mm": 2.}
    for i, side in enumerate(("L", "R")):
        left = i == 0
        sign = -1 if left else 1
        eye, shift = EYES[i], eye_shift[i]
        layout.copy_group("M3", f"eye_{side}", shift, (
            (f"Globe{side}", "Part029" if left else "Part033", "eye"),
            (f"Iris{side}", "Part030" if left else "Part034", "iris"),
            (f"Pupil{side}", "Part031" if left else "Part035", "motor"),
        ))
        # Enlarge the lid envelope about its eye centre. Keep the common hinge
        # line; the two D2 hardware pins are translated axially without scaling.
        lid_source = "Part078" if left else "Part079"
        lid_matrix = np.diag((LID_SCALE, LID_SCALE, LID_SCALE, 1.))
        lid_matrix[:3, 3] = eye - LID_SCALE * OLD_EYES[i]
        lid = world_mesh(layout.baseline.getObject(lid_source))
        lid.transform(transform(lid_matrix))
        layout.add("M4", f"Lid{side}", f"Lid {side} · enlarged envelope with new hinge seat",
                   lid, "lid", "lid", lid_source, mapping=lid_matrix.tolist())
        lids = ("Part058", "Part061") if left else ("Part059", "Part062")
        for index, source in enumerate(lids, start=1):
            pin_slide = (LID_SCALE - 1) * (layout.center(source)[0] - OLD_EYES[i][0])
            layout.copy("M4", f"LidHinge{side}{index}", source, "head", shift + (pin_slide, 0, 0))
        bearing = f"EyePitchBearing{side}"
        bearing_shift = common.copy()
        target_x = sign * 60.
        bearing_shift[0] += target_x - layout.center(bearing)[0]
        layout.copy("M3", bearing, bearing, "head", bearing_shift)
        layout.copy("M3", f"EyePitchPin{side}", "Part026" if left else "Part028",
                    "eye_pitch", bearing_shift)
        layout.copy("M3", f"EyeYawPin{side}", "Part032" if left else "Part036", "eye_pitch", shift)
        # Use the lug already on the back of the B26 globe. The servo and both
        # globe cranks retain the same 13.5 mm planar throw.
        pin = np.array((*(eye[:2] + (yaw_pin - yaw_axis)[:2]), eye[2]))
        base = pin + (0., 0., -4.55)
        tie_ends.append(pin.tolist())
        layout.add("M3", f"EyeYawArm{side}", "Eye yaw follower at the rear globe lug",
                   Part.makeCompound([rod(base - (0., 0., 4.), base, 1.), rod(base, pin, 2.)]),
                   f"eye_{side}", "frame")
        tie_name = f"EyeTie{side}"
        # The two branches move together. Only the left branch carries the
        # common return from their junction to the stock horn.
        junction = (8., -62., 149.)
        tie_points = np.array(([pin, (10., -78., 122.), junction, (8., 10., 158.), yaw_pin]
                               if left else [pin, (10., -74., 128.), junction]))
        swept_paths[tie_name] = {"points_mm": tie_points.tolist(), "radius_mm": 1.65}
        layout.add("M3", tie_name, "Eye yaw tie link · rear orbital path",
                   bent_rod(tie_points, 1.65), "eye_yaw_tie", "frame")
        elbow = (sign * 58, -29, 149)
        support_name = f"OrbitSupport{side}"
        support = (Mesh.Mesh(str(relief / f"{support_name}.stl")) if relief else
                   bent_rod([(target_x, *wrist[1:]), (sign * 64., -84., 126.),
                             elbow, (sign * 33, 29, 147)], 4.5))
        layout.add("M2", support_name, "Fixed orbit support with lid-link clearance",
                   support, "head", "frame")
        upper = layout.center(f"BlinkPivotUpper{side}") + blink_shift
        lower = layout.center(f"BlinkPivotLower{side}") + shift
        lower[0] = eye[0] + LID_SCALE * (lower[0] - eye[0])
        blink_links[side] = [upper.tolist(), lower.tolist()]
        layout.add("M4", f"BlinkLidLink{side}", "Short lid link · new axial offset",
                   rod(upper, lower, 2.5), "blink_lid_link", "lid")
        layout.shaft_axis(f"EyeYawAxis{side}", "Eye yaw ±20° about local +Z", eye, (0, 0, 1), 21)
        layout.approach(f"OrbitalTool{side}", "Lid and bearing access before fitting face",
                        (target_x, wrist[1], wrist[2]), (sign, 0, 0), 29, 5.5)
        layout.guide("Openings", f"OrbitPassage{side}", "Rear orbital linkage passage study",
                     ((eye[0] - 5, -60, 114), (eye[0] - 5, -60, 139),
                      (eye[0] + 5, -60, 139), (eye[0] + 5, -60, 114),
                      (eye[0] - 5, -60, 114)), False)
    layout.approach("EyeYawJST", "ID1 JST from rear service opening",
                    (9, 21, 154), (0, 1, 0), 32, 8)
    layout.approach("EyePitchJST", "ID2 JST from rear service opening",
                    (39, -19, 160), (0, 1, 0), 28, 8)
    layout.approach("BlinkJST", "ID3 JST from rear service opening",
                    (-12, -19, 182), (0, 1, 0), 34, 8)
    layout.shaft_axis("EyePitchAxis", "Shared eye pitch ±8° and lid hinges", wrist, (1, 0, 0), 69)
    layout.shaft_axis("BlinkShaftAxis", "B26 Ø4 shared blink shaft", shaft, (1, 0, 0), 57)
    return {"eye_pitch_pivot": wrist.tolist(), "eye_yaw_motor_pivot": yaw_axis.tolist(),
            "eye_yaw_motor_pin": yaw_pin.tolist(), "eye_tie_ends": tie_ends,
            "eye_pitch_motor_pivot": pitch_axis.tolist(),
            "eye_pitch_link_pins": [pitch_motor_pin.tolist(), pitch_cradle_pin.tolist()],
            "blink_horn_pivot": blink_axis.tolist(), "blink_shaft_pivot": shaft.tolist(),
            "blink_links": blink_links, "blink_phase_deg": rig["blink"]["phase_deg"],
            "blink_radius_mm": rig["blink"]["radius_mm"], "swept_paths": swept_paths}


def jaw_and_camera(layout):
    align = App.Rotation(App.Vector(1, 0, 0), vector(JAW_DIR))
    rotate = App.Placement(vector(JAW), align).multiply(translation((0, 9, -92)))
    for name, old, action, color, shift in (
        ("JawBearing", "Jaw_MR104ZZ_jaw_right", "head", "stock", (8, 0, 0)),
        ("JawBearingPin", "Jaw_Pin_jaw_4x10", "jaw", "stock", (8, 0, 0)),
    ):
        layout.copy("M5", name, old, action, color=color,
                    placement=rotate.multiply(translation(shift)))
    motor_placement = translation(JAW_MOTOR_SHIFT).multiply(rotate).multiply(translation((-6, 0, 0)))
    layout.copy("M5", "ID6Jaw", "Jaw_XL330_M288_Jaw", "head", color="motor",
                placement=motor_placement)
    for name, old in (("JawHornScrewL", "JawHornScrew0"), ("JawHornScrewR", "JawHornScrew1")):
        layout.copy("M5", name, old, "jaw_motor_horn", placement=motor_placement)
    motor_horn = JAW - 50 * JAW_DIR + JAW_MOTOR_SHIFT
    driven_horn = JAW + np.dot(motor_horn - JAW, JAW_DIR) * JAW_DIR
    throw = np.array((0., 1., 0.)) - JAW_DIR[1] * JAW_DIR
    throw *= 8. / np.linalg.norm(throw)
    throw = np.array(list(App.Rotation(vector(JAW_DIR), JAW_CRANK_PHASE).multVec(vector(throw))))
    layout.add("M5", "JawMotorHorn", "XL330 jaw crank · r8 placement",
               rod(motor_horn, motor_horn + throw, 2.8), "jaw_motor_horn", "jaw")
    layout.add("M5", "JawDrivenHorn", "Jaw hinge crank · r8 placement",
               rod(driven_horn, driven_horn + throw, 2.8), "jaw", "jaw")
    layout.add("M5", "JawDriveShaft", "Drive shaft to the left ramus · D4 placement",
               rod(JAW - 50 * JAW_DIR, driven_horn, 2.), "jaw", "stock")
    layout.add("M5", "JawDriveLink", "Parallel-crank jaw rod · provisional path",
               rod(motor_horn + throw, driven_horn + throw, 2.5), "jaw_drive_link", "jaw")
    for side, x, attachment in (("L", -50, (-65, -23, 61)), ("R", 56, (59, -21, 54))):
        hinge = JAW + x * JAW_DIR
        arm = (bent_rod([JAW - 40 * JAW_DIR, (-47, -18, 65), attachment], 3.2)
               if side == "L" else rod(hinge, attachment, 3.2))
        layout.add("M5", f"JawArm{side}", "Ramus drive or bearing arm reservation",
                   arm, "jaw", "jaw")
        stay_start = hinge + (0, 5, 7)
        stay_end = np.array((x * 0.66, 28, 146))
        if side == "R":
            run = stay_end - stay_start
            stay_start += .50 * run / np.linalg.norm(run)
        layout.add("M2", f"JawStay{side}", "Fixed jaw support route · joint seating to design",
                   rod(stay_start, stay_end, 4.5), "head", "frame")
    camera_shift = CAMERA - (0., -66.55, 89.)
    layout.copy_group("M5", "head", camera_shift, (
        ("NoseCameraBoard", "Part067", "board"), ("NoseCameraLens", "Part068", "motor"),
        ("NoseCameraPlug", "CameraOEMHeadTail", "stock"), ("NoseCameraCarrier", "Part066", "frame"),
    ))
    layout.approach("CameraPlug", "U20CAM keyed plug · approach from inside the face",
                    CAMERA + (6, 20, -7), (0, 1, 0), 32, 7)
    layout.approach("CameraBolts", "B26 camera M2 mounting · driver from connector side",
                    CAMERA + (14, 15, 0), (0, 1, 0), 28, 5.5)
    layout.approach("JawBearingEntry", "MR104 bearing · fit from outside on the bench",
                    JAW + 50 * JAW_DIR, JAW_DIR, 35, 10)
    layout.approach("JawMotorTool", "ID6 jaw crank and screws · M2 driver from left",
                    motor_horn, -JAW_DIR, 37, 5.5)
    layout.shaft_axis("JawHinge", "Jaw +0…13° · condyle-to-condyle axis", JAW, JAW_DIR, 77)
    layout.shaft_axis("JawMotorAxis", "Offset jaw motor axis · parallel to hinge", motor_horn, JAW_DIR, 24)
    layout.guide("Axes", "CameraOpticalAxis", "U20CAM optical axis · -Y",
                 (CAMERA, CAMERA + (0, -55, 0)), True)
    return {"motor_pivot": motor_horn.tolist(), "hinge_crank": driven_horn.tolist(),
            "throw": throw.tolist(), "phase_deg": JAW_CRANK_PHASE,
            "motor_shift_from_inline": JAW_MOTOR_SHIFT.tolist()}


def build(sources, output, export, relief):
    if digest(B26) != B26_HASH:
        raise ValueError("Stage 1 uses the exact B26 assembly named in the handoff")
    anchor, matrix = source_transform()
    baseline = App.openDocument(str(B26))
    document = App.newDocument("R5V2Layout")
    document.Label = "R5 V2 · Stage 1 placement"
    layout = Layout(document, baseline, export)
    relief_record = None
    if relief:
        relief_record = json.loads((relief / "relief.json").read_text(encoding="utf-8"))
        for name in ("Cranium", "OrbitSupportL", "OrbitSupportR"):
            if digest(relief / f"{name}.stl") != relief_record["output"][name]["sha256"]:
                raise ValueError(f"Unexpected relief mesh hash for {name}")
    anatomy(layout, sources, matrix, relief)
    neck_and_frame(layout)
    eyes = eye_and_blink(layout, json.loads(baseline.R5.MotionGeometry), relief)
    jaw_drive = jaw_and_camera(layout)
    metadata = document.addObject("App::FeaturePython", "PlacementDefinition")
    metadata.Label = "Design datums and ranges · Stage 1"
    metadata.addProperty("App::PropertyFloat", "ReferenceScale", "Layout").ReferenceScale = SCALE
    metadata.addProperty("App::PropertyLength", "MovingGap", "Layout").MovingGap = GAP
    metadata.addProperty("App::PropertyString", "TargetAngles", "Layout").TargetAngles = json.dumps(MOTIONS)
    metadata.addProperty("App::PropertyString", "SourceAttribution", "Layout").SourceAttribution = (
        "Alavi & Asseln, BoneHub Visible Human male STL; CC BY 4.0. "
        "Rigid coordinate alignment and uniform 1.30× scale. "
        "Internal linkage passes in the physical layout mesh. DOI 10.57967/hf/10464."
    )
    metadata.addProperty("App::PropertyVector", "JawHingePoint", "Layout").JawHingePoint = vector(JAW)
    metadata.addProperty("App::PropertyVector", "JawHingeDirection", "Layout").JawHingeDirection = vector(JAW_DIR)
    metadata.addProperty("App::PropertyVector", "OpticalCentre", "Layout").OpticalCentre = vector(CAMERA)
    metadata.addProperty("App::PropertyAngle", "JawAxisTiltZ", "Layout").JawAxisTiltZ = degrees(
        atan2(JAW_DIR[2], JAW_DIR[0])
    )
    App.closeDocument(baseline.Name)
    document.recompute()
    if App.GuiUp:
        import FreeCADGui as Gui
        view = Gui.getDocument(document.Name).activeView()
        view.viewAxonometric()
        view.fitAll()
    output.parent.mkdir(parents=True, exist_ok=True)
    document.saveAs(str(output))
    count = len(document.Objects)
    App.closeDocument(document.Name)
    if export:
        saved = App.openDocument(str(output))
        layout.write_meshes(saved)
        App.closeDocument(saved.Name)
        record = {"cad_sha256": digest(output), "b26_sha256": B26_HASH, "scale": SCALE,
                  "freecad_version": ".".join(App.Version()[:3]),
                  "lid_envelope_scale": LID_SCALE,
                  "source_anchor_mm": anchor.tolist(), "v2_anchor_mm": ANCHOR.tolist(),
                  "source_to_v2": matrix.tolist(),
                  "sources": {k: {"url": BONEHUB + name, "sha256": sha}
                              for k, (name, sha) in SOURCES.items()},
                  "base_yaw_pivot": BASE_YAW.tolist(), "neck_pitch_pivot": NECK.tolist(),
                  "eye_centers": EYES.tolist(), "jaw_pivot": JAW.tolist(),
                  "jaw_axis": JAW_DIR.tolist(), "camera_front": CAMERA.tolist(),
                  "camera_axis": [0., -1., 0.], "targets_deg": MOTIONS,
                  "required_gap_mm": GAP, "linkage": eyes, "jaw_drive": jaw_drive,
                  "parts": layout.rows, "relief": relief_record}
        (export / "layout-input.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {output.name} with {count} objects and {len(layout.rows)} measured bodies")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("sources", type=Path)
    parser.add_argument("--output", type=Path, default=REV / "R5-V2-Layout.FCStd")
    parser.add_argument("--export", type=Path)
    parser.add_argument("--relief", type=Path, help="Import the locally cleared meshes and their receipt")
    parser.add_argument("--gui", action="store_true", help="Save FreeCAD colours and visibility")
    args = parser.parse_args()
    if args.gui and not App.GuiUp:
        import FreeCADGui as Gui
        from PySide import QtWidgets
        application = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        Gui.showMainWindow()
    build(args.sources.resolve(), args.output.resolve(), args.export.resolve() if args.export else None,
          args.relief.resolve() if args.relief else None)
