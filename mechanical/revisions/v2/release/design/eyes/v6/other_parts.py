"""Frozen eye mechanism, its stock interfaces and split guided cradle."""

import json
from math import cos, hypot, pi, radians, sin

import FreeCAD as App
import Part

from cad_layout import (C3_FLAT, HERE, LEGACY, MR104_STATIONS, PIN_D, X, Y, Z,
                        cross, length, minus, mix, mul, plus, unit)
from gen_cad import (M2_R, M3_R, PIN_R, RING_R, box, cyl, drill,
                     offset, stepped, tube, unite, vec)


def local_point(center,axes,u,v,w):
    return plus(center,plus(plus(mul(axes[0],u),mul(axes[1],v)),mul(axes[2],w)))


def local_box(center,axes,lo,hi):
    shape=Part.makeBox(*minus(hi,lo))
    shape.Placement=App.Placement(vec(local_point(center,axes,*lo)),App.Rotation(*map(vec,axes),'ZXY'))
    return shape


def attach(points,name,part,p,d,bore,detail):
    points.append({'id':name,'part':part,'center_xyz_mm':p,'into_chassis_xyz':d,
                   'bore_diameter_mm':bore,'depth_mm':6.,'fit':detail})


def mount_plate(layout,axis):
    c=layout.motor_case_origin(axis); axes=layout.motor_axes(axis); w=axes[2]
    # Four case bores on the registered XL330 face (old ID1 case template).
    height=2.10 if axis=='ID1' else 3.
    v_min=-10.42 if axis=='ID1' else -12.1
    u_max=25.55 if axis=='ID3' else 27.
    plate=local_box(c,axes,(-12.25,v_min,0.),(u_max,12.1,height))
    holes=[drill(local_point(c,axes,u,v,0.),w,0.,height,M2_R)
           for u in (-7.5,22.5) for v in (-8.,8.)]
    return plate.cut([drill(c,w,0.,height,9.30),*holes]).removeSplitter()


def flat_bar(a,b,axis,half_width,thickness):
    width=mul(unit(cross(axis,minus(b,a))),half_width)
    corners=[vec(plus(a,width)),vec(plus(b,width)),vec(minus(b,width)),vec(minus(a,width))]
    return Part.Face(Part.makePolygon(corners+corners[:1])).extrude(vec(mul(axis,thickness)))


def planar_link(a,b,axial=0.,bow=0.):
    # The pin bosses and web share the 2.5 mm axial stack.
    a,b=offset(a,X,axial),offset(b,X,axial)
    route=[a,b] if not bow else [a,offset(mix(a,b,.30),Z,bow),offset(mix(a,b,.69),Z,bow),b]
    webs=[flat_bar(offset(p,X,-1.25),offset(q,X,-1.25),X,2.,2.5)
          for p,q in zip(route[:-1],route[1:],strict=True)]
    webs.extend(stepped(p,X,-1.25,1.25,2.025) for p in route[1:-1])
    bosses=[stepped(q,X,-1.25,1.25,RING_R) for q in (a,b)]
    return unite(*webs,*bosses).cut([drill(q,X,-2.,2.) for q in (a,b)]).removeSplitter()


def fixed_motor_plate(layout,axis,points):
    c=layout.motor_case_origin(axis); axes=layout.motor_axes(axis); w=axes[2]
    name=axis+'_MotorMount'; pads=[]; holes=[]
    # Move the ID2 lower wing clear of both the C3 shaft and the MR104 station.
    targets=((22.5,-17.,22.5,-10.7),(30.5,-2.75,24.5,-2.75)) if axis=='ID2' else (
             (22.5,-17.,22.5,-10.7),(22.5,17.,22.5,10.7))
    for i,(u,v,ru,rv) in enumerate(targets,1):
        p=local_point(c,axes,u,v,3.)
        root=local_point(c,axes,ru,rv,0.)
        pads.extend((flat_bar(root,offset(p,w,-3.),w,3.05,3.),stepped(p,w,-3.,0.,4.10)))
        holes.append(drill(p,w,-9.,4.,M2_R))
        attach(points,f'eyes_{axis.lower()}_mount_{i}',name,p,w,PIN_D,'M2, flat shoulder')
    if axis=='ID2':
        bearing=(MR104_STATIONS[1],*layout.c3)
        holes.extend((stepped(bearing,X,-3.,4.41,8.70),pitch_horn_window(c)))
    return unite(mount_plate(layout,axis),*pads).cut(holes).removeSplitter()


