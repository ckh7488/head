# -*- coding: utf-8 -*-
"""6-axis MuJoCo load estimate for the head at 6 V, with a 7.4 V neck reference.

The yaw linkage uses CAD solid inertias. Other bodies use a mix of mesh,
bounding box and lumped estimates. The motor checks compare peak torque,
RMS torque and speed. They exclude backlash, impacts and the 5 N abuse test.
"""

import os
import sys

sys.path.insert(0, r"D:\head\환경\deps313")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import FreeCAD as App
import Part

import json
import math
from pathlib import Path
import numpy as np
import trimesh
import mujoco
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EYE_FCSTD = Path(r"D:\head\R5-V2-눈완성.FCStd")
JAW_FCSTD = Path(r"D:\head\R5-V2-턱완성.FCStd")
NECK_FCSTD = Path(r"D:\head\R5-V2-목완성.FCStd")
SKULL_DIR = Path(r"D:\head\환경\cache\v2_skull")

FRONT_STL = SKULL_DIR / "skull_front_v2_full.stl"
REAR_STL = SKULL_DIR / "skull_rear_v2_cover.stl"
JAW_STL = SKULL_DIR / "skull_jaw_v2_machined.stl"
SKULL_META = SKULL_DIR / "skull_meta_v2.json"

OUT_XML = Path(r"D:\head\검토\R5-V2-눈-인계\r5_v21_head_6axis.xml")
OUT_JSON = Path(r"D:\head\검토\R5-V2-눈-인계\측정-mujoco-6axis.json")
OUT_XML_6V = Path(r"D:\head\검토\R5-V2-눈-인계\r5_v21_head_6axis_6V.xml")
OUT_JSON_6V = Path(r"D:\head\검토\R5-V2-눈-인계\측정-mujoco-6axis-6V.json")
OUT_PNG = Path(r"C:\Users\c\.gemini\antigravity\brain\24b21629-846d-4821-a34e-955fa6e92609\scratch\v21_mujoco_6axis.png")

RHO_SOLID = 1270.0       # kg/m^3 solid PETG/PLA
RHO_PRINT = 650.0        # kg/m^3 realistic 3-wall + 25% infill shell (~51% solid)
RHO_STEEL = 7850.0
RHO_POM = 1420.0        # assumed for the supplied 1-arm horn

# SCS0009 (6V) limits (spec/conditions.md Sec 5: 50% peak, 20% continuous)
SCS_STALL = 225.6        # N*mm (2.3 kgf*cm)
SCS_PEAK = 112.8         # 50%
SCS_CONT = 45.12         # 20%
SCS_MAX_DPS = 600.0

# STS3215-C001 official 6.0V (primary single-rail!) & 7.4V comparison (STS3215-C001 datasheet p.3)
STS_STALL_6V = 1618.1    # N*mm (16.5 kgf*cm @ 6.0V)
STS_PEAK_6V = 809.05     # 50% at 6.0V
STS_CONT_6V = 323.62     # 20% at 6.0V
STS_MAX_DPS_6V = 252.1   # 0.238 s / 60 deg at 6.0V

STS_STALL_7V4 = 1912.0   # N*mm (19.5 kgf*cm @ 7.4V)
STS_STALL_12V = 2942.0   # N*mm
STS_PEAK_7V4 = 956.0     # 50% at 7.4V
STS_CONT_7V4 = 382.4     # 20% at 7.4V
STS_MAX_DPS = 260.0      # ~0.22 s / 60 deg at 7.4V

PITCH_Y, PITCH_Z = 0.01450, 0.15400
YAW_Y = 0.03500


def shape_com_mm(sh):
    sols = sh.Solids
    if not sols:
        c = sh.BoundBox.Center
        return np.array([c.x, c.y, c.z], dtype=float)
    tot_v = sum(s.Volume for s in sols)
    return np.array([
        sum(s.Volume * s.CenterOfMass.x for s in sols) / tot_v,
        sum(s.Volume * s.CenterOfMass.y for s in sols) / tot_v,
        sum(s.Volume * s.CenterOfMass.z for s in sols) / tot_v,
    ], dtype=float)


def shape_props(sh, rho):
    m = sh.Volume * 1e-9 * rho
    c = shape_com_mm(sh) * 1e-3
    bb = sh.BoundBox
    lx, ly, lz = max(bb.XLength * 1e-3, 0.004), max(bb.YLength * 1e-3, 0.004), max(bb.ZLength * 1e-3, 0.004)
    I = np.array([m * (ly * ly + lz * lz) / 12.0, m * (lx * lx + lz * lz) / 12.0, m * (lx * lx + ly * ly) / 12.0])
    return m, c, np.maximum(I, 1e-9)


def mesh_props(stl_path, rho):
    tm = trimesh.load_mesh(stl_path, process=True)
    m = tm.volume * 1e-9 * rho
    c = np.array(tm.center_mass, dtype=float) * 1e-3
    I = np.abs(np.diag(tm.moment_inertia)) * 1e-15 * rho
    return m, c, np.maximum(I, 1e-8)


def combine_props(items):
    tot_m = sum(m for m, _, _ in items)
    com = sum(m * c for m, c, _ in items) / tot_m
    I = np.zeros(3)
    for m, c, di in items:
        d = c - com
        I[0] += di[0] + m * (d[1] ** 2 + d[2] ** 2)
        I[1] += di[1] + m * (d[0] ** 2 + d[2] ** 2)
        I[2] += di[2] + m * (d[0] ** 2 + d[1] ** 2)
    return tot_m, com, np.maximum(I, 1e-9)


def solve_fourbar_pin(my, mz, r_cr, ty, tz, L, pick="forward"):
    dy, dz = ty - my, tz - mz
    d = math.hypot(dy, dz)
    a = (r_cr ** 2 - L ** 2 + d ** 2) / (2.0 * d)
    h = math.sqrt(max(0.0, r_cr ** 2 - a ** 2))
    py, pz = my + a * dy / d, mz + a * dz / d
    c1 = (py + h * dz / d, pz - h * dy / d)
    c2 = (py - h * dz / d, pz + h * dy / d)
    return (c1 if c1[1] < c2[1] else c2) if pick == "lower" else (c1 if c1[0] < c2[0] else c2)


