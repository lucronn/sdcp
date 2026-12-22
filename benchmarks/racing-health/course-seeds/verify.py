"""Rebuild the released practice package and remeasure both public camera archives."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys
import tarfile

from capture import DOWNLOAD, UPDATED, digest, fetch, prepare, verified
from measure import measure, read
from practice_racing_course import ENTRY, SCRIPT, racing_course
from stock_openings import check
from readbacks import compare

HERE=Path(__file__).resolve().parent


def unpack(url, expected, folder):
    archive=folder.with_suffix('.tar.zst')
    archive.write_bytes(verified(fetch(url),expected,archive.name))
    # Use the standard tarfile data filter even when zstd is an external decoder.
    with subprocess.Popen(['zstd','-dq','-c',archive],stdout=subprocess.PIPE) as decoder:
        with tarfile.open(fileobj=decoder.stdout,mode='r|') as tar:
            tar.extractall(folder,filter='data')
        while decoder.stdout.read(65536):
            pass
        assert decoder.wait()==0


def verify(root):
    pins=prepare(root,sparse=True)
    final_source=verified(fetch(DOWNLOAD+'distinct-racing-layouts/practice-source.tar.gz'),UPDATED,'published practice')
    assert final_source==(root/'practice-source.tar.gz').read_bytes()
    new=read(HERE/'archive.json')
    previous=read(HERE.parent/'scoring-width/archive.json')
    unpack(new['url'],new['sha256'],root/'races')
    unpack(previous['url'],previous['sha256'],root/'earlier')
    unpack(new['repeat_url'],new['repeat_sha256'],root/'repeat')
    assert check(root/'earlier')==read(HERE/'previous-stock.json')
    sys.path.insert(0,str(root/'source'))
    from practice_references import saved_report
    sys.path.insert(0,str(root/'kit'))
    from gga import scoring
    results=measure(root/'races')
    assert results==read(HERE/'results.json')
    assert compare(root/'races',root/'repeat')==read(HERE/'readbacks.json')
    kit=root/'kit'
    registry=read(kit/'games.json')['games']
    for name,game in results['races'].items():
        record=read(root/'races'/name/'practice.json')
        assert saved_report(record,registry,scoring)==record['practice_reference']
        course=game['course']
        if course is not None:
            with racing_course(kit,'off_line',course['seed']) as (temporary,metadata):
                assert metadata==course and digest(temporary/'assets'/ENTRY.parent/SCRIPT)==course['stock_script_sha256']
                derived=temporary/'assets'/Path(course['entry']).parent/SCRIPT
                assert digest(derived)==course['practice_script_sha256']
            assert not temporary.exists()
    for n in (0,2**32-1):
        with racing_course(kit,'all',n) as (_,metadata):
            assert metadata['seed']==n
    assert all(digest(kit/name)==expected for name,expected in pins['files'].items())
    print(json.dumps(results,indent=2))


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    verify(p.parse_args().root.resolve())
