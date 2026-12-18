"""Re-read retained regions only where their source JPEG matches the new run."""
import gzip
from importlib.util import module_from_spec,spec_from_file_location
import json
from pathlib import Path
import sys
from zipfile import ZipFile


def public_reader(root):
    study=root.parent/'cavebots/touching-digits'
    sys.path.insert(0,str(study))
    spec=spec_from_file_location('previous_cave_observer',study/'check.py')
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    return study/'split',module


def review(root, turns, *, region_class=None):
    old,reader=public_reader(root)
    with gzip.open(old/'observations.jsonl.gz','rt') as f:
        reference={r['frame']:r for r in map(json.loads,f)}
    current=[]
    for r in turns:
        f=r['frame']
        row=dict(r,scene=r['cave_scene'],cadence=r['grid_frames'],regions={})
        prior=reference.get(f)
        if prior and prior['hash']==r['image_sha256']:
            row['regions']=prior['regions']
            if prior['tool']==r['tool'] and prior['params']==r['params'] and 'offer_pixels' in prior:
                row['offer_pixels']=prior['offer_pixels']
            if 'build_stone' in prior:
                row['build_stone']=prior['build_stone']
        current.append(row)
    direct_digs={r['dig_outcome']['click_frame'] for r in turns if r.get('dig_outcome',{}).get('outcome')=='excavated'}
    direct_builds={r['cave_build_spend']['frame'] for r in turns if 'cave_build_spend' in r}
    added=[]
    with ZipFile(old/'regions.zip') as archive:
        regions=(region_class or reader.Regions)(archive)
        for i,start in enumerate(current):
            click=start.get('dig_click')
            if not click or start['frame'] in direct_digs:continue
            point=','.join(map(str,click['point']))
            kind,stone=click['kind'],click['stone']
            prior=start['regions'].get(point)
            if prior:
                initial,votes=regions.tile(prior[0])
                stone=regions.stone(prior[1],corrected=True)
                if initial!=kind or votes.count(kind)<3 or stone is None:continue
            # The current recorder obtained the starting tile and balance from its
            # own JPEG when there is no byte-identical source for that frame.
            first=None
            for j in range(i+1,len(current)):
                row=current[j]
                if row['seconds']-start['seconds']>5.600001 or not reader.accepted(current[j-1],row):break
                patch=row['regions'].get(point)
                changed=False
                if patch:
                    after,votes=regions.tile(patch[0]);value=regions.stone(patch[1],corrected=True)
                    changed=value is not None and value>stone and after!=kind and votes.count(kind)<3
                if changed:
                    sample=dict(frame=row['frame'],stone=value,source=row['image_sha256'])
                    if first is not None:
                        added.append(dict(click=start['frame'],point=click['point'],starting_stone=stone,
                                          start_from_current_recorder=not bool(prior),pictures=[first,sample]))
                        break
                    first=sample
                else:first=None
                if row['tool']!='skip':break
        purchases=reader.purchases(current,regions,corrected=True)
    extra_builds=[a for a in purchases if a['frame'] not in direct_builds]
    return dict(recorder_digs=len(direct_digs),additional_digs=added,verified_digs=len(direct_digs)+len(added),
                recorder_buildings=len(direct_builds),additional_buildings=extra_builds,
                verified_buildings=len(direct_builds)+len(extra_builds),
                matching_reference_pictures=sum(r['frame'] in reference and r['image_sha256']==reference[r['frame']]['hash'] for r in turns))
