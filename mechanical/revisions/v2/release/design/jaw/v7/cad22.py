"""Generate the two extended cranks and re-ended v6a rod in FreeCAD."""

from argparse import ArgumentParser
import json
import os
from pathlib import Path

import FreeCAD as App
import MeshPart
import Part
import numpy as np

from dimensions import (A, B, BASELINE, CLOSING, OLD_RADIUS, PARAMS, PIN_MM, ROOT, U, V, W,
                        initial_path, pin_centres, radial_at, save, sha, stroke_shift)
from design import CRANK_THICKNESS_MM, EYE_RADIUS_MM
from gen_cad import cylinder, flat_bar, merge, pin_bore, polygon, rod, subtract, vec


def taper(center, tip, first, last, flare=None, positive_half_width=None):
    side = np.cross(U,tip-center)
    side /= np.linalg.norm(side)
    points = np.vstack((center, tip))
    widths = np.array([first, last])
    if flare is not None:
        # Keep the section through the frame opening and widen the free span past it.
        stations = np.array([0., .55, .74, 1.])
        points = center + stations[:,None]*(tip-center)
        widths = np.array([first, first, flare, max(last, flare)])
    narrow_edge = widths[:,None]*side
    wide_edge = np.maximum(widths, positive_half_width)[:,None]*side if positive_half_width else narrow_edge
    footprint = np.vstack((points+wide_edge,(points-narrow_edge)[::-1]))
    lower = polygon(footprint-U*CRANK_THICKNESS_MM/2.)
    return Part.Face(lower).extrude(vec(U*CRANK_THICKNESS_MM))


def crank(center, radial, width, upper, flare=None, positive_half_width=None):
    shaft_radius = 5.3 if upper else 4.95
    root_w,tip_w = width/2.,min(width/2.,3.5)
    half = CRANK_THICKNESS_MM/2.
    tip = center+radial
    pieces = [cylinder(center,U,-half,half,shaft_radius),
              cylinder(tip,U,-half,half,EYE_RADIUS_MM),
              taper(center,tip,root_w,tip_w,None if flare is None else flare/2.,positive_half_width)]
    tools = [pin_bore(tip,-3.,3.)]
    if upper:
        for p in (A+6.*V,A-6.*W):
            pieces.extend((cylinder(p,U,-half,half,2.75),flat_bar(A,p,4.8,CRANK_THICKNESS_MM)))
            tools.append(cylinder(p,U,-3.,3.,1.15))
        tools.append(cylinder(center,U,-3.,3.,2.3))
    else:
        tools.append(pin_bore(center,-3.,3.,key=True))
    return subtract(merge(*pieces),*tools)


def fit_rod(recipe,radial):
    centerline = np.array(recipe['path_xyz_mm'], dtype=float)
    pins = pin_centres(radial)
    np.testing.assert_allclose(centerline[[0,-1]],pins,atol=1.e-8,rtol=0.)
    centerline[[0,-1]] = pins
    shape = rod(centerline,np.asarray(recipe['sections_mm']))
    reserve = recipe.get('right_seat_relief_mm')
    if reserve:
        seat = json.loads((ROOT.parent/'v5/seat-sizing.json').read_text(encoding='utf-8'))['R']
        center = np.asarray(seat['center_xyz_mm'])
        lo,hi = seat['axial_span_mm']
        sweeps = stroke_shift(radial,np.deg2rad(np.linspace(CLOSING,14.,10)))
        shape = subtract(shape,*(cylinder(center-shift,U,lo-reserve,hi+reserve,seat['rim_radius_mm']+reserve)
                                 for shift in sweeps))
    relief = recipe.get('frame_relief_yz_mm')
    if relief:
        profile = polygon([(-100.,y,z) for y,z in relief])
        shape = subtract(shape,Part.Face(profile).extrude(vec([220.,0.,0.])))
    for row in recipe.get('local_reliefs',[]):
        profile = polygon(row['xyz_mm'])
        shape = subtract(shape,Part.Face(profile).extrude(vec(row['extrude_xyz_mm'])))
    return shape


def valid(shape):
    return shape.isValid() and len(shape.Solids)==1 and shape.Volume>0.


