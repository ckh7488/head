"""Add a two-M3 lap joint to a split v6 frame using registered mesh clearance."""

from argparse import ArgumentParser
from copy import deepcopy
from itertools import product
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
MOTION=HERE.parents[1]
sys.path[:0]=[str(MOTION/"integration/.work/stage6"),str(HERE.parent/"v6")]
from registered import Registered
from scene import digest, np, read, save, tr
from mesh_clearance import MeshClearance
from split22 import Manifold, parts, solid, union, write_solid

R=6.45
LOWER=5.1
UPPER=4.1
BORE=1.90
SCREW_LENGTH=12.
NUT_HEIGHT=2.5
NUT_RECESS=2.65
NUT_AF=5.85
HEAD_RELIEF_RADIUS=3.12


def cylinder(pt,low,high,r,segments=64):
    return Manifold.cylinder(high-low,r,circular_segments=segments).translate([pt[0],pt[1],pt[2]+low])


def capsule(centres,low,high,r):
    return union([cylinder(c,low,high,r) for c in centres]).hull()


def bolt_stations(origin,u,spacing):
    return [origin-u*spacing/2.,origin+u*spacing/2.]


def variants(record):
    n=np.asarray(record["normal"])
    u=np.array([-n[1],n[0],0.])
    for patch in sorted(record["seam"],key=lambda p:-p["shared_section_mm2"]):
        origin=np.asarray(patch["center_xyz_mm"])
        for a,b,z,d in product((0.,-.8,.8),(0.,-1.7,1.7),(-.8,0.,.8),(12.,14.)):
            center=origin+a*n+b*u+np.array([0.,0.,z])
            yield n,u,center,d,bolt_stations(center,u,d)


def clearance_points(normal,u,centre,spacing):
    # A rectangular sample box bounds the complete cylindrical hull and its nuts.
    dims=(R,spacing/2.+R,max(LOWER,UPPER))
    grid=[np.linspace(-width,width,int(np.ceil(2*width/1.15))+1) for width in dims]
    points=np.stack(np.meshgrid(*grid,indexing="ij"),axis=-1).reshape(-1,3)
    x,y,z=points.T
    near=x**2+np.maximum(0.,np.abs(y)-spacing/2.)**2<=(R+.98)**2
    near&=(z>=-LOWER-.98)&(z<=UPPER+.98)
    return centre+points[near]@np.column_stack((normal,u,[0.,0.,1.])).T


def build_joint(a,b,stations,low_first,bridge=True,min_root=15.):
    def plate(low,high,radius):
        return capsule(stations,low,high,radius) if bridge else union([cylinder(p,low,high,radius) for p in stations])

    slab_lower=plate(-LOWER,0.,R)
    slab_upper=plate(0.,UPPER,R)
    lower,upper=(a,b) if low_first=="FrameA" else (b,a)
    # Clear the vertical approach of the two flanges beyond their seating faces.
    removed_lower=plate(0.,UPPER+22.,R+.56)
    removed_upper=plate(-LOWER-22.,0.,R+.56)
    lcut,ucut=lower-removed_lower,upper-removed_upper
    roots=[(lcut^slab_lower).volume(),(ucut^slab_upper).volume()]
    if min(roots)<min_root:
        return None
    bores=union([cylinder(pt,UPPER-SCREW_LENGTH-.45,UPPER+.12,BORE) for pt in stations])
    pockets=union([cylinder(pt,-LOWER-12.,-LOWER+NUT_RECESS,NUT_AF/np.sqrt(3.),6) for pt in stations])
    lead_ins=union([cylinder(pt,-LOWER-12.,-LOWER,6.25/np.sqrt(3.),6) for pt in stations])
    access=union([cylinder(pt,UPPER,UPPER+100.,HEAD_RELIEF_RADIUS) for pt in stations])
    low=union([lcut,slab_lower])-union([bores,pockets,lead_ins,access])
    high=union([ucut,slab_upper])-union([bores,access])
    if len(parts(low))!=1 or len(parts(high))!=1 or (low^high).volume()>1.e-4:
        return None
    if any(abs((low ^ high.translate([0.,0.,dz])).volume())>1.e-4 for dz in (.44,1.25,2.5)):
        return None
    return ({"FrameA":low,"FrameB":high} if low_first=="FrameA" else {"FrameA":high,"FrameB":low}),roots