def eye_yaw_inertias(doc):
    """Use the assembled CAD pose for 02, 05, 06 and the two eyes, in SI units."""
    def body(name):
        return doc.getObject(name).Shape

    def solid_props(solid, rho):
        com = solid.CenterOfMass
        inertia = np.array(solid.MatrixOfInertia.A).reshape(4, 4)[:3, :3]
        return solid.Volume * rho * 1e-9, np.array([com.x, com.y, com.z]) * 1e-3, inertia * rho * 1e-15

    def rigid(*parts, extra=()):
        props = [solid_props(s, rho) for sh, rho in parts for s in sh.Solids] + list(extra)
        mass = sum(m for m, _, _ in props)
        center = sum(m * c for m, c, _ in props) / mass
        tensor = np.zeros((3, 3))
        for m, c, inertia in props:
            d = c - center
            tensor += inertia + m * (np.dot(d, d) * np.eye(3) - np.outer(d, d))
        return mass, center, tensor

    # Ordering follows the compounds in build_v21_eyes_step3.build_pose.
    pin = body("EyeYaw_M3_Pins_5").Solids
    nut = body("M3_Nuts_11_Total").Solids
    bush = body("M3_Bushings_OD5xL3_7").Solids
    m2 = body("SCS0009_M2_Screws_9").Solids
    horn = body("SCS0009_Stock_Horns_3").Solids[0]
    washer = body("DIN125_M2_Washers_3").Solids[0]
    def hardware(*parts):
        # Steel density for the complete fastener envelopes, including bushings.
        return Part.makeCompound(list(parts)), RHO_STEEL

    left = rigid((body("Eyeball_Left"), RHO_SOLID), hardware(pin[0], nut[2]))
    right = rigid((body("Eyeball_Right"), RHO_SOLID), hardware(pin[1], nut[3]))
    tie = rigid((body("EyeYaw_TieBar_Parallelogram"), RHO_SOLID),
                hardware(pin[2], pin[3], nut[4], nut[5], bush[0], bush[1]))
    arm = rigid((body("EyeYaw_Horn"), RHO_SOLID), (horn, RHO_POM),
                hardware(pin[4], nut[6], bush[2], m2[0], washer))
    motor_center = shape_com_mm(body("EyeYaw_Motor_SCS0009")) * 1e-3
    motor = (0.013, motor_center, np.diag([8e-7, 1.2e-6, 8e-7]))
    cradle = rigid((body("EyePitch_Cradle_1Piece"), RHO_SOLID),
                   hardware(m2[3], m2[4]), extra=[motor])
    return left, right, tie, arm, cradle


def full_inertia(tensor):
    # MJCF order is Ixx, Iyy, Izz, Ixy, Ixz, Iyz.
    return " ".join(f"{x:.10g}" for x in tensor[[0, 1, 2, 0, 0, 1], [0, 1, 2, 1, 2, 2]])


def extract_all_inertias():
    meta = json.loads(SKULL_META.read_text(encoding="utf-8"))
    edoc = App.openDocument(str(EYE_FCSTD))
    jdoc = App.openDocument(str(JAW_FCSTD))
    ndoc = App.openDocument(str(NECK_FCSTD))

    eye_l, eye_r, tie, y_arm, cradle_full = eye_yaw_inertias(edoc)

    p_crank = shape_props(edoc.getObject("EyePitch_Crank_Arm").Shape, RHO_SOLID)
    p_link = shape_props(edoc.getObject("EyePitch_Link_Bar").Shape, RHO_SOLID)
    visor = shape_props(edoc.getObject("Eyelid_Visor_1Piece").Shape, RHO_SOLID)
    l_crank = shape_props(edoc.getObject("Eyelid_Crank_Arm").Shape, RHO_SOLID)
    l_link = shape_props(edoc.getObject("Eyelid_Link_Bar").Shape, RHO_SOLID)

    arm_l = shape_props(jdoc.getObject("Jaw_Arm_Left_Drive").Shape, RHO_SOLID)
    arm_r = shape_props(jdoc.getObject("Jaw_Arm_Right_Support").Shape, RHO_SOLID)
    cheek_hw = (0.011, np.array([0.0, -0.010, 0.152]), np.array([2.5e-5, 2e-6, 2.5e-5]))
    jaw_norm = combine_props([mesh_props(JAW_STL, RHO_PRINT), arm_l, arm_r, cheek_hw])
    jaw_heavy = combine_props([mesh_props(JAW_STL, RHO_SOLID), arm_l, arm_r, cheek_hw])
    j_crank = shape_props(jdoc.getObject("Jaw_Crank_Arm").Shape, RHO_SOLID)
    j_link = shape_props(jdoc.getObject("Jaw_Link_Bar_24mm").Shape, RHO_SOLID)

    # Head Rigid Chassis (fixed to Pitch axis!):
    # FrontSkull + RearSkull + Head_Main_Spine + Eye_Unified_Frame + Jaw_Chassis_Bridge + 3x SCS0009 + Camera + Bolts/Wires
    eye_frame = shape_props(edoc.getObject("Eye_Unified_Frame").Shape, RHO_SOLID)
    jaw_bridge = shape_props(jdoc.getObject("Jaw_Chassis_Bridge").Shape, RHO_SOLID)
    head_spine = shape_props(ndoc.getObject("Head_Main_Spine").Shape, RHO_SOLID)

    fixed_head_extras = [
        eye_frame, jaw_bridge, head_spine,
        (0.013, np.array([0.010, -0.020, 0.221]), np.array([1e-6, 1e-6, 1e-6])),     # EyePitch SCS0009
        (0.013, np.array([-0.009, -0.048, 0.236]), np.array([1e-6, 1e-6, 1e-6])),    # Eyelid SCS0009
        (0.013, np.array([-0.055, +0.019, 0.212]), np.array([1e-6, 1e-6, 1e-6])),    # Jaw SCS0009
        (0.018, np.array([0.0, -0.080, 0.165]), np.array([3e-6, 3e-6, 3e-6])),       # 32x32 UVC Camera + USB plug
        (0.045, np.array([0.0, +0.005, 0.205]), np.array([2e-5, 2e-5, 2e-5])),       # Fixed hardware and wiring allowance, not measured
    ]
    head_rigid_norm = combine_props([mesh_props(FRONT_STL, RHO_PRINT), mesh_props(REAR_STL, RHO_PRINT)] + fixed_head_extras)
    head_rigid_heavy = combine_props([mesh_props(FRONT_STL, RHO_SOLID), mesh_props(REAR_STL, RHO_SOLID)] + fixed_head_extras)

    # Neck Yaw Column (rotates around Yaw Z at (0, +35 mm), carries Pitch STS3215 55 g!)
    yaw_col = shape_props(ndoc.getObject("Neck_Yaw_Column").Shape, RHO_SOLID)
    pitch_bar = shape_props(ndoc.getObject("Neck_Pitch_Retain_Bar").Shape, RHO_SOLID)
    pitch_mot = (0.055, np.array([0.0, PITCH_Y, PITCH_Z - 0.012]), np.array([1.2e-5, 1.5e-5, 1.0e-5]))
    neck_col_full = combine_props([yaw_col, pitch_bar, pitch_mot])

    App.closeDocument(edoc.Name)
    App.closeDocument(jdoc.Name)
    App.closeDocument(ndoc.Name)

    return {
        "meta": meta,
        "eye_l": eye_l, "eye_r": eye_r, "tie": tie, "y_arm": y_arm,
        "cradle": cradle_full, "p_crank": p_crank, "p_link": p_link,
        "visor": visor, "l_crank": l_crank, "l_link": l_link,
        "jaw_norm": jaw_norm, "jaw_heavy": jaw_heavy, "j_crank": j_crank, "j_link": j_link,
        "head_norm": head_rigid_norm, "head_heavy": head_rigid_heavy,
        "neck_col": neck_col_full,
    }


