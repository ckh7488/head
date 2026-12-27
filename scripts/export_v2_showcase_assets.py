# -*- coding: utf-8 -*-
"""Export head V2 Studio VTK Renders (6 Hero Angles + 4 Detail Cutaways) & Compact 3D WebGL Binary Assets!

Reads exact verified production CADs:
  - D:\\head\\R5-V2-눈완성.FCStd (Eye Rev7)
  - D:\\head\\R5-V2-턱완성.FCStd (Jaw Rev4)
  - D:\\head\\R5-V2-목완성.FCStd (Neck Rev5 + Waveshare Official STEP + 21 M3x20 + 17 6x12)
  - D:\\head\\환경\\cache\\v2_skull\\skull_{front_v2_full,rear_v2_cover,jaw_v2_machined}.stl

Outputs:
  1. Compact Three.js WebGL binary (`head_v2_meshes.bin` + `head_v2_scene.json`, < 4 MB total!)
     with full 6-axis closed-loop kinematic pivots & frame assignments.
  2. 6 High-Res Studio Exhibition Renders (830 x 778, 2x supersampled VTK OpenGL + Depth Peeling)
  3. 4 Crisp Feature Close-Up Renders (960 x 600, 2x supersampled VTK OpenGL + Depth Peeling)
"""

import os
import sys

sys.path.insert(0, r"D:\head\환경\deps313")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import FreeCAD as App
import Part
import MeshPart

import json
import math
import struct
import shutil
from pathlib import Path
import numpy as np
import trimesh
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy
from PIL import Image

EYE_FCSTD = Path(r"D:\head\R5-V2-눈완성.FCStd")
JAW_FCSTD = Path(r"D:\head\R5-V2-턱완성.FCStd")
NECK_FCSTD = Path(r"D:\head\R5-V2-목완성.FCStd")
SKULL_DIR = Path(r"D:\head\환경\cache\v2_skull")

OUT_SHOWCASE_V2 = Path(r"D:\workspace\showcase\reports\r5-head\v2")
OUT_SCRATCH = Path(r"C:\Users\c\.gemini\antigravity\brain\24b21629-846d-4821-a34e-955fa6e92609\scratch\v2_renders")

# Quiet ATLAS-aligned industrial palette (warm bone ivory, charcoal motors, cool slate chassis, teal-green board, coral active accents)
PAL = {
    "skull_front": (0.88, 0.85, 0.79),
    "skull_rear":  (0.86, 0.83, 0.77),
    "skull_jaw":   (0.87, 0.84, 0.78),
    "eyeball":     (0.95, 0.95, 0.93),
    "visor":       (0.85, 0.36, 0.19),
    "cradle":      (0.36, 0.44, 0.50),
    "frame":       (0.45, 0.50, 0.55),
    "link":        (0.85, 0.36, 0.19),
    "jaw_mech":    (0.34, 0.42, 0.48),
    "base":        (0.32, 0.36, 0.40),
    "col":         (0.48, 0.53, 0.58),
    "spine":       (0.28, 0.40, 0.48),
    "clamp":       (0.64, 0.68, 0.72),
    "motor":       (0.16, 0.18, 0.21),
    "horn":        (0.85, 0.36, 0.19),
    "metal":       (0.76, 0.79, 0.82),
    "board":       (0.11, 0.48, 0.42),
    "wire_usb":    (0.22, 0.25, 0.30),
    "wire_scs":    (0.85, 0.36, 0.19),
    "wire_sts":    (0.22, 0.48, 0.56),
}


def solve_fourbar_pin(my, mz, r_cr, ty, tz, L, pick="forward"):
    dy, dz = ty - my, tz - mz
    d = math.hypot(dy, dz)
    a = (r_cr ** 2 - L ** 2 + d ** 2) / (2.0 * d)
    h = math.sqrt(max(0.0, r_cr ** 2 - a ** 2))
    py, pz = my + a * dy / d, mz + a * dz / d
    c1 = (py + h * dz / d, pz - h * dy / d)
    c2 = (py - h * dz / d, pz + h * dy / d)
    return (c1 if c1[1] < c2[1] else c2) if pick == "lower" else (c1 if c1[0] < c2[0] else c2)


