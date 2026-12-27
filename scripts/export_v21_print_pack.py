# -*- coding: utf-8 -*-
"""R5 V2.1 Bambu Lab P2S Ready-to-Slice Print Pack Exporter (`Zmin = 0.00 mm`, Optimal Flat Bed Orientations!)

Exports ALL V2.1 6-Axis printed parts (Eye Rev6 + Jaw Rev4 + 2-Axis Neck/Spine + Machined Skulls + 20-Min Fit Test Coupon)
already oriented DEAD FLAT on their optimal FDM print face (`Zmin = 0.00 mm`) into `D:\\head\\환경\\cache\\v2_print_stl\\`!
Verifies every single exported STL is watertight (`is_watertight`) and fits inside Bambu P2S (`256 x 256 x 256 mm`).
"""

import os
import sys

sys.path.insert(0, r"D:\head\환경\deps313")
import FreeCAD as App
import Mesh
import MeshPart
import Part
from FreeCAD import Vector as V

import json
import math
from pathlib import Path
import numpy as np
import trimesh

EYE_FCSTD = Path(r"D:\head\R5-V2-눈완성.FCStd")
JAW_FCSTD = Path(r"D:\head\R5-V2-턱완성.FCStd")
NECK_FCSTD = Path(r"D:\head\R5-V2-목완성.FCStd")
SKULL_DIR = Path(r"D:\head\환경\cache\v2_skull")
OUT_DIR = Path(r"D:\head\환경\cache\v2_print_stl")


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
    """20-Minute Bambu P2S PLA/PETG Tolerance & Hardware Verification Coupon (`68 x 30 x 6.0 mm`):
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


def orient_and_export_stl(in_stl, rot_axis, rot_deg, out_path, note=""):
    tm = trimesh.load_mesh(in_stl, process=True)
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


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = []

    # 0. 20-Minute PLA/PETG Fit Test Coupon!
    coupon = make_fit_test_coupon()
    manifest.append(orient_and_export_shape(coupon, (1, 0, 0), 0, OUT_DIR / "00_시험출력_공차게이지_20분.stl",
                                            "제일 먼저 20분 출력! M3부싱/슬롯/접시볼트/포획너트/STS3215혼 공차 확인"))

    # 1. Eye Rev6 Printed Parts (VERIFIED largest flat face DOWN!)
    edoc = App.openDocument(str(EYE_FCSTD))
    eye_exports = [
        ("Eye_Unified_Frame", "01_눈_통합프레임.stl", (1, 0, 0), 180, "상단 평면 바닥밀착, 트리서포트 ON"),
        ("EyePitch_Cradle_1Piece", "02_눈상하_요람.stl", (1, 0, 0), 0, "하단 평면(357 mm²) 바닥밀착, 소량 트리서포트"),
        ("Eyeball_Left", "03_안구_좌.stl", (1, 0, 0), 0, "공용품(03=04 x2)! 구면 하단 -> 트리서포트 + 외곽 브림 6 mm ON, 대형출력 분리"),
        ("Eyeball_Right", "04_안구_우.stl", (1, 0, 0), 0, "공용품(03=04 x2)! 구면 하단 -> 트리서포트 + 외곽 브림 6 mm ON, 대형출력 분리"),
        ("EyeYaw_TieBar_Parallelogram", "05_눈좌우_타이바.stl", (1, 0, 0), 180, "넓은 상단(403 mm²) 바닥밀착 + 양끝 단차 1.2mm -> 트리서포트 ON"),
        ("EyeYaw_Horn", "06_눈좌우_구동암.stl", (1, 0, 0), 180, "평면 지붕(99 mm²) 바닥밀착 + 플랜지 1.95mm -> 트리서포트 + 브림 6 mm ON"),
        ("EyePitch_Crank_Arm", "07_눈상하_크랭크.stl", (0, 1, 0), -90, "평면 지붕(222 mm²) 바닥밀착, 포켓 위쪽 -> 서포트 0!"),
        ("EyePitch_Link_Bar", "08_눈상하_링크24mm.stl", (0, 1, 0), 90, "공용품(08=16 x2)! 완전 평면(193 mm²) 눕힘 -> 서포트 0!"),
        ("Eyelid_Visor_1Piece", "09_눈꺼풀_일체형바이저.stl", (1, 0, 0), 0, "양끝 -1.1 mm 여유 확보! 트리서포트 + 브림 6 mm ON, 대형출력 분리"),
        ("Eyelid_Crank_Arm", "10_눈꺼풀_크랭크.stl", (0, 1, 0), 90, "평면 지붕(189 mm²) 바닥밀착, 포켓 위쪽 -> 서포트 0!"),
        ("Eyelid_Link_Bar", "11_눈꺼풀_링크28mm.stl", (0, 1, 0), 90, "완전 평면(222 mm²) 눕힘 -> 서포트 0!"),
    ]
    for obj_nm, fname, ax, deg, note in eye_exports:
        o = edoc.getObject(obj_nm)
        if o is not None:
            manifest.append(orient_and_export_shape(o.Shape, ax, deg, OUT_DIR / fname, note))
    App.closeDocument(edoc.Name)

    # 2. Jaw Rev4 Printed Parts (TRUE FLAT-BED ZERO-SUPPORT ARMS — SIGNS VERIFIED!)
    jdoc = App.openDocument(str(JAW_FCSTD))
    jaw_exports = [
        ("Jaw_Chassis_Bridge", "12_턱_마운트브릿지.stl", (1, 0, 0), 180, "상단 가로대(Z=207.75) 바닥밀착, TMJ 다리 수직 성장 -> 트리서포트 최소!"),
        ("Jaw_Arm_Left_Drive", "13_턱_좌구동암_서포트0.stl", (0, 1, 0), +90, "내측 X=-36.8 완전평면(501 mm²) 바닥밀착 -> 서포트 0!"),
        ("Jaw_Arm_Right_Support", "14_턱_우지지암_서포트0.stl", (0, 1, 0), -90, "내측 X=+36.8 완전평면(305 mm²) 바닥밀착 -> 서포트 0!"),
        ("Jaw_Crank_Arm", "15_턱_구동크랭크.stl", (0, 1, 0), +90, "평면 지붕(175 mm²) 바닥밀착, 포켓 위쪽 -> 서포트 0!"),
        ("Jaw_Link_Bar_24mm", "16_턱_링크24mm.stl", (0, 1, 0), +90, "공용품(08=16 x2)! 완전 평면(193 mm²) -> 서포트 0!"),
    ]
    for obj_nm, fname, ax, deg, note in jaw_exports:
        o = jdoc.getObject(obj_nm)
        if o is not None:
            manifest.append(orient_and_export_shape(o.Shape, ax, deg, OUT_DIR / fname, note))
    App.closeDocument(jdoc.Name)

    # 3. 2-Axis Neck + Head Main Spine Printed Parts (VERIFIED HUGE FLAT BED FACES!)
    ndoc = App.openDocument(str(NECK_FCSTD))
    neck_exports = [
        ("Neck_Base_Stand", "17_목_바닥받침_Ø180.stl", (1, 0, 0), 0, "바닥 Ø180 그대로 밀착, ID4 6x12 관통출구 + 보드 기둥4(M2), 벽 4줄/채움 25%"),
        ("Neck_Yaw_Clamp", "18_목_좌우고정덮개.stl", (1, 0, 0), 0, "완전 평면(547 mm²), 서포트 0"),
        ("Neck_Yaw_Column", "19_목_중간기둥.stl", (1, 0, 0), 0, "하단 원형 플랜지(Ø33, ~800 mm²) 바닥밀착, 23° 완만곡선 -> 트리서포트 최소!"),
        ("Neck_Pitch_Retain_Bar", "20_목_상하고정바.stl", (1, 0, 0), -90, "후면 평면(Y=+31.05, 1,182 mm²) 바닥밀착, L자 후크 수직 성장 -> 서포트 0!"),
        ("Head_Main_Spine", "21_머리_메인척추.stl", (1, 0, 0), +90, "M3x20 평받침 상향성장(서포트0) + 트리서포트(빌드플레이트만) + 외곽 브림 6 mm ON"),
    ]
    for obj_nm, fname, ax, deg, note in neck_exports:
        o = ndoc.getObject(obj_nm)
        if o is not None:
            manifest.append(orient_and_export_shape(o.Shape, ax, deg, OUT_DIR / fname, note))
    App.closeDocument(ndoc.Name)

    # 4. Machined Watertight Skulls (Front, Rear Cover, Jaw)
    manifest.append(orient_and_export_stl(SKULL_DIR / "skull_front_v2_full.stl", (1, 0, 0), -90,
                                          OUT_DIR / "22_앞해골_풀가공.stl", "절단면(Y=+11.8) 바닥밀착 -> 트리서포트 최소!"))
    manifest.append(orient_and_export_stl(SKULL_DIR / "skull_rear_v2_cover.stl", (1, 0, 0), +90,
                                          OUT_DIR / "23_뒤해골_정비덮개.stl", "절단면(Y=+11.8) 바닥밀착 -> 거의 서포트 0!"))
    manifest.append(orient_and_export_stl(SKULL_DIR / "skull_jaw_v2_machined.stl", (1, 0, 0), 0,
                                          OUT_DIR / "24_아래턱_체결가공.stl", "턱 바닥 아래로, 트리서포트"))

    print("=== R5 V2.1 BAMBU LAB P2S PRINT PACK EXPORT SUMMARY ===")
    all_ok = True
    tot_vol = 0.0
    for item in manifest:
        all_ok &= item["bed_ok"]
        tot_vol += item["vol_cm3"]
        sz = "x".join(f"{v:.0f}" for v in item["size_mm"])
        print(f"  {'OK' if item['bed_ok'] else 'FAIL'} | {item['file']:32s} | {sz:14s} mm | bot={item.get('bot_area_mm2',0):7.1f} top={item.get('top_area_mm2',0):7.1f} | {item['vol_cm3']:6.1f} cm3 | WT={item['watertight']}")
    print(f"TOTAL {len(manifest)} STL files exported to {OUT_DIR} | Total solid vol = {tot_vol:.1f} cm3 (~{tot_vol * 0.65:.0f} g PLA printed!)")
    (OUT_DIR / "print_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print("PRINT PACK STATUS:", "100% READY FOR BAMBU STUDIO!" if all_ok else "CHECK WARNINGS!")
    sys.stdout.flush()
    os._exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