def fmt3(a): return f"{a[0]:.6f} {a[1]:.6f} {a[2]:.6f}"
def fmt3e(a): return f"{a[0]:.6e} {a[1]:.6e} {a[2]:.6e}"


def build_6axis_mjcf(props, heavy=False, scs_fric=0.0015, sts_fric=0.008, voltage=7.4):
    meta = props["meta"]
    orb_x = abs(meta["orbit_left"][0]) * 1e-3
    eye_y = (meta["orbit_left"][1] + 3.5) * 1e-3
    eye_z = meta["orbit_left"][2] * 1e-3

    ey_x, ey_y, ey_z = -0.00570, -0.03500, 0.18690
    steer_r = 0.01350
    ep_x, ep_y, ep_z = 0.01055, -0.02050, 0.22100
    p_lug_y, p_lug_z = -0.03700, eye_z
    hp_y, hp_z = [v * 1e-3 for v in solve_fourbar_pin(-20.5, 221.0, 19.5, -37.0, eye_z * 1e3, 24.0, "forward")]

    lid_x, lid_y, lid_z = -0.00905, -0.04800, 0.23550
    l_lug_y = eye_y + 0.0250 * math.cos(math.radians(62.0))
    l_lug_z = eye_z + 0.0250 * math.sin(math.radians(62.0))
    hl_y, hl_z = [v * 1e-3 for v in solve_fourbar_pin(-48.0, 235.5, 15.5, l_lug_y * 1e3, l_lug_z * 1e3, 28.0, "lower")]

    jaw_y = meta["jaw_condyle_left"][1] * 1e-3
    jaw_z = meta["jaw_condyle_left"][2] * 1e-3
    jm_x, jm_y, jm_z = -0.03530, 0.01900, 0.21200
    j_lug_y = jaw_y + 0.0260 * math.cos(math.radians(10.0))
    j_lug_z = jaw_z + 0.0260 * math.sin(math.radians(10.0))
    hj_y, hj_z = [v * 1e-3 for v in solve_fourbar_pin(19.0, 212.0, 14.0, j_lug_y * 1e3, j_lug_z * 1e3, 24.0, "forward")]

    def rel(p, orig):
        m, c, I = p
        return m, c - np.array(orig), I

    m_nc, c_nc, i_nc = rel(props["neck_col"], (0.0, YAW_Y, 0.0))
    head_p = props["head_heavy"] if heavy else props["head_norm"]
    m_hd, c_hd, i_hd = rel(head_p, (0.0, PITCH_Y, PITCH_Z))

    m_cr, c_cr, i_cr = rel(props["cradle"], (0.0, eye_y, eye_z))
    m_el, c_el, i_el = rel(props["eye_l"], (-orb_x, eye_y, eye_z))
    m_er, c_er, i_er = rel(props["eye_r"], (+orb_x, eye_y, eye_z))
    m_ya, c_ya, i_ya = rel(props["y_arm"], (ey_x, ey_y, ey_z))
    m_tb, c_tb, i_tb = rel(props["tie"], (-orb_x, eye_y + steer_r, eye_z - 0.00949))
    m_pc, c_pc, i_pc = rel(props["p_crank"], (ep_x, ep_y, ep_z))
    m_pl, c_pl, i_pl = rel(props["p_link"], (ep_x, hp_y, hp_z))
    m_vs, c_vs, i_vs = rel(props["visor"], (0.0, eye_y, eye_z))
    m_lc, c_lc, i_lc = rel(props["l_crank"], (lid_x, lid_y, lid_z))
    m_ll, c_ll, i_ll = rel(props["l_link"], (lid_x, hl_y, hl_z))
    jaw_p = props["jaw_heavy"] if heavy else props["jaw_norm"]
    m_jw, c_jw, i_jw = rel(jaw_p, (0.0, jaw_y, jaw_z))
    m_jc, c_jc, i_jc = rel(props["j_crank"], (jm_x, jm_y, jm_z))
    m_jl, c_jl, i_jl = rel(props["j_link"], (jm_x, hj_y, hj_z))

    # Relative positions inside `head_chassis` (whose origin is Pitch axis `(0, PITCH_Y, PITCH_Z)`)
    def hp(x, y, z):
        return fmt3((x, y - PITCH_Y, z - PITCH_Z))

    total_head_g = (head_p[0] + jaw_p[0] + props["cradle"][0] + props["eye_l"][0] + props["eye_r"][0] +
                    props["tie"][0] + props["y_arm"][0] + props["visor"][0]) * 1e3
    f_b = scs_fric

    xml = f"""<mujoco model="R5_V21_Full_6Axis_Head_Neck">
  <compiler angle="radian" balanceinertia="true"/>
  <option timestep="0.0005" gravity="0 0 -9.81" integrator="implicitfast" solver="Newton" iterations="120" tolerance="1e-12"/>
  <default>
    <joint damping="0.00015" frictionloss="{f_b}" armature="0.00001"/>
    <geom contype="0" conaffinity="0" rgba="0.52 0.55 0.59 1"/>
  </default>
  <worldbody>
    <!-- NECK YAW COLUMN (STS3215 #1 at (0, +35 mm), Z-axis) -->
    <body name="neck_yaw_col" pos="{fmt3((0.0, YAW_Y, 0.0))}">
      <inertial pos="{fmt3(c_nc)}" mass="{m_nc:.6f}" diaginertia="{fmt3e(i_nc)}"/>
      <joint name="j_neck_yaw" type="hinge" axis="0 0 1" range="-0.82 0.82" damping="0.005" frictionloss="{sts_fric}" armature="0.002"/>
      <geom type="capsule" fromto="0 0 0.025 0 {PITCH_Y-YAW_Y:.6f} {PITCH_Z:.6f}" size="0.012" rgba="0.56 0.60 0.65 1"/>

      <!-- FULL HEAD CHASSIS (STS3215 #2 at (0, +14.5, 154.0 mm), X-axis) -->
      <body name="head_chassis" pos="{fmt3((0.0, PITCH_Y - YAW_Y, PITCH_Z))}">
        <inertial pos="{fmt3(c_hd)}" mass="{m_hd:.6f}" diaginertia="{fmt3e(i_hd)}"/>
        <joint name="j_neck_pitch" type="hinge" axis="1 0 0" range="-0.38 0.38" damping="0.005" frictionloss="{sts_fric}" armature="0.002"/>
        <geom type="sphere" pos="{fmt3(c_hd)}" size="0.070" rgba="0.84 0.83 0.80 0.25"/>

        <!-- 1. EYE PITCH CRADLE + LIVE EYE YAW PARALLELOGRAM -->
        <body name="eye_cradle" pos="{hp(0.0, eye_y, eye_z)}">
          <inertial pos="{fmt3(c_cr)}" mass="{m_cr:.9f}" fullinertia="{full_inertia(i_cr)}"/>
          <joint name="j_eye_pitch" type="hinge" axis="1 0 0" range="-0.40 0.40" frictionloss="{2*f_b}"/>
          <site name="s_pitch_lug" pos="{fmt3((ep_x, p_lug_y - eye_y, p_lug_z - eye_z))}" size="0.002"/>
          <body name="eyeball_L" pos="{fmt3((-orb_x, 0.0, 0.0))}">
            <inertial pos="{fmt3(c_el)}" mass="{m_el:.9f}" fullinertia="{full_inertia(i_el)}"/>
            <joint name="j_eye_yaw_L" type="hinge" axis="0 0 1" range="-0.55 0.55"/>
            <body name="tie_bar" pos="{fmt3((0.0, steer_r, -0.00949))}">
              <inertial pos="{fmt3(c_tb)}" mass="{m_tb:.9f}" fullinertia="{full_inertia(i_tb)}"/>
              <joint name="j_tie_L" type="hinge" axis="0 0 1"/>
              <site name="s_tie_R" pos="{fmt3((2*orb_x, 0.0, 0.0))}" size="0.0015"/>
              <site name="s_tie_H" pos="{fmt3((ey_x + orb_x, ey_y - eye_y, 0.0))}" size="0.0015"/>
            </body>
          </body>
          <body name="eyeball_R" pos="{fmt3((+orb_x, 0.0, 0.0))}">
            <inertial pos="{fmt3(c_er)}" mass="{m_er:.9f}" fullinertia="{full_inertia(i_er)}"/>
            <joint name="j_eye_yaw_R" type="hinge" axis="0 0 1" range="-0.55 0.55"/>
            <site name="s_eyeR_pin" pos="{fmt3((0.0, steer_r, -0.00949))}" size="0.0015"/>
          </body>
          <body name="eye_yaw_horn" pos="{fmt3((ey_x, ey_y - eye_y, ey_z - eye_z))}">
            <inertial pos="{fmt3(c_ya)}" mass="{m_ya:.9f}" fullinertia="{full_inertia(i_ya)}"/>
            <joint name="j_mot_eyeyaw" type="hinge" axis="0 0 1" frictionloss="0.0005" armature="0.00012"/>
            <site name="s_horn_pin" pos="{fmt3((0.0, steer_r, (eye_z - 0.00949) - ey_z))}" size="0.0015"/>
          </body>
        </body>

        <body name="pitch_crank" pos="{hp(ep_x, ep_y, ep_z)}">
          <inertial pos="{fmt3(c_pc)}" mass="{m_pc:.6f}" diaginertia="{fmt3e(i_pc)}"/>
          <joint name="j_mot_eyepitch" type="hinge" axis="1 0 0" frictionloss="0.0005" armature="0.00012"/>
          <body name="pitch_link" pos="{fmt3((0.0, hp_y - ep_y, hp_z - ep_z))}">
            <inertial pos="{fmt3(c_pl)}" mass="{m_pl:.6f}" diaginertia="{fmt3e(i_pl)}"/>
            <joint name="j_pitch_link" type="hinge" axis="1 0 0"/>
            <site name="s_pitch_link_end" pos="{fmt3((0.0, p_lug_y - hp_y, p_lug_z - hp_z))}" size="0.002"/>
          </body>
        </body>

        <!-- 2. EYELID VISOR + 4-BAR -->
        <body name="eyelid_visor" pos="{hp(0.0, eye_y, eye_z)}">
          <inertial pos="{fmt3(c_vs)}" mass="{m_vs:.6f}" diaginertia="{fmt3e(i_vs)}"/>
          <joint name="j_eyelid" type="hinge" axis="1 0 0" range="-0.05 1.10" frictionloss="{2*f_b}"/>
          <site name="s_lid_lug" pos="{fmt3((lid_x, l_lug_y - eye_y, l_lug_z - eye_z))}" size="0.002"/>
        </body>
        <body name="lid_crank" pos="{hp(lid_x, lid_y, lid_z)}">
          <inertial pos="{fmt3(c_lc)}" mass="{m_lc:.6f}" diaginertia="{fmt3e(i_lc)}"/>
          <joint name="j_mot_eyelid" type="hinge" axis="1 0 0" frictionloss="0.0005" armature="0.00012"/>
          <body name="lid_link" pos="{fmt3((0.0, hl_y - lid_y, hl_z - lid_z))}">
            <inertial pos="{fmt3(c_ll)}" mass="{m_ll:.6f}" diaginertia="{fmt3e(i_ll)}"/>
            <joint name="j_lid_link" type="hinge" axis="1 0 0"/>
            <site name="s_lid_link_end" pos="{fmt3((0.0, l_lug_y - hl_y, l_lug_z - hl_z))}" size="0.002"/>
          </body>
        </body>

        <!-- 3. JAW ASSEMBLY + LEFT TEMPLE 4-BAR -->
        <body name="jaw_assembly" pos="{hp(0.0, jaw_y, jaw_z)}">
          <inertial pos="{fmt3(c_jw)}" mass="{m_jw:.6f}" diaginertia="{fmt3e(i_jw)}"/>
          <joint name="j_jaw" type="hinge" axis="1 0 0" range="-0.02 0.38" frictionloss="{2*f_b}"/>
          <site name="s_jaw_lug" pos="{fmt3((jm_x, j_lug_y - jaw_y, j_lug_z - jaw_z))}" size="0.002"/>
        </body>
        <body name="jaw_crank" pos="{hp(jm_x, jm_y, jm_z)}">
          <inertial pos="{fmt3(c_jc)}" mass="{m_jc:.6f}" diaginertia="{fmt3e(i_jc)}"/>
          <joint name="j_mot_jaw" type="hinge" axis="1 0 0" frictionloss="0.0005" armature="0.00012"/>
          <body name="jaw_link" pos="{fmt3((0.0, hj_y - jm_y, hj_z - jm_z))}">
            <inertial pos="{fmt3(c_jl)}" mass="{m_jl:.6f}" diaginertia="{fmt3e(i_jl)}"/>
            <joint name="j_jaw_link" type="hinge" axis="1 0 0"/>
            <site name="s_jaw_link_end" pos="{fmt3((0.0, j_lug_y - hj_y, j_lug_z - hj_z))}" size="0.002"/>
          </body>
        </body>
      </body>
    </body>
  </worldbody>

  <equality>
    <connect name="eq_eye_R" site1="s_tie_R" site2="s_eyeR_pin" solref="0.001 1" solimp="0.995 0.999 0.00005"/>
    <connect name="eq_eye_H" site1="s_tie_H" site2="s_horn_pin" solref="0.001 1" solimp="0.995 0.999 0.00005"/>
    <connect name="eq_pitch" site1="s_pitch_link_end" site2="s_pitch_lug" solref="0.001 1" solimp="0.995 0.999 0.00005"/>
    <connect name="eq_lid"   site1="s_lid_link_end"   site2="s_lid_lug"   solref="0.001 1" solimp="0.995 0.999 0.00005"/>
    <connect name="eq_jaw"   site1="s_jaw_link_end"   site2="s_jaw_lug"   solref="0.001 1" solimp="0.995 0.999 0.00005"/>
  </equality>

  <actuator>
    <!-- 2x Feetech STS3215-C001 ({voltage:.1f}V stall = +-{STS_STALL_6V/1000.0 if voltage <= 6.1 else STS_STALL_7V4/1000.0:.4f} N*m!) -->
    <position name="act_neckyaw"   joint="j_neck_yaw"     kp="18.0" kv="0.55"  forcerange="-{STS_STALL_6V/1000.0 if voltage <= 6.1 else STS_STALL_7V4/1000.0:.4f} {STS_STALL_6V/1000.0 if voltage <= 6.1 else STS_STALL_7V4/1000.0:.4f}"/>
    <position name="act_neckpitch" joint="j_neck_pitch"   kp="22.0" kv="0.65"  forcerange="-{STS_STALL_6V/1000.0 if voltage <= 6.1 else STS_STALL_7V4/1000.0:.4f} {STS_STALL_6V/1000.0 if voltage <= 6.1 else STS_STALL_7V4/1000.0:.4f}"/>
    <!-- 4x Feetech SCS0009 (6V stall = +-0.2256 N*m!) -->
    <position name="act_eyeyaw"    joint="j_mot_eyeyaw"   kp="1.5"  kv="0.035" forcerange="-0.2256 0.2256"/>
    <position name="act_eyepitch"  joint="j_mot_eyepitch" kp="1.8"  kv="0.045" forcerange="-0.2256 0.2256"/>
    <position name="act_eyelid"    joint="j_mot_eyelid"   kp="1.5"  kv="0.035" forcerange="-0.2256 0.2256"/>
    <position name="act_jaw"       joint="j_mot_jaw"      kp="2.0"  kv="0.050" forcerange="-0.2256 0.2256"/>
  </actuator>
</mujoco>
"""
    return xml, {
        "total_head_mass_g": round(total_head_g, 1),
        "head_rigid_mass_g": round(head_p[0] * 1e3, 1),
        "head_rigid_com_mm": [round(x * 1e3, 1) for x in head_p[1]],
        "jaw_mass_g": round(jaw_p[0] * 1e3, 1),
        "neck_col_mass_g": round(props["neck_col"][0] * 1e3, 1),
    }


