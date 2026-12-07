"""Split the released v6 mesh along connected branches, keeping every fixed mounting seat."""

from argparse import ArgumentParser
from dataclasses import dataclass
from itertools import product
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
MOTION=HERE.parents[1]
sys.path[:0]=[str(MOTION/"integration/.work/stage5"),str(HERE.parent/"v6")]
from scene import digest, np, read, save, tr
from assemble_mesh import separate_coincident_vertices
from manifold3d import Error, Manifold, Mesh64, OpType

WORK=HERE/".work"
OLD=HERE.parent/"v6"
SPLIT_GAP=.50


def solid(mesh):
    if not mesh.is_volume:
        raise ValueError("Source mesh is not a closed oriented volume")
    result=Manifold(Mesh64(vert_properties=np.ascontiguousarray(mesh.vertices,dtype=np.float64),
                           tri_verts=np.ascontiguousarray(mesh.faces,dtype=np.uint64)))
    if result.status()!=Error.NoError:
        raise ValueError(f"Mesh construction failed: {result.status()}")
    return result


def union(shapes):
    return Manifold.batch_boolean(shapes,OpType.Add)


def parts(shape):
    return sorted([s for s in shape.decompose() if s.volume()>.01],key=lambda p:-p.volume())


def write_solid(shape,path):
    if len(parts(shape))!=1:
        raise ValueError(f"Expected one connected material piece: {path.name}")
    for tolerance in (.001,.0001,0.):
        closed=shape.simplify(tolerance).to_mesh64()
        mesh=tr.Trimesh(vertices=closed.vert_properties[:,:3],faces=closed.tri_verts,process=False)
        kept=[p for p in mesh.split(only_watertight=False,repair=False) if abs(p.volume)>1.e-7]
        mesh=tr.util.concatenate(kept)
        for distance in (0.,.00035,.001):
            candidate,num=separate_coincident_vertices(mesh,distance) if distance else (mesh,0)
            candidate.export(path)
            check=tr.load_mesh(path)
            if check.is_volume:
                return {"stl":path.name,"stl_sha256":digest(path),"volume_mm3":float(check.volume),
                        "triangles":len(check.faces),"point_separation_mm":distance,"separated_vertices":num,
                        "simplification_mm":tolerance,"bounds_xyz_mm":check.bounds.tolist(),"solid_count":1}
    raise ValueError(f"STL did not retain a closed material piece: {path.name}")


def touches(left,right,n):
    # A short normal overlap exposes a shared cut face without closing remote gaps.
    intersections={}
    for i,a in enumerate(left):
        a_box=np.array(a.bounding_box()).reshape(2,3)
        for j,b in enumerate(right):
            shifted=b.translate(-.035*n)
            b_box=np.array(shifted.bounding_box()).reshape(2,3)
            if np.any(a_box[1] < b_box[0]) or np.any(b_box[1] < a_box[0]):
                continue
            joint=a^shifted
            if joint.volume()>1.e-4:
                intersections[i,len(left)+j]=joint
    return intersections


def connected(ids,edges):
    remaining=set(ids)
    hit={remaining.pop()}
    while remaining:
        adjacent={b for a,b in edges if a in hit}|{a for a,b in edges if b in hit}
        add=remaining&adjacent
        if not add:
            return False
        hit|=add
        remaining-=add
    return True


@dataclass
class Partition:
    score: float
    n: np.ndarray
    offset: float
    angle_deg: float
    first: Manifold
    second: Manifold
    seam: list


