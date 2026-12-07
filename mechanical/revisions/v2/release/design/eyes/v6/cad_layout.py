"""Assembly datums and neutral pin centers for stage 5 eye solids (mm)."""

from hashlib import file_digest
from math import atan2, cos, hypot, radians, sin, sqrt
from pathlib import Path
import json
import tomllib


HERE = Path(__file__).resolve().parent
MOTION = HERE.parents[1]
BUILD = MOTION.parent
PARAMS = HERE.parent / 'v4/params.toml'
SHELL_DIR = MOTION / 'reference/shell-relief-v2'
SHELL = MOTION.parent / 'parts/CraniumBodyB-relieved-v2.stl'
CHECKS = SHELL_DIR / 'checks.json'
LEGACY = MOTION / 'reference/R5-V2-Int-Eyes-Trial.FCStd'
X, Y, Z = (1., 0., 0.), (0., 1., 0.), (0., 0., 1.)
C3_FLAT = (-53.9, 10.2, 54.15)
MR104_STATIONS = (-31.6, 17.)
PIN_D = 2.15


def sha(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def plus(a, b):
    return tuple(x+y for x,y in zip(a,b,strict=True))


def minus(a, b):
    return tuple(x-y for x,y in zip(a,b,strict=True))


def mul(a, scale):
    return tuple(x*scale for x in a)


def dot(a, b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def cross(a,b):
    x,y,z = a
    u,v,w = b
    return (y*w-z*v,z*u-x*w,x*v-y*u)


def length(a):
    return sqrt(dot(a,a))


def unit(a):
    return mul(a,1./length(a))


def mix(a,b,t):
    return plus(a,mul(minus(b,a),t))


def xy(r, phase):
    angle=radians(phase)
    return (r*cos(angle),r*sin(angle))


def heading(a):
    return atan2(a[1],a[0])


def turn_x(a, angle):
    x,y,z=a
    c,s=cos(angle),sin(angle)
    return (x,c*y-s*z,s*y+c*z)


def turn(a, axis, angle):
    c,s=cos(angle),sin(angle)
    return plus(plus(mul(a,c),mul(cross(axis,a),s)),mul(axis,dot(axis,a)*(1.-c)))


class Layout:
    def __init__(self,path=PARAMS):
        self.input=path
        self.p=tomllib.loads(path.read_text(encoding='utf-8'))
        self.pitch=tuple(self.p['pitch_axis_xyz_mm'])
        self.eyes=dict(zip('LR',map(tuple,self.p['eye_centers_mm']),strict=True))
        self.motors={axis:tuple(self.p[axis]['motor_xyz_mm']) for axis in ('ID1','ID2','ID3')}
        self.yaw=self.p['ID1']
        self.tilt=self.p['ID2']
        self.blink=self.p['ID3']
        self.c3=tuple(self.blink['c3_yz_mm'])
        self.mount_layout=tomllib.loads((HERE/'mount-layout.toml').read_text(encoding='utf-8'))
        self.case_axial=self.mount_layout['motor_case_axial_mm']

    def motor_axes(self,axis):
        normal = {'ID1':Z,'ID2':(-1.,0.,0.),'ID3':X}[axis]
        primary=turn(X if axis=='ID1' else Z,normal,radians(self.p[axis]['roll_deg']))
        return primary,cross(normal,primary),normal

    def motor_case_origin(self,axis):
        return plus(self.motors[axis],mul(self.motor_axes(axis)[2],self.case_axial.get(axis,0.)))

    def side_rod(self, side):
        i='LR'.index(side)
        x=(C3_FLAT[0],C3_FLAT[2])[i]
        lx=self.blink['lid_crank_x_mm'][i]
        a=(x,*self.c3); d=(lx,*self.pitch[1:])
        reference_phase=heading(minus(self.c3,self.pitch[1:]))+radians(45.+180.*self.blink['side_branch'][i])
        r=self.blink['side_r_mm']
        shift=(0.,r*cos(reference_phase),r*sin(reference_phase))
        old=[plus(point,shift) for point in (a,(self.blink['waist_x_mm'][i],-56.,152.),
             (lx,-78.,self.blink['lid_link_elbow_z_mm']),d)]
        crank=self.blink['cranks'][side]
        b=plus(a,(0.,*xy(crank['c3_radius_mm'],crank['c3_phase_deg'])))
        c=plus(d,(0.,*xy(crank['lid_radius_mm'],crank['lid_phase_deg'])))
        old_span=minus(old[-1],old[0]); new_span=minus(c,b)
        angle=heading(new_span[1:])-heading(old_span[1:])
        points=[plus(b,turn_x(minus(point,old[0]),angle)) for point in old]
        if length(minus(points[-1],c))>1.e-8:
            raise ValueError('Frozen ID3 cranks do not close the retained side rod')
        return points,a,d

    def pitch_pins(self):
        motor=self.motors['ID2']; x=motor[0]-2.
        a=(x,*motor[1:])
        b=plus(a,(0.,*self.tilt['input_vector_yz_mm']))
        c=(x,*plus(self.pitch[1:],self.tilt['output_vector_yz_mm']))
        return a,b,c

    def central_pins(self):
        motor=self.motors['ID3']
        x=self.blink['central_link_x_mm']
        angle=heading(minus(motor[1:],self.c3))+radians(45.)
        r=self.blink['input_r_mm']
        v=(0.,r*cos(angle),r*sin(angle))
        a,d=(x,*motor[1:]),(x,*self.c3)
        return a,plus(a,v),plus(d,v),d

    def yaw_pins(self):
        turn_xy=xy(self.yaw['crank_r_mm'],self.yaw['phase_deg'])
        a=plus(self.motors['ID1'],(0.,0.,2.5))
        b=plus(a,(*turn_xy,0.))
        rear={side:plus(eye,(*turn_xy,self.yaw['rear_arm_z_mm'])) for side,eye in self.eyes.items()}
        return a,b,rear

    def guide_point(self,side,angle,radius=None,x=None):
        if radius is None:
            radius=self.tilt['guide_radius_mm']
        if x is None:
            x=(-1. if side=='L' else 1.)*self.tilt['guide_x_mm']
        return (x,*plus(self.pitch[1:],xy(radius,angle)))


def flatten_rows(layout):
    data=json.loads(CHECKS.read_text(encoding='utf-8'))['flatten_segments']
    if data['shell_sha256']!=sha(SHELL):
        raise ValueError('The four flatten intervals refer to another shell')
    rows={side:[] for side in 'LR'}
    for entry in data['links']:
        side,index=entry['name'].split('_')[-2:]; i=int(index)
        rod,_,_=layout.side_rod(side)
        a,b=rod[i:i+2]
        d=length(minus(b,a)); axis=unit(minus(b,a))
        if abs(d-entry['full_length_mm'])>1.e-7:
            raise ValueError(f"Wrong pin geometry for {entry['name']}")
        for span in entry['intervals']:
            lo,hi=span['station_mm']
            for s,field in [(lo,'local_xyz_start_mm'),(hi,'local_xyz_end_mm')]:
                projected=minus(plus(a,mul(axis,s)),rod[0])
                if length(minus(projected,span[field]))>1.e-7:
                    raise ValueError('The flatten interval does not belong to the frozen CAD')
            rows[side].append({'segment':i,'a_mm':lo,'b_mm':hi,'angle_deg':span['witness_blink_deg']})
    if sum(map(len,rows.values()))!=4:
        raise ValueError('Expected the four part-specific flatten intervals')
    return rows