def make_ik_solvers(meta):
    eye_y, eye_z = meta["orbit_left"][1] + 3.5, meta["orbit_left"][2]
    jaw_y, jaw_z = meta["jaw_condyle_left"][1], meta["jaw_condyle_left"][2]

    def p_rad(d):
        r = math.radians(d); rl = -37.0 - eye_y
        hy, hz = solve_fourbar_pin(-20.5, 221.0, 19.5, eye_y + rl * math.cos(r), eye_z + rl * math.sin(r), 24.0, "forward")
        return math.atan2(hz - 221.0, hy + 20.5)

    def l_rad(d):
        r = math.radians(d); lr = math.radians(62.0)
        dy0, dz0 = 25.0 * math.cos(lr), 25.0 * math.sin(lr)
        ty, tz = eye_y + dy0 * math.cos(r) - dz0 * math.sin(r), eye_z + dy0 * math.sin(r) + dz0 * math.cos(r)
        hy, hz = solve_fourbar_pin(-48.0, 235.5, 15.5, ty, tz, 28.0, "lower")
        return math.atan2(hz - 235.5, hy + 48.0)

    def j_rad(d):
        r = math.radians(10.0 + d)
        hy, hz = solve_fourbar_pin(19.0, 212.0, 14.0, jaw_y + 26.0 * math.cos(r), jaw_z + 26.0 * math.sin(r), 24.0, "forward")
        return math.atan2(hz - 212.0, hy - 19.0)

    p0, l0, j0 = p_rad(0.0), l_rad(0.0), j_rad(0.0)
    def unwrap(a, a0):
        d = a - a0
        while d > math.pi: d -= 2 * math.pi
        while d < -math.pi: d += 2 * math.pi
        return d

    return {
        "neckyaw": lambda deg: math.radians(deg),
        "neckpitch": lambda deg: math.radians(deg),
        "eyeyaw": lambda deg: math.radians(deg),
        "eyepitch": lambda deg: unwrap(p_rad(deg), p0),
        "eyelid": lambda deg: unwrap(l_rad(deg), l0),
        "jaw": lambda deg: unwrap(j_rad(deg), j0),
    }


