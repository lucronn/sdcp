"""Rebuild and time both frozen players, then play the registered fresh Hextris board."""
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen

from replay import HERE, read, save, measure, pixels
PUZZLE = HERE.parent
BENCH = PUZZLE.parent
sys.path.insert(0, str(PUZZLE / 'contest'))
from play_pair import acquire, fetch, has_full_clock, stage, stage_puzzle, REVISION, verified
sys.path.insert(0, str(BENCH / 'racing-health/visible-lookahead'))
from race_archives import unpack_archive


def host(root):
    root.mkdir()
    stage(root / 'organizer', notebook_release=read(PUZZLE / 'release.json'))
    kit = root / 'organizer/kit'
    release, book = acquire(root, 'steering')
    cell, = [c for c in read(book)['cells'] if c['id'] == 'native-helpers']
    subprocess.run([sys.executable, '-c', ''.join(cell['source']) +
                    '\nassert len(results) == 6 and all(results.values())'], cwd=release, check=True)
    parent = read(HERE / 'release.json')
    source = root / 'parent.tar.gz'
    source.write_bytes(verified(fetch(parent['source_url']), parent['source'], 'source archive'))
    build = root / 'trial'
    subprocess.run([sys.executable, BENCH / 'racing-health/racing-side-clearance/release_package.py',
                    source, kit, build, '--study', HERE, '--patch', 'player.patch',
                    '--tests', 'test_puzzle_thumbnail.py'], check=True)
    assert read(build / 'package.json') == read(HERE / 'package.json')
    archive = read(PUZZLE / 'archives.json')['assets']['cameras']
    compressed = root / 'cameras.tar.zst'
    with urlopen(archive['url'], timeout=90) as src, compressed.open('wb') as dest:
        shutil.copyfileobj(src, dest)
    recordings = root / 'cameras'
    unpack_archive(archive, compressed, recordings)
    evidence = root / 'evidence'
    evidence.mkdir()
    save(evidence / 'pixels.json', pixels(recordings, release, build / 'installed', kit))
    # The timing harness pins only its own process and its two children.
    subprocess.run([sys.executable, HERE / 'replay.py', 'measure', recordings, release,
                    build / 'installed', kit, evidence / 'cpu.json'], check=True)
    shutil.copyfile(build / 'package.json', evidence / 'package.json')
    game = root / 'hextris.tar.gz'
    game.write_bytes(fetch('https://codeload.github.com/Hextris/hextris/tar.gz/' + REVISION))
    staged = root / 'puzzle-kit'
    stage_puzzle(game, kit, staged)
    course = read(HERE / 'course.json')
    players = {'release': (release, book), 'trial': (build / 'installed', build / 'sdcp-contest.ipynb')}
    for role in course['order']:
        player, notebook = players[role]
        assert verified(notebook.read_bytes(), read(HERE / 'builds.json')[role]['notebook'], role)
        subprocess.run([sys.executable, BENCH / 'unfamiliar-paddle/play.py', player, staged, notebook,
                        evidence / role, course['game'], '--minutes', str(course['seconds'] / 60),
                        '--day', course['day'], '--seed-salt', course['salt'], '--profile-decisions'], check=True)
    for role in players:
        assert has_full_clock(evidence / role, course['seconds']), role


if __name__ == '__main__':
    host(Path(sys.argv[1]).resolve())