def vf_to_vtk_polydata(verts, faces):
    pts = vtk.vtkPoints()
    pts.SetData(numpy_to_vtk(np.ascontiguousarray(verts, dtype=np.float32), deep=True))
    n_f = len(faces)
    cells_np = np.empty((n_f, 4), dtype=np.int64)
    cells_np[:, 0] = 3
    cells_np[:, 1:] = faces
    cells = vtk.vtkCellArray()
    cells.SetCells(n_f, numpy_to_vtkIdTypeArray(np.ascontiguousarray(cells_np.ravel()), deep=True))
    pd = vtk.vtkPolyData()
    pd.SetPoints(pts)
    pd.SetPolys(cells)
    return pd


def vtk_polydata_to_vf(pd):
    v = vtk_to_numpy(pd.GetPoints().GetData()).astype(np.float32)
    tri = vtk.vtkTriangleFilter()
    tri.SetInputData(pd)
    tri.Update()
    out = tri.GetOutput()
    v = vtk_to_numpy(out.GetPoints().GetData()).astype(np.float32)
    raw = vtk_to_numpy(out.GetPolys().GetData())
    f = raw.reshape(-1, 4)[:, 1:4].astype(np.uint32)
    return v, f


def decimate_vf(verts, faces, target_tris):
    if len(faces) <= target_tris:
        return np.ascontiguousarray(verts, dtype=np.float32), np.ascontiguousarray(faces, dtype=np.uint32)
    pd = vf_to_vtk_polydata(verts, faces)
    ratio = max(0.0, min(0.95, 1.0 - float(target_tris) / float(len(faces))))
    dec = vtk.vtkQuadricDecimation()
    dec.SetInputData(pd)
    dec.SetTargetReduction(ratio)
    dec.VolumePreservationOn()
    dec.Update()
    return vtk_polydata_to_vf(dec.GetOutput())


def shape_to_vf(sh, tol=0.22):
    mp = MeshPart.meshFromShape(Shape=sh, LinearDeflection=tol, AngularDeflection=0.22, Relative=False)
    pts, faces = mp.Topology
    if not pts or not faces:
        return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 3), dtype=np.uint32)
    v = np.array([[p.x, p.y, p.z] for p in pts], dtype=np.float32)
    f = np.array(faces, dtype=np.uint32)
    return v, f


def concat_vf(vf_list):
    vs, fs = [], []
    off = 0
    for v, f in vf_list:
        if len(v) == 0 or len(f) == 0:
            continue
        vs.append(v.astype(np.float32))
        fs.append(f.astype(np.uint32) + off)
        off += len(v)
    if not vs:
        return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 3), dtype=np.uint32)
    return np.vstack(vs), np.vstack(fs)


def build_actor(verts, faces, rgb, opacity=1.0, organic=False):
    pd = vf_to_vtk_polydata(verts, faces)
    norm = vtk.vtkPolyDataNormals()
    norm.SetInputData(pd)
    norm.ComputePointNormalsOn()
    norm.ComputeCellNormalsOff()
    norm.AutoOrientNormalsOff()
    norm.ConsistencyOff()
    if organic:
        norm.SplittingOff()
    else:
        norm.SplittingOn()
        norm.SetFeatureAngle(35.0)
    norm.Update()

    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(norm.GetOutputPort())
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    prop = actor.GetProperty()
    prop.SetColor(*rgb)
    prop.SetOpacity(opacity)
    if organic:
        prop.SetAmbient(0.18)
        prop.SetDiffuse(0.76)
        prop.SetSpecular(0.14)
        prop.SetSpecularPower(22.0)
    else:
        prop.SetAmbient(0.16)
        prop.SetDiffuse(0.74)
        prop.SetSpecular(0.28)
        prop.SetSpecularPower(36.0)
    return actor