def sstep(t, t0, t1, y0, y1):
    if t <= t0: return y0
    if t >= t1: return y1
    u = (t - t0) / (t1 - t0)
    return y0 + (y1 - y0) * (u**3 * (10.0 - 15.0 * u + 6.0 * u**2))


def traj_6axis(t):
    # Neck Yaw (±45° natural head turns over 0.9 s)
    if t < 1.2: ny = sstep(t, 0.25, 1.05, 0.0, 45.0)
    elif t < 2.6: ny = sstep(t, 1.40, 2.40, 45.0, -45.0)
    else: ny = sstep(t, 2.85, 3.70, -45.0, 0.0)

    # Neck Pitch (±20° nods over 0.7 s)
    if t < 1.1: np_d = sstep(t, 0.20, 0.90, 0.0, 20.0)
    elif t < 2.4: np_d = sstep(t, 1.30, 2.15, 20.0, -20.0)
    elif t < 3.4: np_d = sstep(t, 2.55, 3.25, -20.0, 20.0)
    else: np_d = sstep(t, 3.45, 3.90, 20.0, 0.0)

    # Eye Yaw (±25°), Eye Pitch (±20°), Eyelid (0.35s/0.35s blinks), Jaw (2.5 Hz speech + 18° hold)
    if t < 0.8: ey = sstep(t, 0.20, 0.45, 0.0, 25.0)
    elif t < 1.8: ey = sstep(t, 0.95, 1.25, 25.0, -25.0)
    else: ey = sstep(t, 2.40, 2.75, -25.0, 0.0)

    if t < 1.2: ep = sstep(t, 0.25, 0.55, 0.0, -20.0)
    elif t < 2.5: ep = sstep(t, 1.40, 1.75, -20.0, 20.0)
    else: ep = sstep(t, 2.90, 3.25, 20.0, 0.0)

    lid = 0.0
    if 0.65 <= t <= 1.00: lid = sstep(t, 0.65, 1.00, 0.0, 58.0)
    elif 1.00 < t <= 1.35: lid = sstep(t, 1.00, 1.35, 58.0, 0.0)
    elif 2.25 <= t <= 2.60: lid = sstep(t, 2.25, 2.60, 0.0, 58.0)
    elif 2.60 < t <= 2.95: lid = sstep(t, 2.60, 2.95, 58.0, 0.0)

    if t < 0.25: jw = sstep(t, 0.0, 0.20, 0.0, 1.5)
    elif t < 2.65: jw = 1.5 + 16.5 * 0.5 * (1.0 - math.cos(2.0 * math.pi * 2.5 * (t - 0.25)))
    elif t < 3.45: jw = sstep(t, 2.65, 2.90, 1.5, 18.0)
    else: jw = sstep(t, 3.45, 3.75, 18.0, 1.5)
    return {"neckyaw": ny, "neckpitch": np_d, "eyeyaw": ey, "eyepitch": ep, "eyelid": lid, "jaw": jw}


