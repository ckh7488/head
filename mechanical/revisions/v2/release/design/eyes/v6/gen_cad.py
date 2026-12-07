"""Create assembly-mm eye-module solids from the released v4 parameters."""

from argparse import ArgumentParser
from math import cos, pi, sin
from pathlib import Path
import json

import FreeCAD as App
import Mesh
import MeshPart
import Part

from cad_layout import (HERE, LEGACY, PARAMS, PIN_D, SHELL, Layout, X, Y, Z, cross,
                        dot, flatten_rows, length, minus, mix, mul, plus, sha, unit)


PIN_R = PIN_D / 2
RING_R = PIN_R + 2.
LINK_WIDTH = 2.5
M2_R = PIN_R
M3_R = 1.575


def vec(p):
    return App.Vector(*p)


def offset(p,axis,d):
    return plus(p,mul(axis,d))


def stepped(p, axis, low, high, r):
    return Part.makeCylinder(r,high-low,vec(offset(p,axis,low)),vec(axis))


def cyl(a,b,r):
    d=minus(b,a)
    return Part.makeCylinder(r,length(d),vec(a),vec(d))


def box(size,p):
    return Part.makeBox(*size,vec(p))


def unite(*solids):
    return (solids[0].multiFuse(list(solids[1:])) if len(solids)>1 else solids[0]).removeSplitter()


def thick_segment(a,b,r):
    axis=unit(minus(b,a))
    return cyl(offset(a,axis,-.06),offset(b,axis,.06),r)


def tube(route,r=2.,cap_overlap=.015):
    # Give the sweep junctions finite overlap instead of tangent BRep seams.
    caps=[Part.makeSphere(r+cap_overlap,vec(p)) for p in route]
    stems=[thick_segment(a,b,r) for a,b in zip(route[:-1],route[1:],strict=True) if length(minus(b,a))>1.e-5]
    return unite(*stems,*caps)


def drill(p,axis,start,stop,r=PIN_R):
    return stepped(p,axis,start-.05,stop+.05,r)


def offsets_at(s,control):
    for (a,v0),(b,v1) in zip(control[:-1],control[1:],strict=True):
        if a-1.e-7<=s<=b+1.e-7:
            return mix(v0,v1,(s-a)/(b-a))
    return (0.,0.,0.)


def profiled_path(route, rows, bend):
    spans=[0.]
    marked=[]
    for a,b in zip(route[:-1],route[1:],strict=True):
        spans.append(spans[-1]+length(minus(b,a)))
    for row in rows:
        i=row['segment']
        marked.append((max(spans[0],spans[i]+row['a_mm']-.65),
                       min(spans[-1],spans[i]+row['b_mm']+.65),row['thin_xyz']))
    control=bend or [(0.,(0.,0.,0.)),(spans[-1],(0.,0.,0.))]
    if any(length(v)>1.e-8 for _,v in (control[0],control[-1])):
        raise ValueError('A correction cannot displace an end pin')
    shoulders=[min(spans[-1],max(0.,s)) for a,b,_ in marked for s in (a-.7,a,b,b+.7)]
    pin_necks=[2.8,3.55,spans[-1]-11.75,spans[-1]-11.0]
    knots=sorted({round(s,7) for s in (spans+shoulders+pin_necks+[s for s,_ in control])})

    def at(s):
        for i,(a,b) in enumerate(zip(spans[:-1],spans[1:],strict=True)):
            if s<=b+1.e-7:
                p=mix(route[i],route[i+1],(s-a)/(b-a))
                return plus(p,offsets_at(s,control))
        raise ValueError('Profile station outside the rod')

    def flat(s):
        result=next((n for a,b,n in marked if a-1.e-7<=s<=b+1.e-7),None)
        return None if result is None else tuple(result)

    points=[at(s) for s in knots]
    points[0],points[-1]=route[0],route[-1]
    flags=[flat((a+b)/2) for a,b in zip(knots[:-1],knots[1:],strict=True)]
    return knots,points,flags,marked


def projected(direction,tangent):
    return minus(direction,mul(tangent,dot(direction,tangent)))


def link_sweep(stations,points,flags):
    """Loft the same profiles through each bend; avoid tangential tube seams."""
    directions=[unit(minus(b,a)) for a,b in zip(points[:-1],points[1:],strict=True)]
    previous=Y
    sections=[]
    for i,(station,p) in enumerate(zip(stations,points,strict=True)):
        tangent=unit(plus(directions[max(0,i-1)],directions[min(i,len(directions)-1)]))
        thin=next((flag for flag in flags[max(0,i-1):i+1] if flag is not None),None)
        if station<=2.800001 or stations[-1]-station<=11.000001:
            thin=X
        candidate=projected(thin if thin is not None else previous,tangent)
        if length(candidate)<1.e-7:
            candidate=projected(min((X,Y,Z),key=lambda d: abs(dot(d,tangent))),tangent)
        normal=unit(candidate)
        if dot(normal,previous)<0.:
            normal=mul(normal,-1.)
        previous=normal
        width_dir=cross(normal,tangent)
        height=1.25 if thin is not None else 2.
        outline=[]
        for k in range(32):
            angle=2.*pi*k/32
            h=max(-height,min(height,2.*sin(angle)))
            outline.append(vec(plus(p,plus(mul(width_dir,2.*cos(angle)),mul(normal,h)))))
        sections.append(Part.makePolygon(outline+outline[:1]))
    return Part.makeLoft(sections,True,True)