def render_vtk_view(parts, cam_pos, focal, view_up, width, height, out_path,
                    shell_opacity=(1.0, 1.0, 1.0), show_groups=None, fov=28.0, bg=(0.957, 0.965, 0.969)):
    """Render 2x-supersampled studio PNG with true VTK Depth Peeling & 3-point soft lighting."""
    ss = 2
    rw = vtk.vtkRenderWindow()
    rw.SetOffScreenRendering(1)
    rw.SetSize(width * ss, height * ss)
    rw.SetAlphaBitPlanes(1)
    rw.SetMultiSamples(0)  # Required for depth peeling in VTK; 2x supersampling handles AA crisply!

    ren = vtk.vtkRenderer()
    ren.SetBackground(*bg)
    ren.SetUseDepthPeeling(1)
    ren.SetMaximumNumberOfPeels(16)
    ren.SetOcclusionRatio(0.02)
    ren.AutomaticLightCreationOff()

    # Soft studio 3-point lighting (key, fill, rim)
    cam_dir = np.array(focal) - np.array(cam_pos)
    cam_dist = float(np.linalg.norm(cam_dir))
    fwd = cam_dir / (cam_dist + 1e-9)
    up = np.array(view_up, dtype=float)
    right = np.cross(fwd, up); right /= (np.linalg.norm(right) + 1e-9)
    true_up = np.cross(right, fwd)

    lights = [
        (np.array(focal) + (-fwd * 1.4 + right * 1.1 + true_up * 1.2) * cam_dist, (1.00, 0.99, 0.97), 0.92),  # Key
        (np.array(focal) + (-fwd * 1.1 - right * 1.3 + true_up * 0.4) * cam_dist, (0.90, 0.94, 0.98), 0.48),  # Cool fill
        (np.array(focal) + ( fwd * 1.2 + right * 0.3 + true_up * 1.0) * cam_dist, (1.00, 0.98, 0.95), 0.38),  # Soft rim
        (np.array(focal) + (-fwd * 0.4 - true_up * 1.4) * cam_dist,               (0.95, 0.96, 0.97), 0.22),  # Subtle bounce
    ]
    for lpos, lcol, lint in lights:
        lt = vtk.vtkLight()
        lt.SetLightTypeToSceneLight()
        lt.SetPositional(False)
        lt.SetPosition(*lpos)
        lt.SetFocalPoint(*focal)
        lt.SetColor(*lcol)
        lt.SetIntensity(lint)
        ren.AddLight(lt)

    op_front, op_rear, op_jaw = shell_opacity
    for p in parts:
        if show_groups is not None and p["group"] not in show_groups:
            continue
        op = p["default_opacity"]
        if p["id"] == "skull_front":
            op = op_front
        elif p["id"] == "skull_rear":
            op = op_rear
        elif p["id"] == "skull_jaw":
            op = op_jaw
        if op <= 0.01:
            continue
        actor = build_actor(p["render_v"], p["render_f"], p["rgb"], opacity=op, organic=p["organic"])
        ren.AddActor(actor)

    cam = ren.GetActiveCamera()
    cam.SetPosition(*cam_pos)
    cam.SetFocalPoint(*focal)
    cam.SetViewUp(*view_up)
    cam.SetViewAngle(fov)
    ren.ResetCameraClippingRange()

    rw.AddRenderer(ren)
    rw.Render()

    w2i = vtk.vtkWindowToImageFilter()
    w2i.SetInput(rw)
    w2i.SetInputBufferTypeToRGB()
    w2i.ReadFrontBufferOff()
    w2i.Update()

    vimg = w2i.GetOutput()
    w_px, h_px, _ = vimg.GetDimensions()
    arr = vtk_to_numpy(vimg.GetPointData().GetScalars()).reshape(h_px, w_px, 3)
    arr = np.flipud(arr)
    im = Image.fromarray(arr).resize((width, height), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(str(out_path), optimize=True)
    rw.Finalize()
    print(f"  Rendered {out_path.name} ({width}x{height})")


def main():
    meta = json.loads((SKULL_DIR / "skull_meta_v2.json").read_text(encoding="utf-8"))
    orb_x = abs(meta["orbit_left"][0])
    eye_y = meta["orbit_left"][1] + 3.5
    eye_z = meta["orbit_left"][2]
    jaw_y, jaw_z = meta["jaw_condyle_left"][1], meta["jaw_condyle_left"][2]

    print("Loading verified head V2 CADs & machined watertight skulls...")
    edoc = App.openDocument(str(EYE_FCSTD))
    jdoc = App.openDocument(str(JAW_FCSTD))
    ndoc = App.openDocument(str(NECK_FCSTD))

    def get_doc_vf(doc, names, tol=0.22):
        if isinstance(names, str):
            names = [names]
        return concat_vf([shape_to_vf(doc.getObject(n).Shape, tol) for n in names if doc.getObject(n) is not None])

    def load_stl_vf(path):
        tm = trimesh.load_mesh(path, process=True)
        return np.asarray(tm.vertices, dtype=np.float32), np.asarray(tm.faces, dtype=np.uint32)

    fr_v, fr_f = load_stl_vf(SKULL_DIR / "skull_front_v2_full.stl")
    rr_v, rr_f = load_stl_vf(SKULL_DIR / "skull_rear_v2_cover.stl")
    jw_v, jw_f = load_stl_vf(SKULL_DIR / "skull_jaw_v2_machined.stl")

    # Add simple dark pupil dots on eyeballs for clear gaze direction in 3D viewer & studio renders!
    pupil_L = Part.makeCylinder(3.8, 1.0, App.Vector(-orb_x, eye_y - 14.35, eye_z), App.Vector(0, 1, 0))
    pupil_R = Part.makeCylinder(3.8, 1.0, App.Vector(+orb_x, eye_y - 14.35, eye_z), App.Vector(0, 1, 0))
    iris_L = Part.makeCylinder(6.2, 0.7, App.Vector(-orb_x, eye_y - 14.10, eye_z), App.Vector(0, 1, 0))
    iris_R = Part.makeCylinder(6.2, 0.7, App.Vector(+orb_x, eye_y - 14.10, eye_z), App.Vector(0, 1, 0))

    raw_specs = [
        # --- SHELLS (Machined Watertight) ---
        ("skull_front", "22 앞해골 (풀가공)", "shell", "head_pitch", PAL["skull_front"], 1.0, True, (fr_v, fr_f), 22000),
        ("skull_rear",  "23 뒤해골 정비덮개", "shell", "head_pitch", PAL["skull_rear"],  1.0, True, (rr_v, rr_f), 16000),
        ("skull_jaw",   "24 아래턱 (체결가공)", "shell", "jaw_body", PAL["skull_jaw"],   1.0, True, (jw_v, jw_f), 14000),

        # --- NECK BASE & WAVESHARE BOARD (WORLD) ---
        ("base_stand",  "17 목 바닥받침 (Ø180 · 6×12 출구)", "neck", "world", PAL["base"],  1.0, False, get_doc_vf(ndoc, "Neck_Base_Stand", 0.25), None),
        ("yaw_clamp",   "18 목 좌우 고정덮개",               "neck", "world", PAL["clamp"], 1.0, False, get_doc_vf(ndoc, "Neck_Yaw_Clamp", 0.20), None),
        ("yaw_motor",   "ID 4 목좌우 STS3215",               "neck", "world", PAL["motor"], 1.0, False, get_doc_vf(ndoc, "Neck_Yaw_Motor_STS3215", 0.45), 6000),
        ("ctrl_board",  "Waveshare Bus Servo Adapter (A)",   "board","world", PAL["board"], 1.0, False, get_doc_vf(ndoc, "Ctrl_Waveshare_BusServoAdapter", 0.20), None),
        ("ctrl_bolts",  "제어보드 M2×5 나사 (×4)",            "board","world", PAL["metal"], 1.0, False, get_doc_vf(ndoc, "Ctrl_M2x5_Screws_4", 0.25), None),

        # --- NECK YAW COLUMN (FRAME: neck_yaw) ---
        ("yaw_horns",   "ID 4 순정 양축 혼",                  "neck", "neck_yaw", PAL["horn"],  1.0, False, get_doc_vf(ndoc, "Neck_Yaw_Horns", 0.30), 2500),
        ("yaw_col",     "19 목 중간기둥 (매립 타이홈 1)",     "neck", "neck_yaw", PAL["col"],   1.0, False, get_doc_vf(ndoc, "Neck_Yaw_Column", 0.25), None),
        ("pitch_bar",   "20 목 상하 L자 고정바",              "neck", "neck_yaw", PAL["clamp"], 1.0, False, get_doc_vf(ndoc, "Neck_Pitch_Retain_Bar", 0.22), None),
        ("pitch_motor", "ID 5 목상하 STS3215",                "neck", "neck_yaw", PAL["motor"], 1.0, False, get_doc_vf(ndoc, "Neck_Pitch_Motor_STS3215", 0.45), 6000),
        ("neck_bolts",  "목 M3 체결품",                       "neck", "neck_yaw", PAL["metal"], 1.0, False, get_doc_vf(ndoc, "Neck_Fasteners_M3", 0.35), 2500),

        # --- HEAD CHASSIS & SPINE (FRAME: head_pitch) ---
        ("pitch_horns", "ID 5 순정 양축 혼",                  "neck", "head_pitch", PAL["horn"],  1.0, False, get_doc_vf(ndoc, "Neck_Pitch_Horns", 0.30), 2500),
        ("head_spine",  "21 머리 메인 척추 (45°홈·M3×20받침)","neck", "head_pitch", PAL["spine"], 1.0, False, get_doc_vf(ndoc, "Head_Main_Spine", 0.22), None),
        ("spine_bolts", "척추·해골 M3 체결품 (M3×20/M3×12)",  "neck", "head_pitch", PAL["metal"], 1.0, False, get_doc_vf(ndoc, ["Spine_PitchHorn_M3_8", "Spine_Bridge_M3x20_2", "Skull_Anchor_M3_3", "RearCover_M3_4"], 0.30), 4000),
        ("eye_frame",   "01 눈 통합프레임",                   "eyes", "head_pitch", PAL["frame"], 1.0, False, get_doc_vf(edoc, "Eye_Unified_Frame", 0.20), None),
        ("eye_motors",  "ID 2·3 눈상하/눈꺼풀 SCS0009",       "eyes", "head_pitch", PAL["motor"], 1.0, False, get_doc_vf(edoc, ["EyePitch_Motor_SCS0009", "Eyelid_Motor_SCS0009"], 0.25), None),
        ("camera",      "32×32 UVC 카메라 (M12 렌즈)",        "eyes", "head_pitch", PAL["motor"], 1.0, False, get_doc_vf(edoc, ["Camera_32x32_PCB", "Camera_M12_Lens", "Camera_M2_Screws_4"], 0.25), None),
        ("jaw_bridge",  "12 턱 마운트 브릿지",                "jaw",  "head_pitch", PAL["jaw_mech"], 1.0, False, get_doc_vf(jdoc, "Jaw_Chassis_Bridge", 0.20), None),
        ("jaw_motor",   "ID 6 아래턱 SCS0009",                "jaw",  "head_pitch", PAL["motor"], 1.0, False, get_doc_vf(jdoc, "Jaw_Motor_SCS0009", 0.25), None),

        # --- EYES MOVING (FRAME: eye_cradle, eye_L, eye_R, eye_yaw_horn, eye_tiebar, pitch/lid 4-bars) ---
        ("eye_cradle",  "02 눈상하 요람",                     "eyes", "eye_cradle",      PAL["cradle"], 1.0, False, get_doc_vf(edoc, "EyePitch_Cradle_1Piece", 0.20), None),
        ("eye_ymotor",  "ID 1 눈좌우 SCS0009 (요람 탑재)",    "eyes", "eye_cradle",      PAL["motor"],  1.0, False, get_doc_vf(edoc, "EyeYaw_Motor_SCS0009", 0.25), None),
        ("eyeball_L",   "03 안구 좌 (공용 03=04)",            "eyes", "eye_L",           PAL["eyeball"],1.0, True,  get_doc_vf(edoc, "Eyeball_Left", 0.16), None),
        ("iris_L",      "좌 홍채 표시",                       "eyes", "eye_L",           (0.10, 0.49, 0.44), 1.0, False, shape_to_vf(iris_L, 0.12), None),
        ("pupil_L",     "좌 동공 표시",                       "eyes", "eye_L",           (0.09, 0.11, 0.13), 1.0, False, shape_to_vf(pupil_L, 0.12), None),
        ("eyeball_R",   "04 안구 우 (공용 03=04)",            "eyes", "eye_R",           PAL["eyeball"],1.0, True,  get_doc_vf(edoc, "Eyeball_Right", 0.16), None),
        ("iris_R",      "우 홍채 표시",                       "eyes", "eye_R",           (0.10, 0.49, 0.44), 1.0, False, shape_to_vf(iris_R, 0.12), None),
        ("pupil_R",     "우 동공 표시",                       "eyes", "eye_R",           (0.09, 0.11, 0.13), 1.0, False, shape_to_vf(pupil_R, 0.12), None),
        ("eye_yhorn",   "06 눈좌우 구동암",                   "eyes", "eye_yaw_horn",    PAL["link"],   1.0, False, get_doc_vf(edoc, "EyeYaw_Horn", 0.16), None),
        ("eye_tiebar",  "05 눈좌우 타이바 (평행사변형)",      "eyes", "eye_tiebar",      PAL["link"],   1.0, False, get_doc_vf(edoc, "EyeYaw_TieBar_Parallelogram", 0.18), None),
        ("eye_pcrank",  "07 눈상하 크랭크",                   "eyes", "eye_pitch_crank", PAL["link"],   1.0, False, get_doc_vf(edoc, "EyePitch_Crank_Arm", 0.16), None),
        ("eye_plink",   "08 눈상하 링크 24mm (공용 08=16)",   "eyes", "eye_pitch_link",  PAL["link"],   1.0, False, get_doc_vf(edoc, "EyePitch_Link_Bar", 0.16), None),
        ("lid_visor",   "09 눈꺼풀 일체형 바이저 (-1.1mm)",   "eyes", "eyelid_visor",    PAL["visor"],  1.0, True,  get_doc_vf(edoc, "Eyelid_Visor_1Piece", 0.16), None),
        ("lid_crank",   "10 눈꺼풀 크랭크",                   "eyes", "eyelid_crank",    PAL["link"],   1.0, False, get_doc_vf(edoc, "Eyelid_Crank_Arm", 0.16), None),
        ("lid_link",    "11 눈꺼풀 링크 28mm",                "eyes", "eyelid_link",     PAL["link"],   1.0, False, get_doc_vf(edoc, "Eyelid_Link_Bar", 0.16), None),

        # --- JAW MOVING (FRAME: jaw_body, jaw_crank, jaw_link) ---
        ("jaw_arms",    "13·14 턱 좌구동암·우지지암",         "jaw",  "jaw_body",        PAL["jaw_mech"], 1.0, False, get_doc_vf(jdoc, ["Jaw_Arm_Left_Drive", "Jaw_Arm_Right_Support"], 0.18), None),
        ("jaw_crank",   "15 턱 구동크랭크",                   "jaw",  "jaw_crank",       PAL["link"],     1.0, False, get_doc_vf(jdoc, "Jaw_Crank_Arm", 0.16), None),
        ("jaw_link",    "16 턱 링크 24mm (공용 08=16)",       "jaw",  "jaw_link",        PAL["link"],     1.0, False, get_doc_vf(jdoc, "Jaw_Link_Bar_24mm", 0.16), None),

        # --- WIRES (Reference paths) ---
        ("wire_usb",    "카메라 USB 배선",                    "wires","head_pitch",      PAL["wire_usb"], 0.9, False, get_doc_vf(ndoc, "Wire_Camera_USB_Full", 0.35), 2500),
        ("wire_scs",    "머리 SC 3핀 버스 (40cm)",            "wires","head_pitch",      PAL["wire_scs"], 0.9, False, get_doc_vf(ndoc, "Wire_SCS0009_Bus_Full", 0.35), 2500),
        ("wire_sts",    "목 ST 3핀 버스 (ID 4·5)",            "wires","neck_yaw",        PAL["wire_sts"], 0.9, False, get_doc_vf(ndoc, "Wire_STS3215_Neck_Full", 0.35), 2500),
    ]

    App.closeDocument(edoc.Name)
    App.closeDocument(jdoc.Name)
    App.closeDocument(ndoc.Name)

    parts = []
    for pid, label, grp, frame, rgb, dop, org, (rv, rf), web_target in raw_specs:
        wv, wf = decimate_vf(rv, rf, web_target) if web_target else (rv, rf)
        parts.append({
            "id": pid, "label": label, "group": grp, "frame": frame,
            "rgb": list(rgb), "default_opacity": dop, "organic": org,
            "render_v": rv, "render_f": rf,
            "web_v": wv, "web_f": wf,
        })

    # --- 1. Export Compact 3D WebGL Binary (`head_v2_meshes.bin` + `head_v2_scene.json`) ---
    OUT_SHOWCASE_V2.mkdir(parents=True, exist_ok=True)
    bin_path = OUT_SHOWCASE_V2 / "head_v2_meshes.bin"
    meta_parts = []
    buf = bytearray()
    for p in parts:
        v = np.ascontiguousarray(p["web_v"], dtype=np.float32)
        f = np.ascontiguousarray(p["web_f"], dtype=np.uint32)
        v_off = len(buf)
        buf.extend(v.tobytes())
        i_off = len(buf)
        buf.extend(f.tobytes())
        meta_parts.append({
            "id": p["id"], "label": p["label"], "group": p["group"], "frame": p["frame"],
            "rgb": p["rgb"], "organic": p["organic"],
            "vOff": v_off, "vCount": int(len(v)),
            "iOff": i_off, "iCount": int(len(f) * 3),
        })
    bin_path.write_bytes(buf)
    print(f"Exported WebGL binary: {bin_path} ({len(buf)/1024/1024:.2f} MB, {len(meta_parts)} parts)")

    # Exact closed-loop 4-bar & parallelogram kinematics constants for 60 FPS WebGL JS!
    ep_y, ep_z, r_cr_p, L_p, lug_p_y0 = -20.5, 221.0, 19.5, 24.0, -37.0
    hy_p0, hz_p0 = solve_fourbar_pin(ep_y, ep_z, r_cr_p, lug_p_y0, eye_z, L_p, "forward")
    lid_y, lid_z, r_cr_l, L_l = -48.0, 235.5, 15.5, 28.0
    lug_l_y0 = eye_y + 25.0 * math.cos(math.radians(62.0))
    lug_l_z0 = eye_z + 25.0 * math.sin(math.radians(62.0))
    hy_l0, hz_l0 = solve_fourbar_pin(lid_y, lid_z, r_cr_l, lug_l_y0, lug_l_z0, L_l, "lower")
    jm_y, jm_z, r_cr_j, r_lug_j, th0_j, L_j = 19.0, 212.0, 14.0, 26.0, 10.0, 24.0
    lug_j_y0 = jaw_y + r_lug_j * math.cos(math.radians(th0_j))
    lug_j_z0 = jaw_z + r_lug_j * math.sin(math.radians(th0_j))
    hy_j0, hz_j0 = solve_fourbar_pin(jm_y, jm_z, r_cr_j, lug_j_y0, lug_j_z0, L_j, "forward")

    scene_json = {
        "version": "head-v2-final",
        "units": "mm",
        "kinematics": {
            "yaw_pivot": [0.0, 35.0, 23.5],
            "pitch_pivot": [0.0, 14.5, 154.0],
            "orb_x": round(orb_x, 4),
            "eye_y": round(eye_y, 4),
            "eye_z": round(eye_z, 4),
            "eye_yaw_motor": [-5.70, -35.0, 186.9],
            "steer_r": 13.5,
            "eye_pitch_4bar": {"my": ep_y, "mz": ep_z, "r_cr": r_cr_p, "L": L_p, "lug_y0": lug_p_y0, "lug_z0": round(eye_z, 4), "hy0": round(hy_p0, 4), "hz0": round(hz_p0, 4)},
            "eyelid_4bar": {"my": lid_y, "mz": lid_z, "r_cr": r_cr_l, "L": L_l, "lug_y0": round(lug_l_y0, 4), "lug_z0": round(lug_l_z0, 4), "hy0": round(hy_l0, 4), "hz0": round(hz_l0, 4)},
            "jaw_pivot": [0.0, round(jaw_y, 4), round(jaw_z, 4)],
            "jaw_4bar": {"my": jm_y, "mz": jm_z, "r_cr": r_cr_j, "r_lug": r_lug_j, "th0": th0_j, "L": L_j, "lug_y0": round(lug_j_y0, 4), "lug_z0": round(lug_j_z0, 4), "hy0": round(hy_j0, 4), "hz0": round(hz_j0, 4)},
        },
        "parts": meta_parts,
    }
    (OUT_SHOWCASE_V2 / "head_v2_scene.json").write_text(json.dumps(scene_json, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")

    # --- 2. Render 6 Studio Hero Angles (830 x 778) ---
    print("\nRendering 6 studio hero angles...")
    views_dir = OUT_SHOWCASE_V2 / "views"
    center = np.array([2.0, 6.0, 143.0])
    dist = 700.0
    hero_specs = [
        ("01-front.png",        0.0,   7.0, (1.00, 1.00, 1.00)),  # Solid bone front hero (cover!)
        ("02-left-45.png",    -44.0,  11.0, (0.48, 0.55, 0.65)),  # Translucent front-left 45° (jaw 4-bar + eyes)
        ("03-right-45.png",   +44.0,  12.0, (0.42, 0.50, 0.60)),  # Translucent front-right 45° (eyes + Waveshare board!)
        ("04-left-90.png",    -90.0,   5.0, (0.40, 0.45, 0.55)),  # Left 90° profile (chin clearance + jaw 4-bar)
        ("05-right-90.png",   +90.0,   5.0, (0.40, 0.45, 0.55)),  # Right 90° profile (Waveshare +X + Pitch port)
        ("06-rear-left-45.png",-138.0, 14.0, (0.42, 0.20, 0.45)), # Rear-left 135° (Spine 3-pt + M3x20 + rear wires!)
    ]
    for fname, az_deg, el_deg, sop in hero_specs:
        az = math.radians(az_deg)
        el = math.radians(el_deg)
        # az=0 looks from -Y toward +Y (front of face!)
        cx = center[0] + dist * math.cos(el) * math.sin(az)
        cy = center[1] - dist * math.cos(el) * math.cos(az)
        cz = center[2] + dist * math.sin(el)
        out_p = views_dir / fname
        render_vtk_view(parts, (cx, cy, cz), center, (0, 0, 1), 830, 778, out_p, shell_opacity=sop, fov=31.0)
        OUT_SCRATCH.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(out_p, OUT_SCRATCH / fname)

    # --- 3. Render 4 Feature Close-Up Cutaways (960 x 600) ---
    print("\nRendering 4 feature close-up studio cutaways...")
    proc_dir = OUT_SHOWCASE_V2 / "process"
    detail_specs = [
        ("detail-eyes.png",       (-95.0, -235.0, 232.0), (0.0, -52.0, 196.0), (0.14, 0.00, 0.00), {"shell", "eyes"}),
        ("detail-jaw.png",        (-220.0, -90.0, 195.0), (-20.0, -16.0, 166.0), (0.12, 0.00, 0.45), {"shell", "jaw", "eyes"}),
        ("detail-neck-spine.png", (170.0, 210.0, 215.0),  (0.0, 14.0, 168.0),  (0.10, 0.00, 0.14), {"shell", "neck", "jaw", "eyes", "wires"}),
        ("detail-base-board.png", (175.0, -110.0, 175.0), (24.0, 34.0, 12.0),  (0.00, 0.00, 0.00), {"neck", "board", "wires"}),
    ]
    for fname, cpos, foc, sop, grps in detail_specs:
        out_p = proc_dir / fname
        render_vtk_view(parts, cpos, foc, (0, 0, 1), 960, 600, out_p, shell_opacity=sop, show_groups=grps, fov=28.0)
        shutil.copyfile(out_p, OUT_SCRATCH / fname)

    # Also copy bundled MIT Three.js into reports/r5-head/v2/vendor/ (per-report self-containment!)
    vend_dir = OUT_SHOWCASE_V2 / "vendor"
    vend_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(r"D:\workspace\showcase\reports\porta-pcb\vendor\three.min.js", vend_dir / "three.min.js")
    shutil.copyfile(r"D:\workspace\showcase\reports\porta-pcb\vendor\LICENSE-three.txt", vend_dir / "LICENSE-three.txt")

    print("\nALL SHOWCASE 3D ASSETS & 10 STUDIO RENDERS COMPLETE!")
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
