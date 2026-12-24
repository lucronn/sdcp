"""Archive a practice camera in time order and check every restored member."""
import argparse
from hashlib import file_digest, sha256
from io import BytesIO
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import tarfile
import tempfile
from time import monotonic


def members(game):
    rows = json.loads((game / 'pictures.json').read_bytes())
    ordered = {}
    for row in rows:
        for _, key in row['recent']:
            ordered[key] = None
        ordered[row['image']] = None
    stored = {p.name for p in (game / 'pictures').iterdir()}
    if {key + '.jpg' for key in ordered} != stored:
        raise ValueError('Camera manifest and captured files differ')
    for child in sorted(game.iterdir()):
        if child.name not in ('pictures', 'notebook', 'opening'):
            for p in sorted(child.rglob('*')) if child.is_dir() else [child]:
                if p.is_file():
                    yield p
    for key in ordered:
        yield game / 'pictures' / (key + '.jpg')


def jpegtran(data, *options):
    result = subprocess.run(['jpegtran', '-copy', 'all', *options], input=data,
                            capture_output=True)
    return result.stdout if result.returncode == 0 else None


def read_archive(archive_path, destination=None, recode=jpegtran):
    restored = {}
    camera = None
    listed = None
    pictures = set()
    with subprocess.Popen(['zstd','-qdc',archive_path], stdout=subprocess.PIPE) as zstd:
        with tarfile.open(fileobj=zstd.stdout, mode='r|') as archive:
            for member in archive:
                path = PurePosixPath(member.name)
                if (not member.isfile() or path.is_absolute() or '..' in path.parts
                        or len(path.parts) < 3 or path.parts[0] != 'cameras'):
                    raise ValueError(f'Invalid camera member {member.name}')
                if camera is None:
                    camera = path.parts[1]
                if camera != path.parts[1]:
                    raise ValueError('Multiple camera roots in a single capture')
                data = archive.extractfile(member).read()
                if path.parts[2:] == ('pictures.json',):
                    rows = json.loads(data)
                    listed = {key for row in rows for _, key in row['recent']}
                    listed.update(row['image'] for row in rows)
                if len(path.parts) == 4 and path.parent.name == 'pictures':
                    if path.name.endswith('.jpg.mcu'):
                        data = recode(data, '-optimize')
                        path = path.with_suffix('')
                    if data is None or sha256(data).hexdigest()+'.jpg' != path.name:
                        raise ValueError(f'Could not restore original JPEG {path.name}')
                    pictures.add(path.stem)
                name = path.as_posix()
                if name in restored:
                    raise ValueError(f'Duplicate camera member {name}')
                restored[name] = (len(data), sha256(data).hexdigest())
                if destination is not None:
                    target = destination / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with target.open('xb') as stream:
                        stream.write(data)
        while zstd.stdout.read(1 << 20):
            pass
        if zstd.wait():
            raise ValueError('Invalid compressed camera stream')
    if listed != pictures:
        raise ValueError('Restored pictures do not cover the original manifest')
    if destination is not None:
        (destination / 'cameras' / camera / 'pictures').mkdir(exist_ok=True)
    return restored


def unpack(archive, destination, recode=jpegtran):
    destination.mkdir()
    try:
        restored = read_archive(archive, destination, recode)
        return dict(files=len(restored), bytes=sum(size for size, _ in restored.values()))
    except BaseException:
        shutil.rmtree(destination)
        raise


def pack(game, output, restart=False, recode=jpegtran):
    game = game.resolve()
    if output.resolve().is_relative_to(game):
        raise ValueError('Write the archive outside its source camera')
    if output.exists():
        raise FileExistsError(output)
    start = monotonic()
    expected = {}
    eligible = 0
    with tempfile.NamedTemporaryFile(dir=output.parent) as stage:
        with subprocess.Popen(['zstd','-q','-3','-T1','--long=27','-c'],
                              stdin=subprocess.PIPE, stdout=stage) as zstd:
            with tarfile.open(fileobj=zstd.stdin, mode='w|', format=tarfile.GNU_FORMAT) as archive:
                for path in members(game):
                    name = (Path('cameras') / game.name / path.relative_to(game)).as_posix()
                    if path.is_symlink():
                        raise ValueError(f'Camera member is a symlink: {path}')
                    original = path.read_bytes()
                    digest = sha256(original).hexdigest()
                    expected[name] = (len(original), digest)
                    data = original
                    if path.parent == game/'pictures':
                        if digest != path.stem:
                            raise ValueError(f'JPEG disagrees with live camera digest: {path.name}')
                        if restart:
                            blocks = recode(original, '-restart', '1B')
                            if blocks is not None and recode(blocks, '-optimize') == original:
                                name += '.mcu'
                                data = blocks
                                eligible += 1
                    entry = tarfile.TarInfo(name)
                    entry.size = len(data)
                    archive.addfile(entry, BytesIO(data))
            zstd.stdin.close()
            if zstd.wait():
                raise RuntimeError('Camera compression failed')
        compressed_s = monotonic() - start
        restored = read_archive(stage.name, recode=recode)
        if expected != restored:
            raise ValueError('Restored data differ from the original camera')
        stage.seek(0)
        archive_digest = file_digest(stage, 'sha256').hexdigest()
        os.link(stage.name, output)
    return dict(archive=output.name, archive_bytes=output.stat().st_size, archive_sha256=archive_digest,
                restored_files=len(restored), restored_bytes=sum(size for size, _ in restored.values()),
                pictures=sum('/pictures/' in name for name in restored), restart_encoded=eligible,
                compression_seconds=round(compressed_s,3), restore_seconds=round(monotonic()-start-compressed_s,3),
                total_seconds=round(monotonic()-start,3))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('output', type=Path)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--restart', action='store_true', help='Store reversible JPEG block groups when eligible')
    mode.add_argument('--unpack', action='store_true', help='Rebuild the original camera tree in a new directory')
    p.add_argument('--native', action='store_true', help='Use installed libjpeg-turbo 3 headers and library in process')
    args = p.parse_args()
    codec = jpegtran
    if args.native:
        from native import build
        codec = build()
    result = unpack(args.source,args.output,codec) if args.unpack else pack(args.source,args.output,args.restart,codec)
    print(json.dumps(result, indent=2))