def servo_horn(layout,axis,pin):
    c=layout.motor_case_origin(axis); u,v,w=layout.motor_axes(axis)
    plane=(pin[0]-c[0])*w[0]+(pin[1]-c[1])*w[1]+(pin[2]-c[2])*w[2]
    # Offset the cheek axially. The pin line passes through the original point.
    if axis=='ID2':
        start=.27-plane
    elif axis=='ID3':
        start=-4.05
    else:
        start=1.50
    a=offset(c,w,plane+start); b=offset(pin,w,start)
    radial=unit(minus(b,a)); across=cross(w,radial)
    root=offset(a,radial,2.9)
    tip_radius=2.52 if axis=='ID1' else RING_R
    p,q=offset(root,across,2.35),offset(b,across,tip_radius)
    r,t=offset(b,across,-tip_radius),offset(root,across,-2.35)
    edges=[Part.makeLine(vec(p),vec(q)),Part.Arc(vec(q),vec(offset(b,radial,tip_radius)),vec(r)).toShape(),
           Part.makeLine(vec(r),vec(t)),Part.makeLine(vec(t),vec(p))]
    thickness=2.4 if axis=='ID2' else 2.5
    web=Part.Face(Part.Wire(edges)).extrude(vec(mul(w,thickness)))
    low=.27 if axis=='ID2' else 0.
    flange=stepped(c,w,low,low+2.4,8.8)
    parts=[flange,web]
    if axis!='ID2':
        hub_end=plane-1.60 if axis=='ID3' else plane+start+2.65
        parts.append(stepped(c,w,1.2,hub_end,5.20))
    pattern=[offset(c,d,6.) for d in (u,mul(u,-1.),v,mul(v,-1.))]
    bores=[drill(p,w,0.,plane+7.,M2_R) for p in pattern]
    bores.extend((drill(c,w,-3.,plane+7.,2.80),drill(pin,w,-3.,7.0)))
    return unite(*parts).cut(bores).removeSplitter()


def hex_face(p,r):
    points=[vec(plus(p,(r*cos(i*pi/3),r*sin(i*pi/3),0.))) for i in range(6)]
    return Part.Face(Part.makePolygon(points+[points[0]]))


def c3_crank(x,yz,pin,cheek_sign,side_crank=False):
    a=(x,*yz)
    if side_crank:
        # Put each side arm outboard of its link. The X pin line stays coaxial.
        w=mul(X,cheek_sign)
        root=offset(a,w,1.80)
        end=offset(pin,w,1.80)
        arm=flat_bar(root,end,w,2.20,2.5)
        terminal=stepped(pin,w,1.80,4.30,RING_R)
    else:
        cheek=offset(pin,X,cheek_sign*2.75)
        root=offset(a,X,cheek_sign*1.7)
        arm=tube((root,cheek),2.2)
        terminal=stepped(cheek,X,-1.05,1.05,RING_R)
    shape=unite(stepped(a,X,-2.85,2.85,4.90),arm,terminal)
    # A round bore slides over the shaft. An M2 against the +Z flat keys it.
    nut=hex_face(plus(a,(0.,0.,3.35)),2.4).extrude(vec((0.,0.,1.7)))
    slot=box((4.8,4.2,1.7),plus(a,(-2.4,0.,3.35)))
    return shape.cut([drill(a,X,-9.,9.,2.075),drill(a,Z,1.60,5.5,M2_R),nut,slot,
                      drill(pin,X,-5.2,5.2)]).removeSplitter()


def mr104_seat(x,yz,name,points):
    p=(x,*yz); face=plus(p,(0.,10.5,-7.3))
    pad=stepped(face,Z,0.,3.2,4.16)
    beam=tube((plus(p,(0.,6.6,-3.4)),plus(face,(0.,0.,1.65))),3.1)
    ring=stepped(p,X,-2.25,3.85,8.15)
    part=unite(pad,beam,ring).cut([drill(p,X,-2.25,1.95,5.075),drill(p,X,1.85,3.85,3.65),
                                  drill(face,Z,0.,9.,M2_R)]).removeSplitter()
    attach(points,f'eyes_{name.lower()}_mount',name,face,(0.,0.,-1.),PIN_D,'M2, MR104 Ø4 × Ø10 × 4 mm; Ø10.15 × 4.25 pocket, 1.85 mm axial lip')
    return part


