from pathlib import Path
from hashlib import sha256
import json
import os
import platform
import subprocess
import sys
import tarfile
from rebuild import build
from board_profile import measure
from diagnose_openings import diagnose
from check_glyphs import measure as glyphs

root=Path(__file__).resolve().parent
old=Path.home()/'font-study'
def write(name, obj):
    (root/name).write_text(json.dumps(obj,indent=2)+'\n')
def main():
    for name in ['sdk','fixture','original-boards.tar.gz','official']:
        (root/name).symlink_to(old/name)
    (root/'development').symlink_to(old/'live')
    empty=root/'empty';(empty/'fonts').mkdir(parents=True)
    ids=json.loads((root/'frozen.json').read_bytes())
    assert sha256((old/'practice-source.tar.gz').read_bytes()).hexdigest()==ids['parent_source']
    assert sha256((root/'practice-source.tar.gz').read_bytes()).hexdigest()==ids['source']
    for role,archive in [('parent',old/'practice-source.tar.gz'),('candidate',root/'practice-source.tar.gz')]:
        build(archive,root/role,root/(role+'.ipynb'),ids[role])
    linux=platform.freedesktop_os_release()
    write('system.json',dict(os=linux['PRETTY_NAME'],arch=platform.machine(),kernel=platform.release(),python=platform.python_version()))
    write('glyphs.json',glyphs(root,Path('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf')))
    write('development-openings.json',diagnose(root))
    # Begin with the registered live games. Each original is retained if it misses.
    subprocess.run([sys.executable,root/'live_digits.py',root],cwd=root,check=True)
    boards=measure(root,root/'parent.ipynb',root/'candidate.ipynb')
    write('boards.json',boards)
    suites={}
    for role in ('parent','candidate'):
        for profile in ('ordinary','minimal'):
            env=dict(os.environ,PYTHONPATH=str(root/'sdk'))
            if profile=='minimal':
                env.update(XDG_DATA_DIRS=str(empty),XDG_DATA_HOME=str(empty))
            name=f'suite-{role}-{profile}.txt'
            with (root/name).open('x') as log:
                proc=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests'],cwd=root/role,env=env,stdout=log,stderr=subprocess.STDOUT)
            suites[role+'-'+profile]=dict(exit_code=proc.returncode,log=name)
    write('suites.json',suites)
    bundle=root/'debian-originals.tar.gz'
    with tarfile.open(bundle,'x:gz',compresslevel=3) as arc:
        for name in ['system.json','glyphs.json','development-openings.json','live','boards.json','suites.json',*(r['log'] for r in suites.values())]:
            arc.add(root/name,arcname=name)
    (root/'debian-originals.sha256').write_text(sha256(bundle.read_bytes()).hexdigest()+'  '+bundle.name+'\n')

if __name__=='__main__':
    main()
