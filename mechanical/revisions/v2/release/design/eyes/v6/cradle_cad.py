"""Open-ended arc guides, individually installable cradle legs and the ID1 bridge."""

import json
from math import cos, pi, sin

import Part

from cad_layout import HERE, PIN_D, X, Z, cross, dot, minus, mul, plus, unit
from gen_cad import M2_R, M3_R, RING_R, box, drill, offset, stepped, tube, unite, vec


PAD_Y = -87.40
PAD_Z = 171.10
PAD_X = 32.15
BRIDGE_NAME = 'PitchCradleBridge'


def guide(layout,side,points):
    from other_parts import arc_surface, attach

    sign=-1. if side=='L' else 1.
    base=layout.tilt['guide_x_mm']; phi=layout.tilt['guide_angle_deg']; r=layout.tilt['guide_radius_mm']

    def band(x1,x2,r1,r2,first,last):
        a,b=sorted((sign*(base+x1),sign*(base+x2)))
        return arc_surface(layout,side,a,b,r+r1,r+r2,phi+first,phi+last)

    slide=band(.92,2.78,-1.47,1.47,-5.25,5.25)
    stem=band(2.42,8.85,-1.08,1.08,-3.0,3.0)
    shoe=unite(slide,stem)
    limits=(-21.5,23.35)
    lips=[band(-.60,4.40,-3.85,-1.91,*limits),band(-.60,4.40,1.91,3.12,*limits)]
    lips.extend((band(-.60,.63,-2.08,-1.42,*limits),band(-.60,.63,1.42,2.08,*limits)))
    # Keep the rail lips united beyond the shoe's ±8° travel and 5.25° end angle.
    lips.append(band(-.60,3.45,-2.30,2.30,19.1,23.35))

    # The outer face is open for axial engagement; the two inner shoulders oppose each other.
    name='PitchGuide_'+side
    pads=[]; holes=[]
    for index,(q,dr) in enumerate(((-19.5,-4.85),(24.,-4.5)),1):
        p=layout.guide_point(side,phi+q,r+dr,sign*(base+4.60))
        axis=mul(X,sign)
        pads.append(stepped(p,axis,-3.3,0.,3.35))
        holes.append(drill(p,axis,-7.,2.,M2_R))
        attach(points,f'eyes_pitch_guide_{side.lower()}_{index}',name,p,axis,PIN_D,
               'M2, outward-facing seat; the rail engages the shoe from its inboard staging position')
        points[-1]['depth_mm']=3.3
    # Clear the radial envelope of the rotating bridge shoulder, including the upper ear.
    holes.append(band(-1.2,7.0,3.12,10.,-32.,34.))
    rail=unite(*lips,*pads).cut(holes).removeSplitter()
    return rail,shoe


def pitch_lug(path,radius):
    directions=[unit(minus(b,a)) for a,b in zip(path[:-1],path[1:],strict=True)]
    sections=[]
    # Ruled sections avoid intersecting cylindrical seams where the lug diverges from the leg.
    for i,p in enumerate(path):
        tangent=unit(plus(directions[max(0,i-1)],directions[min(i,len(directions)-1)]))
        u=unit(minus(X,mul(tangent,dot(tangent,X))))
        v=cross(tangent,u)
        angles=[2.*pi*k/24 for k in range(24)]
        outline=[vec(plus(p,plus(mul(u,radius*cos(a)),mul(v,radius*sin(a))))) for a in angles]
        sections.append(Part.makePolygon(outline+outline[:1]))
    return Part.makeLoft(sections,True,True)


def cradle_leg(layout,side,shoe,recipe):
    sign=-1. if side=='L' else 1.
    eye=layout.eyes[side]
    route=recipe['primary']
    journal=tuple(route[0])
    if journal[:2]!=eye[:2]:
        raise ValueError('The yaw bearing must stay on the frozen eye axis')
    foot=(sign*PAD_X,PAD_Y,PAD_Z)
    primary=tube(route,recipe['body_radius_mm'],.025)
    collar=stepped(journal,Z,-1.05,1.95,RING_R)
    neck=tube((route[-1],(sign*33.85,-84.9,167.15),offset(foot,Z,-1.85)),2.05,.025)
    # The motor bridge is seated at a planar shoulder.
    neck=neck.cut(box((14.,13.,6.),(foot[0]-7.,foot[1]-6.5,PAD_Z)))
    flange=stepped(foot,Z,-3.0,0.,3.9)
    solids=[primary,shoe,collar,neck,flange]
    cutters=[drill(journal,Z,-6.,5.),drill(foot,Z,-5.,3.,M3_R)]
    if side=='R':
        _,_,pin=layout.pitch_pins()
        cheek=offset(pin,X,1.15)
        path=recipe.get('pitch_lug',[route[-1],(34.2,-87.3,154.8),cheek])
        arm=pitch_lug(path,2.05)
        solids.extend((arm,stepped(cheek,X,-1.08,1.08,RING_R)))
        cutters.append(drill(pin,X,-1.,5.))
    body=primary.fuse(solids[1:],.00002).removeSplitter()
    for cutter in cutters:
        body=body.cut(cutter).removeSplitter()
    return body


def bridge(layout):
    from other_parts import flat_bar, mount_plate

    feet=[(s*PAD_X,PAD_Y,PAD_Z) for s in (-1.,1.)]
    parts=[flat_bar(*feet,Z,2.80,5.3),mount_plate(layout,'ID1')]
    parts.extend(stepped(p,Z,0.,3.1,3.9) for p in feet)
    mz=layout.motors['ID1'][2]
    for x in (-18.,8.):
        parts.append(box((6.20,7.1,2.1),(x-3.10,PAD_Y-1.8,mz)))
    bores=[drill(p,Z,-3.,8.,M3_R) for p in feet]
    return unite(*parts).cut(bores).removeSplitter()


def build_cradle(layout,points):
    planned=json.loads((HERE/'cradle-routes.json').read_text(encoding='utf-8'))
    parts={BRIDGE_NAME:bridge(layout)}
    for side in 'LR':
        rail,shoe=guide(layout,side,points)
        parts['PitchGuide_'+side]=rail
        parts['PitchCradle_'+side]=cradle_leg(layout,side,shoe,planned[side])
    return parts
