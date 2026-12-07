"""Export the printable C2 jaw solids from jaw/v4/params.toml using FreeCAD."""

from argparse import ArgumentParser
import json

import FreeCAD as App
import MeshPart
import Part
import numpy as np
from scipy.spatial import ConvexHull

from design import (A, ANCHORS, ARM_OFFSET, B, BEARING_DIMS_MM, BEARING_OD_MM, CRANK_THICKNESS_MM,
                    EYE_RADIUS_MM, F, LEFT_BUSHING_T, LEGACY, MOTOR_R, OUT, P, PARAMS, PIN_MM, RADIAL,
                    RIGHT_BEARING_T, ROUTE, U, V, W, profile_points, save, sha, tangents)


WORK=OUT/".work"


def vec(value):
    return App.Vector(*map(float,value))


def cylinder(center,direction,start,end,radius):
    return Part.makeCylinder(float(radius),float(end-start),vec(center+start*direction),vec(direction))


def local_box(center,low,high):
    shape=Part.makeBox(*(float(b-a) for a,b in zip(low,high,strict=True)))
    matrix=np.column_stack((U,V,W))
    shape.Placement=App.Placement(vec(center+matrix@np.asarray(low)),App.Rotation(vec(U),vec(V),vec(W),"XYZ"))
    return shape


def merge(*shapes):
    return shapes[0].fuse(list(shapes[1:])).removeSplitter() if len(shapes)>1 else shapes[0]


def subtract(shape,*tools):
    return shape.cut(list(tools)).removeSplitter()


def pin_bore(center,start,end,key=False):
    tool=cylinder(center,U,start,end,PIN_MM/2.)
    if key:
        # Ø4.00 pin with a V-side 0.65 mm deep flat, and 0.075 mm on each fitting face.
        tool=tool.cut(local_box(center,(start-.2,1.425,-3.),(end+.2,3.,3.)))
    return tool


def polygon(points):
    result=list(map(vec,points))
    return Part.makePolygon(result+result[:1])


def flat_bar(a,b,width,depth):
    side=np.cross(U,b-a)
    side*=width/(2.*np.linalg.norm(side))
    plane=np.asarray([a+side,b+side,b-side,a-side])-U*depth/2.
    return Part.Face(polygon(plane)).extrude(vec(U*depth))


def tube(a,b,radius):
    t=b-a
    length=np.linalg.norm(t)
    return merge(cylinder(a,t/length,0.,length,radius),Part.makeSphere(radius,vec(a)),Part.makeSphere(radius,vec(b)))


def segment_solid(first,last):
    # Build the same convex segment envelope used by the mesh clearance screen.
    points=np.vstack((first,last))
    hull=ConvexHull(points)
    faces=[]
    for triangle,plane in zip(hull.simplices,hull.equations,strict=True):
        face=points[triangle]
        normal=np.cross(face[1]-face[0],face[2]-face[0])
        if normal@plane[:3]<0.:
            face=face[::-1]
        faces.append(Part.Face(polygon(face)))
    return Part.makeSolid(Part.makeShell(faces)).removeSplitter()


def rod(route,sizes,x_min=None):
    pins=route[[0,-1]]
    eyes=[cylinder(p,U,-CRANK_THICKNESS_MM/2.,CRANK_THICKNESS_MM/2.,EYE_RADIUS_MM) for p in pins]
    sec=tangents(route)
    rings=[profile_points(i,sizes,route,sec) for i in range(len(route))]
    segments=[segment_solid(a,b) for a,b in zip(rings[:-1],rings[1:])]
    shape=subtract(merge(*segments,*eyes),*(pin_bore(p,-5.,5.) for p in pins))
    if x_min is not None:
        bounds=shape.BoundBox
        wall=Part.makeBox(x_min-bounds.XMin+2.,bounds.YLength+4.,bounds.ZLength+4.,
                          App.Vector(bounds.XMin-2.,bounds.YMin-2.,bounds.ZMin-2.))
        shape=subtract(shape,wall)
    return shape


def coupling():
    # Locate the two catalogue horn screws at 90 degrees on the radius-6 pattern.
    # Clock the factory splined horn so the attachment posts face away from the rod.
    offset=(6.*V,-6.*W)
    horn_offsets=[F+r for r in offset]
    web_depth=2.2
    start,stop=.0,5.5-CRANK_THICKNESS_MM/2.
    pads=[cylinder(p,U,start,stop,2.75) for p in horn_offsets]
    web=flat_bar(*(p+U*web_depth/2. for p in horn_offsets),4.8,web_depth)
    horn=subtract(merge(web,*pads),*(cylinder(p,U,-.5,stop+.5,1.15) for p in horn_offsets))
    top_gear=[A+r for r in offset]
    gear_stop=A+RADIAL
    half=CRANK_THICKNESS_MM/2.
    crank=subtract(merge(cylinder(A,U,-half,half,5.3),cylinder(gear_stop,U,-half,half,EYE_RADIUS_MM),
                         flat_bar(A,gear_stop,4.8,CRANK_THICKNESS_MM),
                         *(cylinder(p,U,-half,half,2.75) for p in top_gear),
                         *(flat_bar(A,p,4.8,CRANK_THICKNESS_MM) for p in top_gear)),
                   cylinder(A,U,-3.,3.,2.3),pin_bore(gear_stop,-3.,3.),
                   *(cylinder(p,U,-3.,3.,1.15) for p in top_gear))
    return horn,crank,horn_offsets