def make_hardware(centres):
    parts_by_name={}
    for i,pt in enumerate(centres,1):
        shank=cylinder(pt,UPPER-SCREW_LENGTH,UPPER+.015,1.5)
        head=cylinder(pt,UPPER,UPPER+3.0,2.75)
        parts_by_name[f"ChassisM3Screw{i}"]=union([shank,head])
        z=-LOWER+NUT_RECESS
        nut=cylinder(pt,z-NUT_HEIGHT,z,5.5/np.sqrt(3.),6)-cylinder(pt,z-NUT_HEIGHT-.1,z+.1,1.53)
        parts_by_name[f"ChassisM3Nut{i}"]=nut
    return parts_by_name


def export_join(record,out,source,low_first,stations,meshes,roots,bound):
    for name,shape in meshes.items():
        record["pieces"][name]=write_solid(shape,out/(name+".stl"))
    hardware={name:write_solid(shape,out/(name+".stl")) for name,shape in make_hardware(stations).items()}
    record.update(join={"lower_piece":low_first,"upper_piece":"FrameB" if low_first=="FrameA" else "FrameA",
                        "m3_axis_xyz":[0.,0.,1.],"m3_bore_mm":BORE*2.,"bolt_length_mm":SCREW_LENGTH,
                        "head_access_diameter_mm":HEAD_RELIEF_RADIUS*2.,"nut_lead_in_af_mm":6.25,
                        "nut_recess_af_mm":NUT_AF,"nut_recess_depth_mm":NUT_RECESS,
                        "centres_xyz_mm":[p.tolist() for p in stations],"joint_overlap_with_parent_mm3":roots,
                        "point_probe_bound_mm":float(bound),"conservative_box_cover_mm":1.,"hardware":hardware})
    record["split_source_receipt"]=str(source/"candidate.json")
    save(out/"candidate.json",record)
    print(out.name,low_first,"fastener centres",record["join"]["centres_xyz_mm"],"root overlaps",roots,"point bound",bound,flush=True)


def join(source,out,low_first,device):
    record=read(source/"candidate.json")
    source_files={key:source/row["stl"] for key,row in record["pieces"].items()}
    if any(digest(path)!=record["pieces"][name]["stl_sha256"] for name,path in source_files.items()):
        raise ValueError("The split meshes changed after the insertion trial")
    a,b=(solid(tr.load_mesh(source_files[k])) for k in ("FrameA","FrameB"))
    inputs=list(variants(record))
    outlines=[clearance_points(n,u,p,s) for n,u,p,s,_ in inputs]
    all_points=np.vstack(outlines)
    bounds=np.array([all_points.min(0),all_points.max(0)])
    out.mkdir(parents=True,exist_ok=True)
    rig=Registered("a",preview=True)
    guard=MeshClearance([rig],bounds,out,device)
    witnesses=guard.query(all_points)
    sections=np.split(witnesses,np.cumsum([len(x) for x in outlines])[:-1])
    limits=np.array([float(p.min()) for p in sections])
    results=[]
    for i in np.argsort(limits)[::-1]:
        n,u,c,spacing,stations=inputs[i]
        fit=build_joint(a,b,stations,low_first)
        results.append({"center_xyz_mm":c.tolist(),"spacing_mm":spacing,"mesh_bound_mm":float(limits[i]),
                         "fit":fit is not None})
        if fit is None:
            continue
        meshes,roots=fit
        try:
            export_join(deepcopy(record),out,source,low_first,stations,meshes,roots,limits[i])
        except ValueError as error:
            results[-1]["export_error"]=str(error)
            continue
        save(out/"join-proposals.json",results)
        return
    save(out/"join-proposals.json",results)
    raise RuntimeError("No joint proposal made two joined closed meshes")


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--lower",choices=("FrameA","FrameB"),default="FrameA")
    parser.add_argument("--device",default="cuda:1")
    args=parser.parse_args()
    if not args.out.resolve().is_relative_to(HERE):
        parser.error("Joint CAD output must stay in chassis/v7")
    join(args.source.resolve(),args.out.resolve(),args.lower,args.device)


if __name__=="__main__":
    main()