def arc_surface(layout,side,x1,x2,r1,r2,a,b):
    m=(a+b)/2
    def pt(r,t): return vec(layout.guide_point(side,t,r,x1))
    edges=[Part.Arc(pt(r2,a),pt(r2,m),pt(r2,b)).toShape(),Part.makeLine(pt(r2,b),pt(r1,b)),
           Part.Arc(pt(r1,b),pt(r1,m),pt(r1,a)).toShape(),Part.makeLine(pt(r1,a),pt(r2,a))]
    return Part.Face(Part.Wire(edges)).extrude(vec((x2-x1,0.,0.)))


def pitch_horn_window(center):
    # The stored input angles span -22.141 to +21.045 degrees about X.
    # The wider sector covers the 3.075 mm pin boss and print clearance.
    a,b=-110.,-24.
    def p(r,q):
        return vec((center[0]-3.6,center[1]+r*cos(radians(q)),center[2]+r*sin(radians(q))))
    m=(a+b)/2.
    lo,hi=8.82,16.20
    edges=[Part.Arc(p(hi,a),p(hi,m),p(hi,b)).toShape(),Part.makeLine(p(hi,b),p(lo,b)),
           Part.Arc(p(lo,b),p(lo,m),p(lo,a)).toShape(),Part.makeLine(p(lo,a),p(hi,a))]
    return Part.Face(Part.Wire(edges)).extrude(vec((4.1,0.,0.)))


def master_arm(layout,side,optic):
    path=layout.yaw['route_yaw_arm_'+side+'_xyz_mm']
    _,_,pins=layout.yaw_pins()
    tip=pins[side]
    if length(minus(path[-1],tip))>1.e-8:
        raise ValueError('Yaw arm endpoint differs from the frozen tie')
    cheek=offset(tip,Z,-2.8)
    added=tube((*path[:-1],offset(path[-1],Z,-1.0),cheek),2.0)
    s=unite(optic,added,stepped(cheek,Z,-1.05,1.05,RING_R))
    eye=layout.eyes[side]
    plugs=[]
    for face in optic.Faces:
        wall=face.Surface
        if (isinstance(wall,Part.Cylinder) and abs(wall.Radius-1.13)<1.e-7 and
                abs(wall.Axis.z)>1.-1.e-7 and hypot(wall.Center.x-eye[0],wall.Center.y-eye[1])<1.e-7):
            limits=face.BoundBox
            plugs.append(stepped(eye,Z,limits.ZMin-eye[2],limits.ZMax-eye[2],1.22))
    if len(plugs)!=4:
        raise ValueError(f'Expected four legacy yaw bearing lands on {side}')
    s=unite(s,*plugs)
    return s.cut([drill(tip,Z,-4.4,.4),drill(eye,Z,-16.,16.)]).removeSplitter()


def lid_with_arm(layout,side,optic):
    route,_,axis=layout.side_rod(side)
    tip=route[-1]; sg=-1. if side=='L' else 1.
    sleeve_end=offset(axis,X,sg*(6.45 if side=='L' else 6.10))
    w=mul(X,sg)
    root=offset(axis,w,1.80); end=offset(tip,w,1.80)
    sleeve=cyl(root,sleeve_end,RING_R)
    neck=flat_bar(root,end,w,2.,2.5)
    body=unite(optic,sleeve,neck,stepped(tip,w,1.80,4.30,RING_R))
    return body.cut([drill(axis,X,-9.,9.),drill(tip,X,-5.,5.)]).removeSplitter()


