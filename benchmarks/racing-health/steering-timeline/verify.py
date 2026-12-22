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
    print('Reproduced every camera count, control comparison, score and short-race decision.')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    verify(cli.parse_args().root.resolve())