def jaw_crank():
    center=B+RADIAL
    half=CRANK_THICKNESS_MM/2.
    return subtract(merge(cylinder(B,U,-half,half,4.95),cylinder(center,U,-half,half,EYE_RADIUS_MM),
                          flat_bar(B,center,4.8,CRANK_THICKNESS_MM)),
                    pin_bore(B,-3.,3.,key=True),pin_bore(center,-3.,3.))


def under_jaw_arm(side):
    left=side=="L"
    sign=-1. if left else 1.
    old=ANCHORS[side]
    anchor=np.array([old["face_x_mm"],*old["centre_yz_mm"]])+ARM_OFFSET
    outward=sign*U
    anchor_dir=np.array([sign,0.,0.])
    bearing=P+U*(LEFT_BUSHING_T if left else RIGHT_BEARING_T)
    # Recess the arm bulk behind the pin seat. Its narrow keyed nose stays coaxial.
    start,end=(2.89,7.25) if left else (3.90,7.40)
    hinge=cylinder(bearing,outward,start,end,4.85)
    foot=cylinder(anchor,anchor_dir,-4.35,0.,5.25)
    tab_lo=anchor+np.array([min(-.4*sign,1.28*sign),2.82,-1.15])
    tab_hi=anchor+np.array([max(-.4*sign,1.28*sign),4.60,+1.15])
    tab=Part.makeBox(*map(float,tab_hi-tab_lo),vec(tab_lo))
    near=bearing+(end-.85)*outward+np.array([0.,-2.15,-1.])
    far=anchor-2.60*anchor_dir
    bend=(near+far)*.5+np.array([0.,-3.3,1.])
    if left:
        bore=pin_bore(bearing,-end-1.,-start+1.)
        keep=local_box(bearing,(-85.,-85.,-85.),(-start,85.,85.))
    else:
        bore=pin_bore(bearing,1.8,end+1.,key=True)
        keep=local_box(bearing,(start,-85.,-85.),(85.,85.,85.))
    arm=merge(hinge,foot,tab,tube(near,bend,3.8),tube(bend,far,3.8)).common(keep).removeSplitter()
    if not left:
        arm=merge(arm,cylinder(bearing,outward,2.5,start+.12,3.6))
    return subtract(arm,bore,cylinder(anchor,anchor_dir,-8.45,.15,1.8)),anchor


def fixed_seat(side,configuration):
    left=side=="L"
    center=P+U*(LEFT_BUSHING_T if left else RIGHT_BEARING_T)
    assert np.allclose(center,configuration["center_xyz_mm"],atol=1.e-8)
    start,end=configuration["axial_span_mm"]
    collar=cylinder(center,U,start,end,configuration["rim_radius_mm"])
    ears=[np.asarray(p["lug_center_xyz_mm"]) for p in configuration["selected"]]
    pads=[cylinder(p,U,start,end,configuration["ear_radius_mm"]) for p in ears]
    screw=[cylinder(p,U,start-.12,end+.12,1.8) for p in ears]
    if left:
        tools=[pin_bore(center,start-.15,end+.15)]
    else:
        # MR104 is installed from minus U. Its outer race seats on the 1.28 mm shoulder.
        tools=[cylinder(center,U,start-.17,2.02,BEARING_OD_MM/2.),
               cylinder(center,U,1.95,end+.16,4.2)]
    seat=subtract(merge(collar,*pads),*tools,*screw)
    face=end if left else start
    direction=U if left else -U
    attachments=[{"id":f"jaw_pin_seat_{side}_{i}","center_xyz_mm":(p+face*U).tolist(),
                  "into_chassis_xyz":direction.tolist(),"bore_diameter_mm":3.6,"depth_mm":3.}
                 for i,p in enumerate(ears,1)]
    return seat,center,attachments


