"""Cut only the hidden rear recess needed by the original yaw pins and cradle journals."""

from math import ceil, cos, pi, radians, sin

import Part

from cad_layout import HERE, Z, length, minus, mix
from gen_cad import RING_R, box, stepped, vec


def convex_outline(points):
    def orient(a,b,c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

    def half(sorted_points):
        hull=[]
        for p in sorted_points:
            while len(hull)>1 and orient(hull[-2],hull[-1],p)<1.e-9:
                hull.pop()
            hull.append(p)
        return hull

    ordered=sorted(set(points))
    return half(ordered)[:-1]+half(reversed(ordered))[:-1]


def swept_prism(eye,start,end,r):
    x0,y0,_=eye
    outline_pts=[]
    for phase in range(-18,19,3):
        a=radians(phase)
        for x,y,_ in (start,end):
            dx,dy=x-x0,y-y0
            cx=x0+dx*cos(a)-dy*sin(a)
            cy=y0+dx*sin(a)+dy*cos(a)
            for i in range(16):
                t=2.*pi*i/16.
                rr=r/cos(pi/16.)
                outline_pts.append((cx+rr*cos(t),cy+rr*sin(t)))
    z0=min(start[2],end[2])-r
    z1=max(start[2],end[2])+r
    vertices=[vec((x,y,z0)) for x,y in convex_outline(outline_pts)]
    return Part.Face(Part.makePolygon(vertices+vertices[:1])).extrude(vec((0.,0.,z1-z0)))


def clear_yaw_journal(globe,eye,recipe):
    if not recipe.get('reuse_stock_pin'):
        return globe
    radius=recipe['body_radius_mm']+.38
    proximal=stepped(eye,Z,8.65,14.00,RING_R+.38)
    rear=box((36.,27.,36.),(eye[0]-18.,eye[1]-.72,eye[2]-18.))
    guard=Part.makeSphere(16.16,vec(eye)).common(rear)
    cutters=[proximal]
    route=recipe['primary']
    for first,last in zip(route[:-1],route[1:],strict=True):
        n=max(1,ceil(length(minus(first,last))/2.15))
        for i in range(n):
            a,b=mix(first,last,i/n),mix(first,last,(i+1)/n)
            if min(length(minus(p,eye)) for p in (a,b))>18.9:
                continue
            zone=swept_prism(eye,a,b,radius).common(guard)
            if zone.Volume>1.e-6:
                cutters.append(zone)
    return globe.cut(cutters).removeSplitter()