def export(name,folder,shape):
    if not valid(shape):
        raise ValueError(f'{name}: {len(shape.Solids)} solids, valid={shape.isValid()}')
    step,stl = [folder/'parts'/f'{name}.{kind}' for kind in ('step','stl')]
    shape.exportStep(str(step))
    MeshPart.meshFromShape(Shape=shape,LinearDeflection=.021,AngularDeflection=.10,Relative=False).write(str(stl))
    reloaded=Part.read(str(step))
    assert valid(reloaded) and abs(reloaded.Volume-shape.Volume)<.01,name
    bounds=shape.BoundBox
    return {'stl':stl.relative_to(folder).as_posix(),'stl_sha256':sha(stl),
            'step':step.relative_to(folder).as_posix(),'step_sha256':sha(step),
            'volume_mm3':float(shape.Volume),
            'assembly_bounds_xyz_mm':[[bounds.XMin,bounds.YMin,bounds.ZMin],[bounds.XMax,bounds.YMax,bounds.ZMax]]}


def validate_axes(item, rel_path, desired):
    part = Part.read(str(item/rel_path))
    centers = []
    for face in part.Faces:
        cyl = face.Surface
        if isinstance(cyl,Part.Cylinder) and abs(cyl.Radius-PIN_MM/2.)<1.e-5 and abs(np.array(tuple(cyl.Axis))@U)>.99999:
            xyz = np.array(tuple(cyl.Center))
            centers.append(xyz-(xyz@U)*U)
    for xyz in desired:
        target=xyz-(xyz@U)*U
        assert any(np.linalg.norm(known-target)<1.e-5 for known in centers),rel_path


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--radius',type=float,required=True)
    parser.add_argument('--phase',type=float,default=0.)
    parser.add_argument('--width',type=float,default=5.4)
    parser.add_argument('--upper-width',type=float)
    parser.add_argument('--lower-flare-width',type=float)
    parser.add_argument('--lower-positive-half-width',type=float)
    parser.add_argument('--recipe',type=Path)
    parser.add_argument('--output',type=Path,default=ROOT)
    parser.add_argument('--cranks-only',action='store_true')
    opts=parser.parse_args()
    upper_width = opts.upper_width or opts.width
    if min(opts.width, upper_width)<2.0:
        parser.error('Printed crank web width must be at least 2.0 mm')
    folder=opts.output.resolve()
    if not folder.is_relative_to(ROOT):
        parser.error('Outputs must stay in jaw/v7')
    work=folder/'.work'
    work.mkdir(parents=True,exist_ok=True)
    (folder/'parts').mkdir(exist_ok=True)
    radial=radial_at(opts.radius,opts.phase)
    pins=pin_centres(radial)
    recipe=json.loads(opts.recipe.read_text(encoding='utf-8')) if opts.recipe else initial_path(radial)
    assert opts.radius>=OLD_RADIUS-.00001
    base=json.loads((BASELINE/'parts-manifest.json').read_text(encoding='utf-8'))
    parts={}
    items={'ID6UpperCrank':crank(A,radial,upper_width,True),
           'TMJLowerCrank':crank(B,radial,opts.width,False,opts.lower_flare_width,opts.lower_positive_half_width)}
    if not opts.cranks_only:
        items['JawBentPushrod']=fit_rod(recipe,radial)
    for name,spec in base['parts'].items():
        if name in items:
            solid=items[name]
            parts[name]=export(name,folder,solid)
            solid.exportBrep(str(work/f'{name}.brep'))
        elif name!='JawBentPushrod':
            files={k:Path(os.path.relpath((BASELINE/spec[k]).resolve(),folder)).as_posix() for k in ('stl','step')}
            parts[name]={**spec,**files}
    for part,pin in (('ID6UpperCrank',A+radial),('TMJLowerCrank',B+radial)):
        validate_axes(folder,parts[part]['step'],[pin])
    if not opts.cranks_only:
        validate_axes(folder,parts['JawBentPushrod']['step'],pins)
    interfaces={**base['interfaces'],'pushrod_pin_centers_mm':pins.tolist()}
    params={'revision':'22','radius_mm':opts.radius,'phase_from_v6_deg':opts.phase,'radial_xyz_mm':radial.tolist(),
            'ratio_input_to_output':1.,'crank_width_mm':opts.width,'interfaces':interfaces,'parts':parts,
            'upper_crank_width_mm':upper_width,'lower_crank_flare_width_mm':opts.lower_flare_width,
            'lower_crank_positive_half_width_mm':opts.lower_positive_half_width,
            'source_params_v4_sha256':sha(PARAMS),'source_v6a_manifest_sha256':sha(BASELINE/'parts-manifest.json'),
            'source_v6a_stl_sha256':sha(BASELINE/'JawBentPushrod.stl')}
    if not opts.cranks_only:
        save(folder/'route.json',recipe)
        (folder/'attachment-points.json').write_bytes((BASELINE/'attachment-points.json').read_bytes())
    save(folder/'parts-manifest.json',params)
    print('Radius',opts.radius,'phase',opts.phase,'CAD',list(items),flush=True)


if __name__=='__main__':
    main()
