"""Frozen C2 dimensions, cross sections and hardware datums, in assembly millimetres."""

from hashlib import file_digest
import json
from pathlib import Path
import tomllib

import numpy as np


OUT = Path(__file__).resolve().parent
JAW = OUT.parent
MOTION = JAW.parent
LEGACY = MOTION / "reference"
PARAMS = JAW / "v4/params.toml"
SHELL = MOTION.parent / "parts/CraniumBodyB-relieved-v2.stl"
DATA = tomllib.loads(PARAMS.read_text(encoding="utf-8"))
P = np.asarray(DATA["tmj"]["axis_origin_xyz_mm"])
U = np.asarray(DATA["tmj"]["axis_unit"])
A = np.asarray(DATA["motor"]["axis_xyz_mm"])
B = np.asarray(DATA["tmj"]["drive_axis_xyz_mm"])
F = np.asarray(DATA["motor"]["output_face_xyz_mm"])
MOTOR_R = np.asarray(DATA["motor"]["rotation_local_to_assembly"])
V = -MOTOR_R[:,1]
W = MOTOR_R[:,2]
ROUTE = np.asarray(DATA["link"]["points_xyz_mm"])
SHIFT = DATA["link"]["axial_offset_mm"]
PIN_MM = 4.15
BEARING_OD_MM = 10.15
BEARING_DIMS_MM = (4.,10.,4.)
CRANK_THICKNESS_MM = DATA["link"]["plate_thickness_mm"]
EYE_RADIUS_MM = 4.1
LENGTHS = np.linalg.norm(np.diff(ROUTE,axis=0),axis=1)
CLOSING = float(DATA["verification"]["closing_tooth_stop_deg"])
E_MPA = 1410.
POISSON = .35
TORQUE_NMM = 100.
FLEX_LIMIT_MM = .5
ROD_PROFILE_V4 = (2.*DATA["link"]["radius_mm"],CRANK_THICKNESS_MM)


def sha(path):
    with Path(path).open("rb") as handle:
        return file_digest(handle,"sha256").hexdigest()


def save(path, data):
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")


def rotation(q):
    s,c=np.sin(np.deg2rad(q)),np.cos(np.deg2rad(q))
    skew=np.array([[0.,-U[2],U[1]],[U[2],0.,-U[0]],[-U[1],U[0],0.]])
    return c*np.eye(3)+s*skew+(1.-c)*np.outer(U,U)


RADIAL = ROUTE[-1]-A-SHIFT*U
CHORD = (ROUTE[-1]-ROUTE[0])/np.linalg.norm(ROUTE[-1]-ROUTE[0])


def load_at(q):
    moment_arm_mm=abs(np.cross(rotation(q)@RADIAL,CHORD)@U)
    return TORQUE_NMM/moment_arm_mm


def profile_axes(tangent):
    wide=np.cross(U,tangent)
    wide/=np.linalg.norm(wide)
    thick=np.cross(tangent,wide)
    return wide,thick


def tangents(route):
    delta=np.diff(route,axis=0)
    lengths=np.linalg.norm(delta,axis=1)
    legs=delta/lengths[:,None]
    sections=np.vstack([legs[0],legs[1:]+legs[:-1],legs[-1]])
    return sections/np.linalg.norm(sections,axis=1)[:,None]


def profile_points(i,sizes,route=ROUTE,sections=None):
    """Chamfered section. Keep the neutral center and pin datums fixed."""
    width,thickness=sizes[i]
    a,b=width/2.,thickness/2.
    c=min(a,b,.7)*.50
    polar=np.array([(-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),(a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c)])
    if sections is None:
        sections=tangents(route)
    t,n=profile_axes(sections[i])
    return route[i]+polar[:,0,None]*t+polar[:,1,None]*n


def beam_screen(sizes,q,route=ROUTE):
    """Pre-size only. Actual pin-bore deformation is solved on the exported solid."""
    g=E_MPA/(2.*(1.+POISSON))
    guess=0.
    delta=np.diff(route,axis=0)
    lengths=np.linalg.norm(delta,axis=1)
    legs=delta/lengths[:,None]
    for i,t in enumerate(legs):
        w,n=profile_axes(t)
        fraction=(np.linspace(0.,1.,25))[:,None]
        centers=(1.-fraction)*route[i]+fraction*route[i+1]
        widths=(1.-fraction)*sizes[i]+fraction*sizes[i+1]
        b,h=widths.T
        long,short=np.maximum(b,h),np.minimum(b,h)
        j=long*short**3*(1./3.-.21*(short/long)*(1.-(short/long)**4/12.))
        m=np.cross(ROUTE[-1]-centers,CHORD)
        energy=(m@w)**2/(E_MPA*b*h**3/12.)+(m@n)**2/(E_MPA*h*b**3/12.)+(m@t)**2/(g*j)
        energy+=(CHORD@t)**2/(E_MPA*b*h)+(1.-(CHORD@t)**2)/(g*b*h*5./6.)
        mean_sum=energy.sum()-.5*(energy[0]+energy[-1])
        guess+=mean_sum*lengths[i]/(len(energy)-1)
    return float(load_at(q)*guess)


# The assembly inventory allocates two MR104 to the blink shaft, leaving one for the jaw.
RIGHT_BEARING_T = 37.75
LEFT_BUSHING_T = -44.
ANCHORS = json.loads((LEGACY/"jaw-anchor-plan.json").read_text(encoding="utf-8"))
ARM_OFFSET = np.asarray(DATA["tmj"]["mandible_neutral_mount_offset_xyz_mm"])