def lid_link(layout, side, profiles):
    route,_,_=layout.side_rod(side)
    rows=profiles['intervals'][side]
    if [(r['segment'],r['a_mm'],r['b_mm']) for r in rows]!=[(r['segment'],r['a_mm'],r['b_mm']) for r in flatten_rows(layout)[side]]:
        raise ValueError('Profile changed the requested flatten intervals')
    stations,points,flags,marked=profiled_path(route,rows,profiles.get('bend',{}).get(side))
    sweep=link_sweep(stations,points,flags)
    pins=(route[0],route[-1])
    bosses=[stepped(q,X,-LINK_WIDTH/2,LINK_WIDTH/2,RING_R) for q in pins]
    b=unite(sweep,*bosses).cut([drill(p,X,-2.6,2.6) for p in pins]).removeSplitter()
    info={'pins_xyz_mm':[route[0],route[-1]],'pin_axis_xyz':X,'bore_mm':PIN_D,'pin_spacing_mm':length(minus(route[-1],route[0])),
          'stations_mm':stations,'centerline_xyz_mm':points,'flat_intervals_expanded_mm':marked,'bend':profiles.get('bend',{}).get(side,[])}
    return b,info


def save_parts(out,items):
    meshes,steps = out/'stl',out/'step'
    meshes.mkdir(exist_ok=True,parents=True); steps.mkdir(exist_ok=True,parents=True)
    report={}
    for name,shape in items.items():
        if len(shape.Solids)!=1 or not shape.isValid() or not shape.isClosed() or shape.Volume<=1.e-6:
            raise ValueError(f'{name}: bad solid ({len(shape.Solids)} solids, valid={shape.isValid()})')
        stl,step=meshes/f'{name}.stl',steps/f'{name}.step'
        if name=='PitchCradle_L':
            vertices,faces=shape.cleaned().tessellate(.005)
            mesh=Mesh.Mesh([[vertices[i] for i in face] for face in faces])
        else:
            mesh=MeshPart.meshFromShape(Shape=shape,LinearDeflection=.012,AngularDeflection=.12,Relative=False)
        mesh.write(str(stl))
        shape.exportStep(str(step))
        bd=shape.BoundBox
        report[name]={'stl':f'stl/{stl.name}','step':f'step/{step.name}','solid_count':1,'volume_mm3':shape.Volume,
                      'bbox_xyz_mm':[[bd.XMin,bd.YMin,bd.ZMin],[bd.XMax,bd.YMax,bd.ZMax]],'triangles':mesh.CountFacets,
                      'stl_sha256':sha(stl),'step_sha256':sha(step)}
        print(name,mesh.CountFacets,round(shape.Volume,3),flush=True)
    return report


def main():
    parser=ArgumentParser()
    parser.add_argument('--params',type=Path,default=PARAMS)
    parser.add_argument('--profile',type=Path,default=HERE/'profile.json')
    parser.add_argument('--out',type=Path,default=HERE)
    parser.add_argument('--links-only',action='store_true')
    args=parser.parse_args()
    output=args.out.resolve()
    if not output.is_relative_to(HERE):
        raise ValueError('All outputs must stay under eyes/v6')
    output.mkdir(exist_ok=True,parents=True)
    layout=Layout(args.params)
    form=json.loads(args.profile.read_text(encoding='utf-8'))
    if (form['params_sha256'],form['shell_sha256'])!=(sha(args.params),sha(SHELL)):
        raise ValueError('Profile inputs do not match the frozen mechanism and shell')
    pieces={}; meta={}
    for side in 'LR':
        name='BlinkLink_'+side
        pieces[name],meta[side]=lid_link(layout,side,form)
    if not args.links_only:
        from other_parts import build_other_parts
        others,attachments=build_other_parts(layout)
        pieces.update(others)
        (output/'attachment-points.json').write_text(json.dumps(attachments,indent=2)+'\n',encoding='utf-8')
    manifest={'coordinate_frame':layout.p['coordinate_frame'],'params_sha256':sha(args.params),'shell_sha256':sha(SHELL),
              'profile_sha256':sha(args.profile),'link_geometry':meta,'parts':save_parts(output,pieces)}
    if not args.links_only:
        manifest['optics_reference_sha256']=sha(LEGACY)
        manifest['parts']['PitchCradleBridge']['actor']='pitch_frame'
        from cradle_cad import PAD_X, PAD_Y, PAD_Z
        manifest['rigid_fastener_faces']=[{
            'parts':['PitchCradleBridge','PitchCradle_'+side],
            'actor':'pitch_frame','center_xyz_mm':[sign*PAD_X,PAD_Y,PAD_Z],
            'radius_mm':4.1,'hardware':'M3',
        } for side,sign in (('L',-1.),('R',1.))]
        manifest['stock_mount_offsets_mm']={axis+'_case':minus(layout.motor_case_origin(axis),layout.motors[axis])
                                              for axis in layout.case_axial}
        routes=json.loads((HERE/'cradle-routes.json').read_text(encoding='utf-8'))
        manifest['yaw_dowels']={name:{'xy_mm':layout.eyes[name[-1]][:2],'z_mm':span,
                                        'diameter_mm':2.,'actor':'yaw_globe_'+name[-1],
                                        'cradle_side':name[-1] if ((name.startswith('EyeYawPin'))==
                                                        routes[name[-1]].get('reuse_stock_pin',False)) else None}
                                 for name,span in layout.mount_layout['yaw_dowels_mm'].items()}
        manifest['cradle_route_sha256']=sha(HERE/'cradle-routes.json')
        manifest['mount_layout_sha256']=sha(HERE/'mount-layout.toml')
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
