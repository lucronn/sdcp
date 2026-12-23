"""Run an original organizer pair with the exact published puzzle and racing notebooks."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
PUZZLE = HERE.parent
BENCH = PUZZLE.parent
sys.path.insert(0, str(PUZZLE))
from stage import REVISION, stage as stage_puzzle
sys.path.insert(0, str(BENCH / 'submission-output/public-roster/hosted-linux'))
from prepare import fetch, stage, verified


def read(path):
    return json.loads(path.read_bytes())


def acquire(root, role):
    if role == 'release':
        return root / 'organizer/source', root / 'organizer/sdcp-contest.ipynb'
    assets = read(PUZZLE / 'archives.json')['assets']
    source = root / role
    archive = assets[role + '-source']
    data = verified(fetch(archive['url']), archive['sha256'], role + ' source')
    with tarfile.open(fileobj=BytesIO(data)) as bundle:
        bundle.extractall(source, filter='data')
    notebook = root / (role + '.ipynb')
    subprocess.run([sys.executable, 'build_submission.py', notebook], cwd=source, check=True)
    book = assets[role + '-notebook']
    assert notebook.read_bytes() == verified(fetch(book['url']), book['sha256'], role + ' notebook')
    return source, notebook


def has_full_clock(folder, seconds):
    official, = read(folder / 'gga_run_details.json')['per_game_results']
    frames = {round(t * 20) for packet in read(folder / 'pictures.json') for t, _ in packet['recent']}
    expected = seconds * 20
    turns = [json.loads(line)['frame'] for line in (folder / 'turns.jsonl').read_bytes().splitlines()]
    return (official['elapsed_s'] == seconds and official['picture_stats']['drawn'] == expected
            and turns == list(range(4, expected, 4)) and frames == set(range(1, expected - 3)))


def play(root, name):
    course = read(HERE / 'courses.json')[name]
    root.mkdir()
    evidence = root / 'evidence'
    evidence.mkdir()
    package = root / 'organizer'
    stage(package, notebook_release=read(PUZZLE / 'release.json'))
    kit = package / 'kit'
    published = course['game'] != 'rotation'
    if not published:
        archive = root / 'hextris.tar.gz'
        archive.write_bytes(fetch('https://codeload.github.com/Hextris/hextris/tar.gz/' + REVISION))
        kit = root / 'puzzle-kit'
        stage_puzzle(archive, package / 'kit', kit)
    players = {role: acquire(root, role) for role in course['order']}
    host = dict(os=platform.system(), arch=platform.machine(), job=os.environ.get('GITHUB_RUN_ID'),
                course=name, stage=read(package / 'stage.json'),
                participants={r: sha256(book.read_bytes()).hexdigest() for r, (_,book) in players.items()})
    (evidence / 'host.json').write_text(json.dumps(host, indent=2) + '\n')
    for attempt in ('first', 'repeat'):
        folder = evidence / attempt
        folder.mkdir()
        for role, (source, notebook) in players.items():
            command = [sys.executable, BENCH / 'unfamiliar-paddle/play.py', source, kit, notebook, folder / role,
                       course['game'], '--minutes', str(course['seconds']/60), '--day', course['day'],
                       '--seed-salt', course['salt']]
            if published:
                command.extend(['--published', '--profile-decisions'])
            subprocess.run(command, check=True)
        if all(has_full_clock(folder / role, course['seconds']) for role in players):
            break


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('directory', type=Path)
    cli.add_argument('course', choices=read(HERE / 'courses.json'))
    args = cli.parse_args()
    play(args.directory.resolve(), args.course)