def write_part(label,shape):
    if not shape.isValid() or len(shape.Solids)!=1 or shape.Volume<=0.:
        raise ValueError(f"{label} has {len(shape.Solids)} solids, validity {shape.isValid()}")
    stl,step=(OUT/"parts"/(label+s) for s in (".stl",".step"))
    MeshPart.meshFromShape(Shape=shape,LinearDeflection=.025,AngularDeflection=.10,Relative=False).write(str(stl))
    shape.exportStep(str(step))
    back=Part.read(str(step))
    assert back.isValid() and len(back.Solids)==1 and abs(back.Volume-shape.Volume)<.01
    bounds=shape.BoundBox
    return {"stl":stl.relative_to(OUT).as_posix(),"step":step.relative_to(OUT).as_posix(),
            "stl_sha256":sha(stl),"step_sha256":sha(step),"freecad_solid_valid":True,
            "volume_mm3":shape.Volume,
            "assembly_bounds_xyz_mm":[[bounds.XMin,bounds.YMin,bounds.ZMin],[bounds.XMax,bounds.YMax,bounds.ZMax]]}


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--rod-only",action="store_true",help="Re-export the adjusted link and retain the other files.")
    args=parser.parse_args()
    WORK.mkdir(exist_ok=True)
    (OUT/"parts").mkdir(exist_ok=True)
    record=json.loads((OUT/"section-sizing.json").read_text(encoding="utf-8"))
    seat_config=json.loads((OUT/"seat-sizing.json").read_text(encoding="utf-8"))
    assert record["fixed_pin_centres_xyz_mm"]==ROUTE[[0,-1]].tolist()
    route=np.asarray(record["centerline_xyz_mm"])
    assert np.array_equal(route[[0,-1]],ROUTE[[0,-1]])
    chosen=np.asarray(record["section_vertices_mm"])
    adjustment=record.get("integration_adjustment")
    trim=adjustment["rod_body_min_x_mm"] if adjustment else None
    solid=rod(route,chosen,trim)
    solid.exportBrep(str(WORK/"rod-final.brep"))
    if args.rod_only:
        manifest_path=OUT/"parts-manifest.json"
        manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
        assert adjustment and manifest["source_params_sha256"]==sha(PARAMS)
        assert manifest["rod_centerline_xyz_mm"]==route.tolist()
        assert manifest["section_sizes_width_thickness_mm"]==chosen.tolist()
        manifest["parts"]["JawBentPushrod"]=write_part("JawBentPushrod",solid)
        manifest.update(revision="20-integration-fix",integration_adjustment=adjustment)
        save(manifest_path,manifest)
        print("JawBentPushrod",round(solid.Volume,2),"mm3",flush=True)
        return
    horn,upper,horn_screws=coupling()
    parts={"ID6Horn":horn,"ID6UpperCrank":upper,"TMJLowerCrank":jaw_crank(),"JawBentPushrod":solid}
    points=[]
    interfaces={"mandible_mate_plane_centers_mm":{},"bearing_centers_mm":{},
                "stock_horn_mount_centers_mm":np.asarray(horn_screws).tolist(),
                "pushrod_pin_centers_mm":ROUTE[[0,-1]].tolist(),
                "shaft_axes_mm":{"TMJ":B.tolist(),"ID6":A.tolist()},"parallel_axis_xyz":U.tolist()}
    for side in "LR":
        arm,anchor=under_jaw_arm(side)
        seat,center,attachments=fixed_seat(side,seat_config[side])
        parts["MandibleArm"+side]=arm
        parts["JawPinSeat"+side]=seat
        points.extend(attachments)
        interfaces["bearing_centers_mm"][side]=center.tolist()
        interfaces["mandible_mate_plane_centers_mm"][side]=anchor.tolist()
    for i,(y,z) in enumerate(((-8.,-7.5),(8.,-7.5),(-8.,22.5),(8.,22.5)),1):
        local=np.array([29.2,y,z])
        points.append({"id":f"id6_back_m2_{i}","center_xyz_mm":(F+MOTOR_R@local).tolist(),
                       "into_chassis_xyz":MOTOR_R[:,0].tolist(),"bore_diameter_mm":2.3,"depth_mm":3.})
    interfaces.update({"pin_bore_mm":PIN_MM,"mr104_mm":list(BEARING_DIMS_MM),"mr104_pocket_mm":BEARING_OD_MM,
                       "mr104_quantity_used":1,"tmj_right_shaft_t_span_mm":[32.85,42.85],
                       "right_pin_flat_plane_from_axis_mm":1.35,"pin_rigid_key_in_crank_and_arm":True})
    detail={}
    for name,part in parts.items():
        detail[name]=write_part(name,part)
        print(name,round(detail[name]["volume_mm3"],2),"mm3",flush=True)
    save(OUT/"attachment-points.json",points)
    save(OUT/"parts-manifest.json",{"source_params":str(PARAMS),"source_params_sha256":sha(PARAMS),
        "mandible_anchor_source_sha256":sha(LEGACY/"jaw-anchor-plan.json"),"coordinates":"neutral head, assembly mm",
        "revision":"20-integration-fix" if adjustment else "19-1","parts":detail,"interfaces":interfaces,
        "integration_adjustment":adjustment,
        "rod_centerline_xyz_mm":route.tolist(),"section_sizes_width_thickness_mm":chosen.tolist()})


if __name__=="__main__":
    main()
