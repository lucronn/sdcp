"""Rebuild both notebooks, time the recorded games and play the March pair on the same host."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from urllib.request import urlopen
import shutil

HERE = Path(__file__).resolve().parent
PUZZLE = HERE.parent
BENCH = PUZZLE.parent
sys.path.insert(0, str(PUZZLE/'contest'))
from play_pair import acquire, fetch, read, stage, stage_puzzle, REVISION, verified
sys.path.insert(0, str(BENCH/'racing-health/visible-lookahead'))
from race_archives import unpack_archive
from benchmark import measure, save


def host(root):
    root.mkdir()
    stage(root/'organizer',notebook_release=read(PUZZLE/'release.json'))
    kit = root/'organizer/kit'
    release, book = acquire(root, 'steering')
    cell, = [c for c in read(book)['cells'] if c['id']=='native-helpers']
    subprocess.run([sys.executable,'-c',''.join(cell['source'])+'\nassert len(results)==6 and all(results.values())'],cwd=release,check=True)
    parent = read(HERE/'release.json')
    source = root/'parent.tar.gz'
    source.write_bytes(verified(fetch(parent['source_url']),parent['source'],'steering notebook source'))
    build = root/'trial'
    subprocess.run([sys.executable,BENCH/'racing-health/racing-side-clearance/release_package.py',source,kit,build,
                    '--study',HERE,'--patch','player.patch','--tests','test_hexagon_dispatch.py'],check=True)
    assert read(build/'package.json') == read(HERE/'package.json')
    archive = read(PUZZLE/'archives.json')['assets']['cameras']
    compressed = root/'cameras.tar.zst'
    with urlopen(archive['url'],timeout=90) as src, compressed.open('wb') as dest:
        shutil.copyfileobj(src,dest)
    recordings = root/'cameras'
    unpack_archive(archive,compressed,recordings)
    evidence = root/'evidence'
    evidence.mkdir()
    save(evidence/'cpu.json',measure(recordings,release,build/'installed',kit))
    (evidence/'package.json').write_bytes((build/'package.json').read_bytes())
    game = root/'hextris.tar.gz'
    game.write_bytes(fetch('https://codeload.github.com/Hextris/hextris/tar.gz/'+REVISION))
    staged = root/'puzzle-kit'
    stage_puzzle(game,kit,staged)
    seed = read(PUZZLE/'turns/courses.json')['march']
    for role,player,notebook in (('release',release,book),('trial',build/'installed',build/'sdcp-contest.ipynb')):
        assert sha256(notebook.read_bytes()).hexdigest() == read(HERE/'builds.json')[role]['notebook']
        subprocess.run([sys.executable,BENCH/'unfamiliar-paddle/play.py',player,staged,notebook,evidence/role,'rotation',
                        '--minutes','0.5','--day',seed['day'],'--seed-salt',seed['salt'],'--profile-decisions'],check=True)


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('directory',type=Path)
    host(cli.parse_args().directory.resolve())
