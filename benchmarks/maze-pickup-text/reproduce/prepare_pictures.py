"""Retain original unmodified JPEGs around corrections, score peaks and the original regression."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
import shutil
import sys


def packed(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def prepare(work, old, public, names=('march-selected', 'march-trial', 'june-selected', 'june-trial')):
    pictures = public / 'pictures'
    pictures.mkdir(exist_ok=True)
    previous = public.parent / 'maze-adjacent-batteries'
    def retain(row, folder):
        name = row['image_sha256'] + '.jpg'
        src = folder / name
        data = src.read_bytes()
        assert sha256(data).hexdigest() == row['image_sha256']
        if not (previous/'pictures'/name).is_file() and not (pictures/name).is_file():
            (pictures/name).write_bytes(data)
    for name in names:
        path = work / (name+'.json.gz')
        dest = public / path.name
        shutil.copyfile(path, dest)
        run = packed(path)
        rows = {r['frame']:r for r in run['turns']}
        chosen = {run['receipt']['practice_score']['picture']['frame']}
        for a,b in zip(run['turns'],run['turns'][1:]):
            if a['eligible'] and b['eligible'] and a['hud']['floor']!=b['hud']['floor']:
                chosen.update((a['frame'],b['frame']))
                break
        for row in rows.values():
            for c in row['corrections']:
                g = row['grid_frames']
                chosen.update(f for f in range(c['reference_frame']-4*g,row['frame']+3*g,g) if f in rows)
        for f in chosen:
            retain(rows[f],work/name/'pictures')
    for name,first,last in [('march-selected',1276,1296),('march-trial',1216,1232)]:
        for row in packed(previous/(name+'.json.gz'))['decisions']:
            if first <= row['frame'] <= last:
                retain(row,old/name/'pickup-pictures')


if __name__ == '__main__':
    prepare(*map(Path,sys.argv[1:]))
