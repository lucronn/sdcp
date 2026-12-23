"""Rebuild both entrants and recover the published scorecards, actions and pictured rotations."""
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen

from records import HERE, read

BENCH=HERE.parent
sys.path.insert(0,str(BENCH/'racing-health/visible-lookahead'))
from race_archives import unpack_archive


def download(url,path,digest):
    with urlopen(url,timeout=90) as src,path.open('wb') as dest:
        shutil.copyfileobj(src,dest)
    with path.open('rb') as stream:
        assert file_digest(stream,'sha256').hexdigest()==digest


def verify(root):
    root.mkdir()
    source = read(HERE/'release.json')
    inputs = read(HERE/'archives.json')
    prepare = BENCH/'submission-output/public-roster/hosted-linux/prepare.py'
    toolkit = root/'organizer'
    subprocess.run([sys.executable,prepare,toolkit,'--release-file',HERE/'release.json'],check=True)
    parent = root/'parent.tar.gz'
    download('https://github.com/lucronn/sdcp/releases/download/'+source['release']+'/practice-source.tar.gz',parent,source['source'])
    players = {'release': toolkit/'source'}
    for role,study,test in (('start',HERE,'test_play_symbol.py'),('steering',HERE/'turns','test_color_hexagon.py')):
        dest = root/role
        subprocess.run([sys.executable,BENCH/'racing-health/racing-side-clearance/release_package.py',
                        parent,toolkit/'kit',dest,'--study',study,'--patch','player.patch','--tests',test],check=True)
        package = read(dest/'package.json')
        assert package == read(study/'package.json')
        for asset,field in (('notebook','notebook'),('source','source')):
            published=inputs['assets'][role+'-'+asset]
            assert published['sha256']==package[field]
            download(published['url'],root/(role+'-'+asset),published['sha256'])
        players[role]=dest/'installed'
    for kind in ('cameras','ubuntu'):
        entry=inputs['assets'][kind]
        file=root/(kind+'.tar.zst')
        download(entry['url'],file,entry['sha256'])
        unpack_archive(entry,file,root/kind)
    inventory=read(root/'cameras/index.json')
    for rel,digest in inventory['files'].items():
        parts=Path(rel).parts
        if parts[0]!='linux':
            continue
        original=root/'ubuntu/cameras'
        original=original/'host.json' if len(parts)==2 else original/(parts[1]+'-'+parts[2])/parts[3]
        with original.open('rb') as stream:
            assert file_digest(stream,'sha256').hexdigest()==digest
    for original in (root/'ubuntu/cameras').glob('*/pictures/*.jpg'):
        with original.open('rb') as stream:
            assert file_digest(stream,'sha256').hexdigest()==original.stem
        assert (root/'cameras/pictures'/original.name).is_file()
    subprocess.run([sys.executable,HERE/'records.py',root/'cameras','--check'],check=True)
    for role,player in players.items():
        subprocess.run([sys.executable,HERE/'replay_decisions.py',root/'cameras',player,role,'--kit',toolkit/'kit','--check'],check=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('directory',type=Path)
    verify(cli.parse_args().directory.resolve())
