"""The existing ID3 side rod with independently clocked cranks at its two pins."""

from pathlib import Path
import tomllib

import numpy as np

from screen import HERE, SPEC
from search_stage3 import PIVOT, fourbar, polar, xy


OUT = Path(__file__).resolve().parent
SOURCE = HERE / 'v3/nearest.toml'
FINAL = OUT / 'params.toml'
AXIS_KEYS = ('eye_yaw', 'eye_pitch', 'blink')


def load_inputs():
    params = tomllib.loads(SOURCE.read_text(encoding='utf-8'))
    spec = tomllib.loads((SPEC/'axes.toml').read_text(encoding='utf-8'))['axes']
    motors = tomllib.loads((SPEC/'motors.toml').read_text(encoding='utf-8'))['motors']
    return params, spec, motors


def load_final_params():
    """Load the frozen dimensions and active crank settings for integration."""
    return tomllib.loads(FINAL.read_text(encoding='utf-8'))


def active_cranks(params):
    return params['ID3']['cranks']


def _pivots_and_cranks(params, axis, side):
    p = params[axis]
    pitch = np.asarray(params['pitch_axis_xyz_mm'])[1:]
    if axis == 'ID2':
        return np.asarray(p['motor_xyz_mm'])[1:], pitch, p['input_vector_yz_mm'], p['output_vector_yz_mm']
    if axis == 'ID3':
        c = active_cranks(params)[side]
        return (np.asarray(p['c3_yz_mm']), pitch,
                xy(c['c3_radius_mm'],c['c3_phase_deg']), xy(c['lid_radius_mm'],c['lid_phase_deg']))
    raise ValueError(f'Unknown eye axis {axis!r}')


def _angles(a, d, u, v, target):
    result = fourbar(a,d,u,v,np.atleast_1d(target))
    if result is None:
        raise ValueError('Angles do not close on the branch through the frozen zero')
    return result['input_deg']


def motor_from_output(params, axis, output_deg, *, side='L'):
    """Convert output degrees to model motor degrees on the branch through zero."""
    if axis == 'ID1':
        return np.atleast_1d(output_deg).astype(float)
    return _angles(*_pivots_and_cranks(params,axis,side),output_deg)


def output_from_motor(params, axis, motor_deg, *, side='L'):
    """Convert model motor degrees to output degrees on the same branch."""
    if axis == 'ID1':
        return np.atleast_1d(motor_deg).astype(float)
    a,d,u,v = _pivots_and_cranks(params,axis,side)
    return _angles(d,a,v,u,motor_deg)


def original_cranks(parameters):
    """Reconstruct the neutral clocking used to define the retained rigid rods."""
    p = parameters['ID3']
    side_phase = polar(np.asarray(p['c3_yz_mm'])-PIVOT[1:])+45.
    return {side: {'c3_radius_mm':p['side_r_mm'], 'lid_radius_mm':p['side_r_mm'],
                   'c3_phase_deg':float(side_phase+180.*p['side_branch'][i]),
                   'lid_phase_deg':float(side_phase+180.*p['side_branch'][i])}
            for i,side in enumerate('LR')}


def side_motion(params, cranks, angles):
    return fourbar(np.asarray(params['ID3']['c3_yz_mm']), PIVOT[1:],
                   xy(cranks['c3_radius_mm'],cranks['c3_phase_deg']),
                   xy(cranks['lid_radius_mm'],cranks['lid_phase_deg']), np.atleast_1d(angles))


def old_rod(params, side):
    p=params['ID3']
    i='LR'.index(side)
    original=original_cranks(params)[side]
    r=np.r_[0., xy(original['c3_radius_mm'],original['c3_phase_deg'])]
    x=(-53.9,54.15)[i]; lx=p['lid_crank_x_mm'][i]
    return np.asarray([(x,*p['c3_yz_mm']), (p['waist_x_mm'][i],-56.,152.),
                       (lx,-78.,p['lid_link_elbow_z_mm']),(lx,*PIVOT[1:])])+r


def shift_rod(reference, points, src, dst):
    """Move a rigid rod about X to two new pin centers without re-routing it."""
    delta=np.deg2rad(polar(dst[...,1:]-src[...,1:])-polar(reference[-1,1:]-reference[0,1:]))
    c,s=np.cos(delta)[...,None],np.sin(delta)[...,None]
    x,y,z=np.moveaxis(np.asarray(points)-reference[0],-1,0)
    xx,yy,zz=np.broadcast_arrays(x, c*y-s*z, s*y+c*z)
    return src[...,None,:]+np.stack((xx,yy,zz),axis=-1)


def link_shape(params, side, B, C):
    rod=old_rod(params,side)
    shape=B.shape[:-1]
    a=np.concatenate((np.full(shape+(1,),rod[0,0]),B),axis=-1)
    b=np.concatenate((np.full(shape+(1,),rod[-1,0]),C),axis=-1)
    return shift_rod(rod,rod,a,b), a, b
