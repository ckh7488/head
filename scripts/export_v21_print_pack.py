# -*- coding: utf-8 -*-
"""Export parts 00-24 from the three FreeCAD assemblies and the gauge below.

Run with a Python interpreter that provides FreeCAD, NumPy and trimesh.
The default output is a new directory under build/. Use the matching 3MF
projects for per-part supports, brims and material.
"""

import argparse
import json
import math
from pathlib import Path
import tempfile

import FreeCAD as App
import Mesh
import MeshPart
import Part
from FreeCAD import Vector as V

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
EYE_FCSTD = ROOT / "cad" / "head-v2-eyes.FCStd"
JAW_FCSTD = ROOT / "cad" / "head-v2-jaw.FCStd"
NECK_FCSTD = ROOT / "cad" / "head-v2-full.FCStd"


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


def make_fit_test_coupon():
    """Bambu P2S tolerance and hardware gauge, printed with the same PETG HF as the parts (`68 x 30 x 6.0 mm`):
      1. Ø5.20 mm round bushing bore (test `ID3.1xOD5xL3` M3 bushing free rotation!)
      2. 5.20 x 7.50 mm bushing slot (test EyeYaw TieBar center slot slip fit!)
      3. Ø3.30 mm M3 clearance + 90° ISO 10642 CSK seat + 5.75 mm AF captive DIN 934/985 hex nut pocket!
      4. FLAT-FLUSH STS3215 Ø14.0 mm BCD 4x Ø3.25 M3 Horn Pattern + Ø7.5 center hole (fits BOTH Ø19.2 & Ø19.95 4-M3 horns!)
      5. Ø1.95 mm SCS0009/Camera M2 self-tap test hole!
    """
    plate = box(0.0, 68.0, 0.0, 30.0, 0.0, 6.0)
    cuts = [
        # (1) Ø5.20 round bushing bore at (9, 15)
        cyl(2.60, 10.0, (9.0, 15.0, -2.0)),
        # (2) 5.20 x 7.60 slot at (21, 15)
        cyl(2.60, 10.0, (21.0, 13.8, -2.0)),
        cyl(2.60, 10.0, (21.0, 16.2, -2.0)),
        box(21.0 - 2.60, 21.0 + 2.60, 13.8, 16.2, -2.0, 8.0),
        # (3) M3 CSK (top) + Captive 5.75 mm AF Hex Nut pocket (bottom, 2.8 mm deep) at (33, 15)
        cyl(1.65, 10.0, (33.0, 15.0, -2.0)),
        cone(3.15, 1.575, 1.575, (33.0, 15.0, 6.02), (0, 0, -1)),
        make_hex_prism(5.75, 2.90, (33.0, 15.0, -0.10), (0, 0, 1), rot_deg=30.0),
        # (4) FLAT-FLUSH STS3215 Ø14.0 mm BCD 4x Ø3.25 M3 Horn Pattern + Ø7.5 center hole at (53, 15) (stepped to 4.0 mm wall!)
        box(41.0, 68.0, 0.0, 30.0, 4.0, 8.0),
        cyl(3.75, 10.0, (53.0, 15.0, -2.0)),
        # (5) Ø1.95 M2 self-tap test hole at (33, 5.5)
        cyl(0.975, 10.0, (33.0, 5.5, -2.0)),
    ]
    for ang in (0, 90, 180, 270):
        cuts.append(cyl(1.625, 10.0, (53.0 + 7.0 * math.cos(math.radians(ang)), 15.0 + 7.0 * math.sin(math.radians(ang)), -2.0)))
    return plate.cut(cuts).removeSplitter()


