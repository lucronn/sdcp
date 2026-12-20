"""Pack the organizer receipts together with the two pictures that identify each layout."""
import argparse
from hashlib import sha256
from itertools import takewhile
import json
from pathlib import Path
from runpy import run_path
import shutil
import sys


def first_floor_pair(turns, *, starting_frame=None, starting_walls=None):
    """Retain two adjacent first-floor deliveries when the initial wall picture was unsettled."""
    previous = None
    last_frame = starting_frame
    for row in turns:
        if row['seconds'] > 12:
            break
        cells = row.get('maze_tiles') or ''
        hud = row.get('hud') or {}
        if starting_frame is not None:
            if row['frame'] <= starting_frame:
                continue
            if row['frame'] != last_frame + row['grid_frames']:
                break
            last_frame = row['frame']
            if row.get('key') == 'r' or hud.get('floor', 1) != 1 or hud.get('battery') == 0:
                break
        eligible_food = hud.get('nutrients', 0) > 1 if starting_walls is not None else hud.get('nutrients') == 1
        if (len(cells) != 600 or cells.count('@') != 1 or cells.count('>') != 1
                or hud.get('floor') != 1 or not eligible_food):
            previous = None
            continue
        walls = ''.join('#' if tile == '#' else '.' for tile in cells)
        if starting_walls is not None and walls != starting_walls:
            previous = None
            continue
        if previous is not None:
            old, old_walls = previous
            if old_walls == walls and row['frame']-old['frame'] == old['grid_frames'] == row['grid_frames']:
                return dict(columns=30, rows=20, walls=walls, grid_frames=row['grid_frames'],
                            frames=[old['frame'],row['frame']], images=[old['image_sha256'],row['image_sha256']])
        previous = row, walls
    raise ValueError('No adjacent, settled first-floor deliveries in the first twelve seconds')


def first_pickup_pair(raw, turns, day):
    from maze_pixels import printed_date, read_picture
    for row in turns:
        if row.get('key') == 'r' or (row.get('hud') or {}).get('score', 0) > 0:
            break
        path = raw / 'opening' / f"{row['frame']:05}.jpg"
        try:
            cells, hud = read_picture(path)
        except (ValueError, AssertionError):
            continue
        if hud != dict(battery=50, nutrients=1, floor=1, score=0):
            continue
        if cells.count('@') != 1 or cells.count('>') != 1 or printed_date(path) != day:
            continue
        assert sha256(path.read_bytes()).hexdigest() == row['image_sha256']
        walls = ''.join('#' if cell == '#' else '.' for cell in cells)
        try:
            pair = first_floor_pair(turns, starting_frame=row['frame'], starting_walls=walls)
        except ValueError:
            continue
        pair['full_charge_opening'] = dict(frame=row['frame'], image=row['image_sha256'])
        return pair
    raise ValueError('No full-charge opening picture matches a settled first-floor pair after pickup')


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
                with (raw/'turns.jsonl').open() as log:
                    turns = list(takewhile(lambda row: row['seconds'] <= 12, map(json.loads, log)))
                try:
                    opening = first_floor_pair(turns)
                except ValueError:
                    opening = first_pickup_pair(raw, turns, receipt['date'])
                    extra.append(f"opening/{opening['full_charge_opening']['frame']:05}.jpg")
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