def lid_pin_mount(layout,side,points):
    _,_,pivot=layout.side_rod(side)
    s=-1. if side=='L' else 1.
    inward=mul(X,-s)
    a=offset(pivot,inward,2.22)
    b=offset(pivot,inward,4.05)
    face=(offset(pivot,inward,5.65)[0],-90.8,114.7)
    root=(offset(face,inward,-.85)[0],face[1],face[2]+1.6)
    stem=flat_bar(a,root,inward,2.08,1.83)
    new=unite(cyl(a,b,2.38),stem,stepped(face,Z,0.,3.2,3.4))
    name='LidPinSeat_'+side
    attach(points,f'eyes_lid_axis_{side.lower()}',name,face,(0.,0.,-1.),PIN_D,'M2, Ø2 × 8 mm axial pin seat; end float on assembly')
    result=new.cut([drill(pivot,X,-7.7,7.7),drill(face,Z,0.,7.,M2_R)]).removeSplitter()
    solids=[solid for solid in result.Solids if solid.Volume>1.e-3]
    if len(solids)!=1:
        raise ValueError(f'{name}: expected one connected bearing bracket')
    return solids[0]


def yaw_tie(layout):
    _,tip,pins=layout.yaw_pins(); left,right=pins['L'],pins['R']
    z=185.05; x=layout.motors['ID1'][0]
    beam=(left,plus(left,(-.5,6.,5.)),(-43.,-70.,167.),(-34.,-65.,z),
          (34.,-65.,z),(43.,-70.,167.),plus(right,(.5,6.,5.)),right)
    raised_tip=offset(tip,Z,6.15)
    branch=flat_bar((x,-65.,raised_tip[2]-1.25),offset(raised_tip,Z,-1.25),Z,2.,2.5)
    slots=unite(*(drill(offset(right,Y,y),Z,-4.,4.) for y in (-.35,.35)),
                box((PIN_D,.70,8.),plus(right,(-PIN_R,-.35,-4.))))
    shape=unite(tube(beam),branch,stepped(raised_tip,Z,-1.25,1.25,RING_R),
                *(stepped(q,Z,-1.25,1.25,RING_R+.2) for q in (left,right)))
    return shape.cut([drill(left,Z,-4.,4.),drill(tip,Z,-4.,10.),slots]).removeSplitter()


def build_other_parts(layout):
    from cradle_cad import build_cradle
    from optic_relief import clear_yaw_journal

    attachments=[]
    parts=build_cradle(layout,attachments)
    recipe=json.loads((HERE/'cradle-routes.json').read_text(encoding='utf-8'))
    reference=App.openDocument(str(LEGACY))
    try:
        for side in 'LR':
            arm=master_arm(layout,side,reference.getObject('Globe'+side).Shape.copy())
            parts['GlobeYawArm_'+side]=clear_yaw_journal(arm,layout.eyes[side],recipe[side])
            parts['LidCrank_'+side]=lid_with_arm(layout,side,reference.getObject('Lid'+side).Shape.copy())
            parts['LidPinSeat_'+side]=lid_pin_mount(layout,side,attachments)
            pin=layout.side_rod(side)[0][0]
            parts['C3Crank_'+side]=c3_crank(C3_FLAT[0 if side=='L' else 2],layout.c3,pin,
                                           -1. if side=='L' else 1.,side_crank=True)
            name='MR104Seat_'+side
            parts[name]=mr104_seat(MR104_STATIONS[0 if side=='L' else 1],layout.c3,name,attachments)
            print('built optics and supports',side,flush=True)
    finally:
        App.closeDocument(reference.Name)
    _,yaw_pin,_=layout.yaw_pins(); _,tilt_pin,tilt_reach=layout.pitch_pins()
    _,blink_pin,blink_reach,_=layout.central_pins()
    for axis,pin in (('ID1',yaw_pin),('ID2',tilt_pin),('ID3',blink_pin)):
        parts[axis+'_Horn']=servo_horn(layout,axis,pin)
        if axis!='ID1':
            parts[axis+'_MotorMount']=fixed_motor_plate(layout,axis,attachments)
    parts['YawTie']=yaw_tie(layout)
    parts['PitchLink']=planar_link(tilt_pin,tilt_reach,axial=-3.55,bow=3.8)
    parts['BlinkCentralLink']=planar_link(blink_pin,blink_reach)
    parts['C3Crank_C']=c3_crank(C3_FLAT[1],layout.c3,blink_reach,-1.)
    return parts,attachments