def orient_and_export_shape(shape, rot_axis, rot_deg, out_path, note=""):
    sh = shape.copy()
    if abs(rot_deg) > 1e-6:
        sh.rotate(V(0, 0, 0), V(*rot_axis), float(rot_deg))
    bb = sh.BoundBox
    # Center XY at (0, 0) and drop DEAD FLAT to Zmin = 0.00 mm!
    sh.translate(V(-(bb.XMin + bb.XMax) * 0.5, -(bb.YMin + bb.YMax) * 0.5, -bb.ZMin))
    mp = MeshPart.meshFromShape(Shape=sh, LinearDeflection=0.03, AngularDeflection=0.12, Relative=False)
    mp.write(str(out_path))
    tm = trimesh.load_mesh(out_path, process=True)
    b = tm.bounds
    size = b[1] - b[0]
    fn, fc, fa = tm.face_normals, tm.triangles_center, tm.area_faces
    bot_area = float(fa[(fc[:, 2] < b[0][2] + 0.35) & (fn[:, 2] < -0.90)].sum())
    top_area = float(fa[(fc[:, 2] > b[1][2] - 0.35) & (fn[:, 2] > +0.90)].sum())
    not_flipped = not (top_area > bot_area * 1.8 and top_area > 110.0)
    ok = tm.is_watertight and abs(b[0][2]) < 0.05 and all(s <= 254.0 for s in size) and not_flipped
    return {
        "file": out_path.name,
        "watertight": bool(tm.is_watertight),
        "zmin_mm": round(float(b[0][2]), 3),
        "bot_area_mm2": round(bot_area, 1),
        "top_area_mm2": round(top_area, 1),
        "size_mm": [round(float(x), 1) for x in size],
        "vol_cm3": round(float(tm.volume) / 1000.0, 2),
        "bed_ok": bool(ok),
        "note": note,
    }


def orient_and_export_mesh(mesh, rot_axis, rot_deg, out_path, note=""):
    vertices, faces = mesh.Topology
    tm = trimesh.Trimesh(np.array([tuple(v) for v in vertices]), faces, process=True)
    if abs(rot_deg) > 1e-6:
        M = trimesh.transformations.rotation_matrix(math.radians(rot_deg), rot_axis)
        tm.apply_transform(M)
    b = tm.bounds
    tm.apply_translation([-(b[0][0] + b[1][0]) * 0.5, -(b[0][1] + b[1][1]) * 0.5, -b[0][2]])
    tm.export(str(out_path))
    b = tm.bounds
    size = b[1] - b[0]
    ok = tm.is_watertight and abs(b[0][2]) < 0.05 and all(s <= 254.0 for s in size)
    return {
        "file": out_path.name,
        "watertight": bool(tm.is_watertight),
        "zmin_mm": round(float(b[0][2]), 3),
        "size_mm": [round(float(x), 1) for x in size],
        "vol_cm3": round(float(tm.volume) / 1000.0, 2),
        "bed_ok": bool(ok),
        "note": note,
    }


def export_document(path, exports, output_dir):
    doc = App.openDocument(str(path))
    try:
        items = []
        for obj_nm, fname, ax, deg, note in exports:
            obj = doc.getObject(obj_nm)
            if obj is None:
                raise RuntimeError(f"Missing {obj_nm} in {path.name}, required for {fname}")
            if obj.isDerivedFrom("Mesh::Feature"):
                item = orient_and_export_mesh(obj.Mesh, ax, deg, output_dir / fname, note)
            else:
                item = orient_and_export_shape(obj.Shape, ax, deg, output_dir / fname, note)
            items.append(item)
        return items
    finally:
        App.closeDocument(doc.Name)