def candidates(frame,options):
    result=[]
    for option in options:
        n=np.asarray(option["normal"])
        distance=option["offset_mm"]
        pos,neg=frame.split_by_plane(n,distance)
        left,right=parts(neg),parts(pos)
        cut=touches(left,right,n)
        if len(left)+len(right)>9 or not cut:
            continue
        items=[*left,*right]
        volume=[p.volume() for p in items]
        free=[k for k in range(len(items)) if k not in (0,len(left))]
        best=None
        for labels in product((False,True),repeat=len(free)):
            flags={0:False,len(left):True,**dict(zip(free,labels))}
            a=[i for i,k in flags.items() if not k]
            b=[i for i,k in flags.items() if k]
            if not connected(a,cut) or not connected(b,cut):
                continue
            swaps=sum(volume[i] for i,k in flags.items() if k!=(i>=len(left)))
            balance=min(sum(volume[i] for i in a),sum(volume[i] for i in b))/frame.volume()
            seam=[v for (i,j),v in cut.items() if flags[i]!=flags[j]]
            score=balance-.24*swaps/frame.volume()-.003*len(seam)
            if best is None or score>best[0]:
                best=score,a,b,seam
        if best:
            score,a,b,seam=best
            first=union([items[i] for i in a])
            second=union([items[i] for i in b])
            if len(parts(first))==1 and len(parts(second))==1:
                result.append(Partition(score,n,distance,option["angle_deg"],first,second,seam))
    return sorted(result,key=lambda v:-v.score)


def local_box(n,u,a0,a1,b0,b1,z0,z1):
    local=Manifold.cube((a1-a0,b1-b0,z1-z0))
    matrix=np.column_stack((n,u,[0.,0.,1.],a0*n+b0*u+np.array([0.,0.,z0])))
    return local.transform(matrix)


def seam_cut(option, gap=SPLIT_GAP):
    n=option.n
    u=np.array([-n[1],n[0],0.])
    a=option.offset
    relief=[]
    patches=[]
    for patch in option.seam:
        vertices=patch.to_mesh64().vert_properties[:,:3]
        tangential=vertices@u
        z=vertices[:,2]
        low_u,high_u=float(tangential.min()),float(tangential.max())
        low_z,high_z=float(z.min()),float(z.max())
        relief.append(local_box(n,u,a-gap/2.,a+gap/2.,low_u-.65,high_u+.65,low_z-.65,high_z+.65))
        patches.append({"bounds_u_z_mm":[[low_u,low_z],[high_u,high_z]],
                        "center_xyz_mm":(a*n+(low_u+high_u)/2.*u+[0.,0.,(low_z+high_z)/2.]).tolist(),
                        "shared_section_mm2":float(patch.volume()/.035)})
    clearance=union(relief)
    return option.first-clearance,option.second-clearance,patches


def export_candidates(out, gap=SPLIT_GAP, selection=None):
    out.mkdir(parents=True,exist_ok=True)
    check=read(OLD/"checks.json")
    source=OLD/check["cad"]["stl"]
    if digest(source)!=check["cad"]["stl_sha256"]:
        raise ValueError("The released v6 chassis hash differs from its receipt")
    frame=solid(tr.load_mesh(source))
    options=candidates(frame,read(WORK/"plane-search.json"))
    ordered=[]
    for axis in ("lr","fb"):
        group=[row for row in options if (abs(row.n[0])>.6)==(axis=="lr")]
        ordered.extend((axis,role,option) for role,option in zip(("balanced","alternate"),group[:2]))
    plain=next((row for row in options if row.angle_deg==10 and row.offset==25.),None)
    if plain:
        ordered.append(("lr","shaft-wing",plain))
    for side,variant,option in ordered:
        key=f"{side}-{variant}"
        if selection and key != selection:
            continue
        folder=out/key
        folder.mkdir(exist_ok=True)
        a,b,seam=seam_cut(option,gap)
        try:
            cad={name:write_solid(shape,folder/(name+".stl")) for name,shape in (("FrameA",a),("FrameB",b))}
        except ValueError as e:
            print(folder.name,str(e),flush=True)
            continue
        save(folder/"candidate.json",{"source":str(source),"source_sha256":digest(source),"normal":option.n.tolist(),
                  "angle_deg":option.angle_deg,"offset_mm":option.offset,"split_gap_mm":gap,
                  "seam":seam,"pieces":cad})
        print(folder.name,round(a.volume()),round(b.volume()),len(seam),flush=True)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=WORK/"splits")
    parser.add_argument("--gap",type=float,default=SPLIT_GAP)
    parser.add_argument("--selection")
    args=parser.parse_args()
    if not args.out.resolve().is_relative_to(HERE):
        parser.error("Split output must stay in chassis/v7")
    export_candidates(args.out,args.gap,args.selection)