def run_sim(xml, ik, duration=4.0, static_cmds=None, voltage=7.4):
    model = mujoco.MjModel.from_xml_string(xml)
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    j_map = {"neckyaw": "j_neck_yaw", "neckpitch": "j_neck_pitch",
             "eyeyaw": "j_eye_yaw_L", "eyepitch": "j_eye_pitch", "eyelid": "j_eyelid", "jaw": "j_jaw"}
    m_map = {"neckyaw": "j_neck_yaw", "neckpitch": "j_neck_pitch",
             "eyeyaw": "j_mot_eyeyaw", "eyepitch": "j_mot_eyepitch", "eyelid": "j_mot_eyelid", "jaw": "j_mot_jaw"}
    j_ids = {k: mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, v) for k, v in j_map.items()}
    m_ids = {k: mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, v) for k, v in m_map.items()}
    a_ids = {k: mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, f"act_{k}") for k in j_map}
    s_pairs = [(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, a), mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, b))
               for a, b in [("s_tie_R", "s_eyeR_pin"), ("s_tie_H", "s_horn_pin"), ("s_pitch_link_end", "s_pitch_lug"),
                            ("s_lid_link_end", "s_lid_lug"), ("s_jaw_link_end", "s_jaw_lug")]]

    dt = model.opt.timestep
    n_steps = int(duration / dt)
    stride = 4
    ts = []
    hist = {k: {"cmd": [], "act": [], "tau": [], "vel": []} for k in j_map}
    max_eq = 0.0
    for step in range(n_steps):
        t = step * dt
        cmds = static_cmds if static_cmds is not None else traj_6axis(t)
        for k, deg in cmds.items():
            data.ctrl[a_ids[k]] = ik[k](deg)
        mujoco.mj_step(model, data)
        if step % stride == 0:
            ts.append(t)
            for k in j_map:
                hist[k]["cmd"].append(cmds[k])
                hist[k]["act"].append(math.degrees(data.qpos[model.jnt_qposadr[j_ids[k]]]))
                hist[k]["tau"].append(float(data.actuator_force[a_ids[k]]) * 1000.0)
                hist[k]["vel"].append(abs(math.degrees(data.qvel[model.jnt_dofadr[m_ids[k]]])))
            for s1, s2 in s_pairs:
                max_eq = max(max_eq, float(np.linalg.norm(data.site_xpos[s1] - data.site_xpos[s2])) * 1000.0)

    start_i = int(0.18 / (dt * stride))
    summary = {"max_eq_err_mm": round(max_eq, 5), "axes": {}}
    for k in j_map:
        tau = np.array(hist[k]["tau"][start_i:])
        vel = np.array(hist[k]["vel"][start_i:])
        err = np.abs(np.array(hist[k]["cmd"][start_i:]) - np.array(hist[k]["act"][start_i:]))
        pk, rms, vpk = float(np.max(np.abs(tau))), float(np.sqrt(np.mean(tau ** 2))), float(np.max(vel))
        is_sts = k.startswith("neck")
        is_6v = voltage <= 6.1
        stall = (STS_STALL_6V if is_6v else STS_STALL_7V4) if is_sts else SCS_STALL
        pk_lim = (STS_PEAK_6V if is_6v else STS_PEAK_7V4) if is_sts else SCS_PEAK
        ct_lim = (STS_CONT_6V if is_6v else STS_CONT_7V4) if is_sts else SCS_CONT
        v_lim = (STS_MAX_DPS_6V if is_6v else STS_MAX_DPS) if is_sts else SCS_MAX_DPS
        summary["axes"][k] = {
            "servo": f"STS3215({voltage:.1f}V)" if is_sts else "SCS0009(6V)",
            "peak_Nmm": round(pk, 1),
            "rms_Nmm": round(rms, 1),
            "peak_pct_stall": round(pk / stall * 100.0, 1),
            "rms_pct_spec20": round(rms / ct_lim * 100.0, 1),
            "peak_dps": round(vpk, 1),
            "max_err_deg": round(float(np.max(err)), 2),
            "pass": bool(pk < pk_lim and rms < ct_lim and vpk < v_lim),
        }
    return summary, ts, hist


