"""Rebuild the two notebooks and reproduce the report from the published original races."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess
import tarfile

from mac_check import local_result
from measure import measure
from run import HERE, fetch, prepare, read, verified


def unpack(entry, directory):
    archive = directory.with_suffix('.tar.zst')
    archive.write_bytes(verified(fetch(entry['url']),entry['sha256'],archive.name))
    assert archive.stat().st_size == entry['bytes']
    with subprocess.Popen(['zstd','-dq','-c',archive],stdout=subprocess.PIPE) as decoder:
        with tarfile.open(fileobj=decoder.stdout,mode='r|') as tar:
            tar.extractall(directory,filter='data')
        while decoder.stdout.read(65536):
            pass
        if decoder.wait():
            raise ValueError('Incomplete race archive')


def verify(root):
    root.mkdir(parents=True)
    sources=root/'sources'
    prepare(sources)
    archive=read(HERE/'archive.json')
    races=root/'eight-races'
    unpack(archive['short'],races)
    assert measure(races,sources)==read(HERE/'results.json')
    mac=root/'mac'
    unpack(archive['mac'],mac)
    assert local_result(mac,sources)==read(HERE/'mac-result.json')
    from score_wider import wider_result
    longer=root/'wider-races'
    unpack(archive['long'],longer)
    qualification=wider_result(longer,sources)
    assert qualification==read(HERE/'wider-results.json')
    decision=read(HERE/'selection.json')
    builds=read(HERE/'builds.json')
    chosen='trial' if qualification['promote'] else 'release'
    assert decision['selected']==builds[chosen]['notebook']
    assert decision['promoted']==qualification['promote']
    from package_driver import package
    selected_book=verified(fetch(archive['notebook']['url']),archive['notebook']['sha256'],'driver')
    assert selected_book==(sources/'trial.ipynb').read_bytes()
    rebuilt=root/'practice-source.tar.gz'
    package(sources/'practice.tar.gz',rebuilt)
    assert rebuilt.read_bytes()==verified(fetch(archive['practice']['url']),archive['practice']['sha256'],'practice')
    assert archive['practice']['sha256']==decision['practice_source']
    print('Reproduced both race comparisons, stock outcomes and the selected notebook.')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    verify(cli.parse_args().root.resolve())
