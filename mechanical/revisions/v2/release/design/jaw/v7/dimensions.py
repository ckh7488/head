"""Frozen jaw axes, the v6a route, and the redesigned 1:1 pin datums."""

import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parent
JAW = ROOT.parent
MOTION = JAW.parent
WORK = ROOT / '.work'
BASELINE = JAW / 'v6/a'
CHASSIS = MOTION / 'chassis/v6/checks.json'
STAGE5 = MOTION / 'integration/.work/stage5'
STAGE6 = STAGE5.parent / 'stage6'
sys.path[:0] = [str(JAW/'v5'), str(STAGE6), str(STAGE5)]

from design import A, B, CLOSING, PARAMS, PIN_MM, RADIAL, SHIFT, U, V, W, rotation, save, sha

OLD_RADIUS = float(np.linalg.norm(RADIAL))
CRANKS = {'ID6UpperCrank': A, 'TMJLowerCrank': B}
REF_ROUTE = json.loads((BASELINE/'route.json').read_text(encoding='utf-8'))
REF_POINTS = np.asarray(REF_ROUTE['path_xyz_mm'])
STROKE = (CLOSING, 12.995635986328)


def radial_at(radius_mm, phase_deg):
    r = RADIAL - (U@RADIAL)*U
    return rotation(phase_deg) @ r * (radius_mm/np.linalg.norm(r))


def stroke_shift(radial, angles_rad):
    q = np.asarray(angles_rad)
    return (np.cos(q)[..., None]-1.)*radial + np.sin(q)[..., None]*np.cross(U,radial)


def pin_centres(radial):
    return np.vstack((B,A)) + radial + SHIFT*U


def initial_path(radial, carry=1., relief=True):
    # Move the two end leads with the new pins. Keep the middle in the v6a passage.
    new = pin_centres(radial)
    change = radial - RADIAL
    mid = stroke_shift(change, np.deg2rad(np.asarray(STROKE))).mean(0)
    blend = np.array([1.,1.,.64,.28,.08,0.,0.,0.,0.,0.,.06,.20,.55,1.,1.])
    route = REF_POINTS + blend[:,None]*change - carry*(1.-blend[:,None])*mid
    route[[0,-1]] = new
    sections = np.asarray(REF_ROUTE['sections_mm']).copy()
    sections[1:3,0] = [10.8,11.6]
    sections[-2,0] = 6.5
    record = {'path_xyz_mm':route.tolist(),'sections_mm':sections.tolist(),'right_seat_relief_mm':.55}
    if relief:
        record['frame_relief_yz_mm'] = REF_ROUTE['frame_relief_yz_mm']
    return record