def main(output_dir=None):
    if output_dir is None:
        build = ROOT / "build"
        build.mkdir(exist_ok=True)
        output_dir = Path(tempfile.mkdtemp(prefix="head-v2-stl-", dir=build))
    else:
        output_dir = Path(output_dir).resolve()
        output_dir.mkdir(parents=True, exist_ok=False)
    manifest = []

    # Match the gauge material to the final parts.
    coupon = make_fit_test_coupon()
    manifest.append(orient_and_export_shape(coupon, (1, 0, 0), 0, output_dir / "00_시험출력_공차게이지_20분.stl",
                                            "00부터 PETG HF로 시험. 일반 자동 서포트(빌드판 한정). 지지 제거 후 부싱·장공·접시머리·포획너트·STS3215 혼·M2 체결 확인"))

    # 1. Eye Rev6 Printed Parts (VERIFIED largest flat face DOWN!)
    eye_exports = [
        ("Eye_Unified_Frame", "01_눈_통합프레임.stl", (1, 0, 0), 180, "상단 평면 바닥밀착. 트리 서포트(빌드판 한정)와 외곽 브림 6 mm. M2 직결공 두 곳 지지 차단"),
        ("EyePitch_Cradle_1Piece", "02_눈상하_요람.stl", (1, 0, 0), 0, "양끝 여유 홈, 요람 하단 평면 밀착, 트리 서포트"),
        ("Eyeball_Left", "03_안구_좌.stl", (1, 0, 0), 0, "03·04는 같은 형상 한 쌍. 구면이 아래로 향하도록 단독 출력. 트리 서포트(내부 허용)와 안팎 브림 6 mm, 축 구멍 안쪽까지 제거"),
        ("Eyeball_Right", "04_안구_우.stl", (1, 0, 0), 0, "03·04는 같은 형상 한 쌍. 구면이 아래로 향하도록 단독 출력. 트리 서포트(내부 허용)와 안팎 브림 6 mm, 축 구멍 안쪽까지 제거"),
        ("EyeYaw_TieBar_Parallelogram", "05_눈좌우_타이바.stl", (1, 0, 0), 180, "넓은 상단(403 mm²) 바닥밀착 + 양끝 단차 1.2mm -> 트리서포트 ON"),
        ("EyeYaw_Horn", "06_눈좌우_구동암.stl", (1, 0, 0), 180, "180° 무절단 혼용 열린 홈, M3 접시자리 위로, 트리 서포트와 외곽 브림 6 mm"),
        ("EyePitch_Crank_Arm", "07_눈상하_크랭크.stl", (0, 1, 0), -90, "평면 지붕(222 mm²) 바닥밀착, 포켓 위쪽 -> 서포트 0!"),
        ("EyePitch_Link_Bar", "08_눈상하_링크24mm.stl", (0, 1, 0), 90, "공용품(08=16 x2)! 완전 평면(193 mm²) 눕힘 -> 서포트 0!"),
        ("Eyelid_Visor_1Piece", "09_눈꺼풀_일체형바이저.stl", (1, 0, 0), 0, "양끝 -1.1 mm 여유. 일반 자동 서포트(빌드판 한정 해제), 부싱 구멍 지지 차단, 브림 6 mm, 단독 출력"),
        ("Eyelid_Crank_Arm", "10_눈꺼풀_크랭크.stl", (0, 1, 0), 90, "평면 지붕(189 mm²) 바닥밀착, 포켓 위쪽 -> 서포트 0!"),
        ("Eyelid_Link_Bar", "11_눈꺼풀_링크28mm.stl", (0, 1, 0), 90, "완전 평면(222 mm²) 눕힘 -> 서포트 0!"),
    ]
    manifest.extend(export_document(EYE_FCSTD, eye_exports, output_dir))

    # The arm filenames are retained for compatibility. Support the nut pockets on 13 and 14.
    jaw_exports = [
        ("Jaw_Chassis_Bridge", "12_턱_마운트브릿지.stl", (1, 0, 0), 180, "상단 가로대(Z=207.75) 바닥밀착, TMJ 다리 수직 성장 -> 트리서포트 최소!"),
        ("Jaw_Arm_Left_Drive", "13_턱_좌구동암_서포트0.stl", (0, 1, 0), +90, "내측 X=-36.8 평면(501 mm²) 바닥밀착. 일반 자동 서포트(빌드판 한정)로 너트 홈 2곳 지지"),
        ("Jaw_Arm_Right_Support", "14_턱_우지지암_서포트0.stl", (0, 1, 0), -90, "내측 X=+36.8 평면(305 mm²) 바닥밀착. 일반 자동 서포트(빌드판 한정)로 너트 홈 2곳 지지"),
        ("Jaw_Crank_Arm", "15_턱_구동크랭크.stl", (0, 1, 0), +90, "평면 지붕(175 mm²) 바닥밀착, 포켓 위쪽 -> 서포트 0!"),
        ("Jaw_Link_Bar_24mm", "16_턱_링크24mm.stl", (0, 1, 0), +90, "공용품(08=16 x2)! 완전 평면(193 mm²) -> 서포트 0!"),
    ]
    jaw_mesh = ("Shell_Jaw", "24_아래턱_체결가공.stl", (1, 0, 0), 0, "턱 바닥 아래로, 트리 서포트(빌드판 한정), 브림 6 mm. 첫 층 0.22 mm, 이후 0.18 mm. 어금니 끝 확인")
    manifest.extend(export_document(JAW_FCSTD, jaw_exports + [jaw_mesh], output_dir))

    # 3. 2-Axis Neck + Head Main Spine Printed Parts (VERIFIED HUGE FLAT BED FACES!)
    neck_exports = [
        ("Neck_Base_Stand", "17_목_바닥받침_Ø180.stl", (1, 0, 0), 0, "바닥 Ø180 밀착, ID4 6×12 출구와 M2 기둥 4개. 4벽·25%, 일반 자동 서포트(빌드판 한정 해제), 측면 너트 홈 2곳 지지 제거"),
        ("Neck_Yaw_Clamp", "18_목_좌우고정덮개.stl", (1, 0, 0), 0, "양끝 보강, 접시자리 2개, 바닥 평면 밀착, 서포트 없음"),
        ("Neck_Yaw_Column", "19_목_중간기둥.stl", (1, 0, 0), 0, "하단 원형 플랜지(Ø33, ~800 mm²) 바닥밀착, 23° 완만곡선 -> 트리서포트 최소!"),
        ("Neck_Pitch_Retain_Bar", "20_목_상하고정바.stl", (1, 0, 0), -90, "가로 체결부 보강, 접시자리 2개, 후면 바닥 밀착, 서포트 없음"),
        ("Head_Main_Spine", "21_머리_메인척추.stl", (1, 0, 0), +90, "앞해골 접시자리 3개, 착좌 후 진입 길이 확인, 트리 서포트와 브림 6 mm"),
        ("Shell_Front_Full", "22_앞해골_풀가공.stl", (1, 0, 0), -90, "양쪽 눈 바깥 여유 홈과 안쪽 보강. 방향 유지, 일반 자동 Snug(빌드판 한정 해제). 3MF의 지지 차단 유지, M3 구멍 4곳과 눈 옆 가장자리 확인"),
        ("Shell_Rear_Cover", "23_뒤해골_정비덮개.stl", (1, 0, 0), +90, "정비덮개 측면 접시자리 4개, 절단면 밀착, 트리 서포트"),
    ]
    manifest.extend(export_document(NECK_FCSTD, neck_exports, output_dir))
    manifest.sort(key=lambda item: item["file"])
    exported = [item["file"].split("_", 1)[0] for item in manifest]
    expected = [f"{i:02d}" for i in range(25)]
    if exported != expected:
        raise RuntimeError(f"Expected one STL per part 00-24, got {exported}")

    print("=== R5 V2.1 BAMBU LAB P2S PRINT PACK EXPORT SUMMARY ===")
    all_ok = True
    tot_vol = 0.0
    for item in manifest:
        all_ok &= item["bed_ok"]
        tot_vol += item["vol_cm3"]
        sz = "x".join(f"{v:.0f}" for v in item["size_mm"])
        print(f"  {'OK' if item['bed_ok'] else 'FAIL'} | {item['file']:32s} | {sz:14s} mm | bot={item.get('bot_area_mm2',0):7.1f} top={item.get('top_area_mm2',0):7.1f} | {item['vol_cm3']:6.1f} cm3 | WT={item['watertight']}")
    print(f"TOTAL {len(manifest)} STL files exported to {output_dir} | Total solid volume = {tot_vol:.1f} cm3")
    (output_dir / "print_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print("STL CHECKS:", "PASS" if all_ok else "CHECK WARNINGS!")
    return 0 if all_ok else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, help="New output directory. Existing directories are never overwritten.")
    raise SystemExit(main(parser.parse_args().output_dir))
