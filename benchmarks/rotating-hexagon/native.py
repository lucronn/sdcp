"""Build the two registered contestants and play one rotating puzzle pair on the native host."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import runpy
import shutil
import subprocess
import sys
from urllib.request import urlopen

from stage import REVISION, stage

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent


def read(path):
    return json.loads(path.read_bytes())


def play(root, course):
    root.mkdir()
    toolkit = root/'organizer'
    pins = read(HERE/'release.json')
    prepare = runpy.run_path(str(BENCH/'submission-output/public-roster/hosted-linux/prepare.py'))['stage']
    prepare(toolkit, notebook_release=pins)
    archive = root/'game.tar.gz'
    with urlopen('https://codeload.github.com/Hextris/hextris/tar.gz/'+REVISION,timeout=45) as response, archive.open('wb') as out:
        shutil.copyfileobj(response,out)
    kit = root/'kit'
    stage(archive,toolkit/'kit',kit)
    seed = read(HERE/'turns/courses.json')[course]
    cameras = root/'cameras'
    cameras.mkdir()
    for role, study in (('start',HERE),('steering',HERE/'turns')):
        source = root/role
        shutil.copytree(toolkit/'source',source)
        subprocess.run(['patch','-p1','-i',study/'player.patch'],cwd=source,check=True)
        book = root/(role+'.ipynb')
        subprocess.run([sys.executable,'build_submission.py',book],cwd=source,check=True)
        ids = read(study/'builds.json')['trial']
        assert sha256(book.read_bytes()).hexdigest() == ids['notebook']
        assert sha256((source/'agent.py').read_bytes()).hexdigest() == ids['agent']
        subprocess.run([sys.executable,BENCH/'unfamiliar-paddle/play.py',source,kit,book,cameras/(course+'-'+role),
                        'rotation','--minutes','0.5','--day',seed['day'],'--seed-salt',seed['salt']],check=True)
    host = dict(os=platform.system(),arch=platform.machine(),course=course,source=REVISION,stage=read(toolkit/'stage.json'))
    (cameras/'host.json').write_text(json.dumps(host,indent=2)+'\n')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output',type=Path)
    cli.add_argument('course',choices=read(HERE/'turns/courses.json'))
    args = cli.parse_args()
    play(args.output.resolve(),args.course)
