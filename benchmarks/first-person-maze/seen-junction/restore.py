"""Reproduce a pair's scores and shared camera history from its published archives."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import subprocess

from measure import HERE, pair, read


def restore(cache, name, reader):
    record = read(HERE/'games.json')[name]
    key = record['course']
    cache.mkdir(parents=True,exist_ok=True)
    fetch = runpy.run_path(str(HERE.parents[1]/'flight-closing/verify.py'))['fetch']
    with TemporaryDirectory(dir=cache) as tmp:
        games=[]
        for prefix,label in [('control_','baseline'), ('','trial')]:
            file=fetch(cache,record[prefix+'tag'],record[prefix+'archive'],record[prefix+'sha256'])
            if file.stat().st_size != record[prefix+'bytes']:
                raise ValueError('Downloaded archive size differs')
            scratch=Path(tmp)/label
            scratch.mkdir()
            subprocess.run(['tar','-xf',file,'-C',scratch,'cameras/'+key,'cameras/'+key+'-route.json'],check=True)
            games.append(scratch/'cameras'/key)
        actual = pair(*games,reader)
    expected = {k:record[k] for k in actual}
    for who in ('baseline','trial'):
        # Independently read the finish and both clocks. Only prompt spacing varies by OCR engine.
        expected[who]['card'].pop('printed_lines')
        actual[who]['card'].pop('printed_lines')
    # The native control pair is a Python tuple and is stored as a JSON array.
    if json.loads(json.dumps(actual, allow_nan=False)) != expected:
        raise ValueError('The original scores, camera, controls or route differ')
    return {who:{'decisions':actual[who]['accepted'],'finish':actual[who]['card'].get('printed_time')}
            for who in ('baseline','trial')}


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('cache',type=Path)
    cli.add_argument('course')
    cli.add_argument('--reader',type=Path,default=HERE.parent/'passage-closures/read_card_tesseract.py')
    a=cli.parse_args()
    print(json.dumps(restore(a.cache.resolve(),a.course,a.reader.resolve()),indent=2))
