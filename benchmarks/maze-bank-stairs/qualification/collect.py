"""Pack the organizer receipts together with the two pictures that identify each layout."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
import sys


def first_floor_pair(turns):
    """Retain two adjacent first-floor deliveries when the initial wall picture was unsettled."""
    previous = None
    for row in turns:
        if row['seconds'] > 12:
            break
        cells = row.get('maze_tiles') or ''
        hud = row.get('hud') or {}
        if (len(cells) != 600 or cells.count('@') != 1 or cells.count('>') != 1
                or hud.get('floor') != 1 or hud.get('nutrients') != 1):
            previous = None
            continue
        walls = ''.join('#' if tile == '#' else '.' for tile in cells)
        if previous is not None:
            old, old_walls = previous
            if old_walls == walls and row['frame']-old['frame'] == old['grid_frames'] == row['grid_frames']:
                return dict(columns=30, rows=20, walls=walls, grid_frames=row['grid_frames'],
                            frames=[old['frame'],row['frame']], images=[old['image_sha256'],row['image_sha256']])
        previous = row, walls
    raise ValueError('No adjacent, settled first-floor deliveries in the first twelve seconds')


def collect(study, target, packer, slots):
    pack = run_path(str(packer))['pack']
    target.mkdir(parents=True,exist_ok=True)
    for slot in slots:
        raw = study / slot
        job = raw.with_name(slot+'.job.json')
        receipt = json.loads(job.read_bytes())
        practice = json.loads((raw/'practice.json').read_bytes())
        assert receipt['slot'] == slot and receipt['notebook'] == practice['notebook_sha256']
        extra = []
        if 'episodes' not in practice:
            opening = practice['opening_layout']
            if opening is None:
                sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'maze-exits'))
                from maze_pixels import printed_date
                with (raw/'turns.jsonl').open() as turns:
                    opening = first_floor_pair(map(json.loads,turns))
                day, = {printed_date(raw/'opening'/f'{f:05}.jpg') for f in opening['frames']}
                opening['pictured_date'] = day
                witness = raw/'early-floor.json'
                encoded = json.dumps(opening,indent=2)+'\n'
                if witness.exists():
                    assert witness.read_text() == encoded
                else:
                    witness.write_text(encoded)
                extra.append(witness.name)
            assert opening['pictured_date'] == receipt['date']
            for frame,digest in zip(opening['frames'],opening['images'],strict=True):
                name = f'opening/{frame:05}.jpg'
                assert sha256((raw/name).read_bytes()).hexdigest() == digest
                extra.append(name)
        archive = target / (slot+'.tar.xz')
        if archive.exists():
            raise FileExistsError(archive)
        temporary = archive.with_suffix('.partial')
        try:
            pack(raw,temporary,timings=slot=='profiled',extra_files=extra)
            temporary.rename(archive)
        finally:
            temporary.unlink(missing_ok=True)
        shutil.copy2(job,target/job.name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('study','target','packer'):
        parser.add_argument(name,type=Path)
    parser.add_argument('slots',nargs='+')
    args=parser.parse_args()
    collect(args.study,args.target,args.packer,args.slots)
