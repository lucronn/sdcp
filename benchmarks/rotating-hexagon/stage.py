"""Stage the public Hextris game beside unchanged organizer code for anonymous offline play."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import runpy
import tarfile

HERE = Path(__file__).resolve().parent
REVISION = '3f4847dc8fd7dab3d1c87e6324b9159d92fbd396'
ARCHIVE = '38539c391cd97b1d90177c81b55a6194fd00e1b930bb21951d39b4902a4377ef'
POLICY = ("<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'self' data: blob:; "
          "script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; frame-src 'none'\">")
FILES = {'index.html','README.md','LICENSE.md','favicon.ico','manifest.webmanifest','a.js'}


def stage(archive, kit, output):
    if sha256(archive.read_bytes()).hexdigest() != ARCHIVE:
        raise ValueError('Unexpected game archive')
    copy = runpy.run_path(str(HERE.parent/'moving-lanes/stage.py'))['copy_organizer']
    copy(kit, output)
    assets = output / 'assets' / 'rotation'
    with tarfile.open(archive) as pack:
        for member in pack.getmembers():
            if not member.isfile():
                continue
            rel = Path(member.name).relative_to('hextris-'+REVISION)
            if rel.is_absolute() or '..' in rel.parts:
                raise ValueError(member.name)
            if rel.as_posix() not in FILES and rel.parts[0] not in ('images','js','style','vendor'):
                continue
            data = pack.extractfile(member).read()
            if rel.as_posix() == 'index.html':
                assert data.count(b'<head>') == 1
                data = data.replace(b'<head>', ('<head>\n'+POLICY).encode(), 1)
            path = assets / rel
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(data)
    entry = dict(entry='rotation/index.html', title='Unfamiliar game', genre='puzzle', published=False,
                 description='Rotate the central hexagon to connect three or more blocks of the same color.',
                 controls='Use the left and right arrow keys to rotate. Click or tap to start.')
    registry = dict(default_minutes=.5, default_viewport=[800,700], games={'rotation':entry})
    (output/'games.json').write_text(json.dumps(registry,indent=2)+'\n')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    for name in ('archive','kit','output'):
        cli.add_argument(name,type=Path)
    args=cli.parse_args()
    stage(args.archive,args.kit,args.output)
