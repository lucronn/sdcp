"""Check the shared bilinear kernel on the original 1600 × 1000 Blarglike cameras."""
from ctypes import CDLL, c_size_t, c_void_p, create_string_buffer
from hashlib import file_digest, sha256
from io import BytesIO
from pathlib import Path
import subprocess
import sys
import tarfile

from PIL import Image
from replay import HERE, read, save


def check(archive, release, trial):
    expected = read(HERE.parent / 'contest/archives.json')['assets']['blarglike']
    with archive.open('rb') as stream:
        assert file_digest(stream, 'sha256').hexdigest() == expected['sha256']
    readers = []
    for source in (release, trial):
        library = CDLL(str((source / 'jpeg_rows_v1.so').resolve()))
        function = library.sdcp_maze_board_v1
        function.argtypes = (c_void_p, c_size_t) * 4
        readers.append((function, create_string_buffer(720 * 1000 * 3), create_string_buffer(720 * 480 * 3)))
    tile = 1000 / 22
    x, y = (1600 - 30 * tile) / 2, (1000 - 20 * tile) / 2
    box = (x, y, x + 30 * tile, y + 20 * tile)
    previous = None
    combined = sha256()
    count = 0
    with subprocess.Popen(['zstd', '-dc', archive], stdout=subprocess.PIPE) as decomp:
        with tarfile.open(fileobj=decomp.stdout, mode='r|') as data:
            for item in data:
                if not item.name.startswith('evidence/first/release/pictures/') or not item.name.endswith('.jpg'):
                    continue
                jpg = data.extractfile(item).read()
                key = sha256(jpg).digest()
                assert key.hex() == Path(item.name).stem
                with Image.open(BytesIO(jpg)) as camera:
                    assert camera.size == (1600, 1000)
                    rgb = camera.convert('RGB')
                current = rgb.tobytes()
                target = rgb.resize((720, 480), Image.Resampling.BILINEAR, box=box).tobytes()
                for function, horizontal, board in readers:
                    assert function(current, len(current), previous, len(previous) if previous is not None else 0,
                                    horizontal, len(horizontal), board, len(board))
                    assert board.raw == target, item.name
                previous = current
                combined.update(key)
                combined.update(sha256(target).digest())
                count += 1
        while decomp.stdout.read(65536):
            pass
        assert decomp.wait() == 0
    assert count > 0
    return dict(archive=expected['sha256'], distinct_cameras=count, source_size=[1600, 1000],
                board_size=[720, 480], checked=['released_native', 'trial_native', 'Pillow'],
                ordered_digest=combined.hexdigest())


if __name__ == '__main__':
    result = check(*map(Path, sys.argv[1:4]))
    save(Path(sys.argv[4]), result)
    print(result)