def render_6axis_plot(ts, h_norm, h_heavy, out_png):
    fig, axes = plt.subplots(2, 3, figsize=(16, 8.5), facecolor="#1e2024")
    panels = [
        ("neckyaw", "1. Neck Yaw STS3215 @ 6.0V (±45°)", STS_CONT_6V),
        ("neckpitch", "2. Neck Pitch STS3215 @ 6.0V (±20°, Full Head!)", STS_CONT_6V),
        ("jaw", "3. Jaw SCS0009 (+1.5..18° 2.5Hz Speech)", SCS_CONT),
        ("eyeyaw", "4. Eye Yaw SCS0009 (±25°)", SCS_CONT),
        ("eyepitch", "5. Eye Pitch SCS0009 (±20°)", SCS_CONT),
        ("eyelid", "6. Eyelid SCS0009 (0.35s Blink)", SCS_CONT),
    ]
    for ax, (k, ttl, lim) in zip(axes.flat, panels):
        ax.set_facecolor("#272a30")
        ax.plot(ts, np.abs(h_norm[k]["tau"]), color="#e05c2b", lw=1.8, label="Normal Print (~600g Head)")
        ax.plot(ts, np.abs(h_heavy[k]["tau"]), color="#a8b0bc", lw=1.2, ls="--", label="100% Solid (~950g) + 2x Fric")
        ax.axhline(lim, color="#7d8694", ls=":", lw=1.2, label=f"20% Cont. Spec ({lim:.0f} N·mm)")
        ax.set_title(ttl, color="#f0f0f0", fontsize=10.5, pad=6)
        ax.set_xlabel("Time (s)", color="#a0a5ad", fontsize=8.5)
        ax.set_ylabel("|Torque| (N·mm)", color="#a0a5ad", fontsize=8.5)
        ymax = max(lim * 1.25, float(np.max(np.abs(h_heavy[k]["tau"]))) * 1.15)
        ax.set_ylim(0, ymax)
        ax.tick_params(colors="#a0a5ad", labelsize=8)
        for sp in ax.spines.values(): sp.set_color("#444952")
        ax.grid(True, color="#383c44", lw=0.6)
        ax.legend(facecolor="#1e2024", edgecolor="#444952", labelcolor="#e0e2e6", fontsize=7.5, loc="upper right")
    fig.suptitle("R5 V2.1 Complete 6-Axis Head + 2x STS3215 Neck — MuJoCo 4.2 Coupled Dynamics Audit", color="#f5f6f8", fontsize=13, y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    plt.savefig(str(out_png), dpi=150, facecolor=fig.get_facecolor())
    print("Saved 6-axis MuJoCo plot:", out_png)


def main():
    print("=== R5 V2.1 COMPLETE 6-AXIS COUPLED MUJOCO 4.2 DYNAMICS AUDIT (6.0V PRIMARY + 7.4V REF) ===")
    props = extract_all_inertias()
    ik = make_ik_solvers(props["meta"])
    hold_cmds = {"neckyaw": 45.0, "neckpitch": 20.0, "eyeyaw": 25.0, "eyepitch": -20.0, "eyelid": 58.0, "jaw": 18.0}

    # --- 1. Dedicated 6.0V Single-Rail Audit (Primary operating voltage!) ---
    xml_n6, m_n = build_6axis_mjcf(props, heavy=False, scs_fric=0.0015, sts_fric=0.008, voltage=6.0)
    OUT_XML_6V.write_text(xml_n6, encoding="utf-8")
    xml_h6, m_h = build_6axis_mjcf(props, heavy=True, scs_fric=0.0030, sts_fric=0.016, voltage=6.0)

    print("  [Normal Print Estimated Masses]:", m_n)
    print("  [100%-Solid Heavy CAD Masses] :", m_h)

    res_n6, ts, h_n6 = run_sim(xml_n6, ik, duration=4.0, voltage=6.0)
    res_h6, _, h_h6 = run_sim(xml_h6, ik, duration=4.0, voltage=6.0)
    res_hold_n6, _, _ = run_sim(xml_n6, ik, duration=1.0, static_cmds=hold_cmds, voltage=6.0)
    res_hold_h6, _, _ = run_sim(xml_h6, ik, duration=1.0, static_cmds=hold_cmds, voltage=6.0)

    for lbl, r in [("6.0V Scenario A — Normal Lifelike 6-Axis", res_n6), ("6.0V Scenario B — 100%-Solid Heavy + 2x Friction", res_h6)]:
        print(f"\n  [{lbl}] (max_eq_err = {r['max_eq_err_mm']:.4f} mm):")
        for k, v in r["axes"].items():
            print(f"    {k:10s} ({v['servo']:13s}) | peak={v['peak_Nmm']:6.1f} N·mm ({v['peak_pct_stall']:4.1f}%), "
                  f"RMS={v['rms_Nmm']:5.1f} ({v['rms_pct_spec20']:4.1f}% of 20% spec), "
                  f"spd={v['peak_dps']:5.1f}°/s, err={v['max_err_deg']:4.2f}° | {'PASS' if v['pass'] else 'FAIL'}")

    print("\n  [6.0V Scenario C — Static Worst-Case Hold (+20° Pitch, +45° Yaw, +18° Jaw)]:")
    for lbl_h, rh in [("Normal", res_hold_n6), ("Heavy", res_hold_h6)]:
        v = rh["axes"]["neckpitch"]
        print(f"    {lbl_h:6s} neckpitch | hold_RMS={v['rms_Nmm']:5.1f} N·mm ({v['rms_pct_spec20']:4.1f}% of 6.0V 20% spec 323.6 N·mm)")

    pass_n6 = res_n6["max_eq_err_mm"] < 0.10 and all(v["pass"] for v in res_n6["axes"].values())
    pass_h6 = res_h6["max_eq_err_mm"] < 0.15 and all(v["pass"] for v in res_h6["axes"].values())
    rep6 = {
        "mujoco_version": mujoco.__version__,
        "neck_voltage_V": 6.0,
        "sts3215_c001_6V_spec": {"stall_Nmm": STS_STALL_6V, "peak50_Nmm": STS_PEAK_6V, "cont20_Nmm": STS_CONT_6V, "noload_dps": STS_MAX_DPS_6V},
        "masses_normal": m_n, "masses_heavy": m_h,
        "scenario_A_normal": res_n6, "scenario_B_heavy": res_h6,
        "scenario_C_static_hold_normal": res_hold_n6, "scenario_C_static_hold_heavy": res_hold_h6,
        "normal_pass_6v": pass_n6, "heavy_pass_6v": pass_h6,
    }
    OUT_JSON_6V.write_text(json.dumps(rep6, indent=2, ensure_ascii=False), encoding="utf-8")

    # --- 2. Legacy 7.4V Reference Output (preserved for continuity!) ---
    xml_n7, _ = build_6axis_mjcf(props, heavy=False, scs_fric=0.0015, sts_fric=0.008, voltage=7.4)
    OUT_XML.write_text(xml_n7, encoding="utf-8")
    xml_h7, _ = build_6axis_mjcf(props, heavy=True, scs_fric=0.0030, sts_fric=0.016, voltage=7.4)
    res_n7, _, _ = run_sim(xml_n7, ik, duration=4.0, voltage=7.4)
    res_h7, _, _ = run_sim(xml_h7, ik, duration=4.0, voltage=7.4)
    res_hold7, _, _ = run_sim(xml_n7, ik, duration=1.0, static_cmds=hold_cmds, voltage=7.4)
    pass_n7 = res_n7["max_eq_err_mm"] < 0.10 and all(v["pass"] for v in res_n7["axes"].values())
    pass_h7 = res_h7["max_eq_err_mm"] < 0.15 and all(v["pass"] for v in res_h7["axes"].values())
    rep7 = {
        "mujoco_version": mujoco.__version__,
        "neck_voltage_V": 7.4,
        "masses_normal": m_n, "masses_heavy": m_h,
        "scenario_A_normal": res_n7, "scenario_B_heavy": res_h7, "scenario_C_static_hold": res_hold7,
        "normal_pass_7v4": pass_n7, "heavy_pass_7v4": pass_h7,
    }
    OUT_JSON.write_text(json.dumps(rep7, indent=2, ensure_ascii=False), encoding="utf-8")
    render_6axis_plot(ts, h_n6, h_h6, OUT_PNG)
    print(f"\n6-AXIS MUJOCO AUDIT: 6.0V Normal={'100% PASS!' if pass_n6 else 'FAIL'} | 6.0V Heavy={'100% PASS!' if pass_h6 else 'FAIL'} | 7.4V Ref={'PASS' if pass_n7 else 'FAIL'}")
    sys.stdout.flush()
    os._exit(0 if (pass_n6 and pass_h6) else 2)


if __name__ == "__main__":
    main()
