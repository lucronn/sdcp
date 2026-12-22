"""Stage a separate, reproducible Off Line course for local practice."""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

ENTRY = Path('Racing/off-line/web_build/src/index.html')
SCRIPT = Path('js/script.js')
STOCK_SHA = '9a5bdb2ef5087c8f4d6561299d996147952642ac4634053018e41733282cce30'
STOCK_SEED = 20260927


@contextmanager
def racing_course(dataset, games, seed):
    """Yield the normal dataset or a temporary SDK tree with a distinct practice entry."""
    if seed is None:
        yield dataset, None
        return
    if type(seed) is not int or not 0 <= seed <= 0xffffffff:
        raise ValueError('Racing course seed must be an integer from 0 to 4294967295')
    if games != 'all' and 'off_line' not in (g.strip() for g in games.split(',')):
        raise ValueError('Select off_line or all games to use a racing course seed')
    registry = json.loads((dataset / 'games.json').read_bytes())
    race = registry['games'].get('off_line', {})
    if race.get('entry') != ENTRY.as_posix():
        raise ValueError('Custom layouts require the supported public Off Line entry')
    source = dataset / 'assets' / ENTRY.parent
    original = (source / SCRIPT).read_bytes()
    if sha256(original).hexdigest() != STOCK_SHA:
        raise ValueError('Unsupported public Off Line script for custom layouts')
    before = f'const courseSeed = {STOCK_SEED}'.encode()
    changed = original.replace(before, f'const courseSeed = {seed}'.encode(), 1)
    with TemporaryDirectory(prefix='gga-practice-course-') as folder:
        root = Path(folder)
        for name in ('assets', 'gga', 'kaggle_evaluation'):
            shutil.copytree(dataset / name, root / name, ignore=shutil.ignore_patterns('__pycache__'))
        for name in ('__init__.py', 'assets.sha256', 'dataset_provenance.json'):
            if (dataset / name).is_file():
                shutil.copy2(dataset / name, root / name)
        entry = Path('practice-racing-courses') / str(seed) / ENTRY.name
        local = root / 'assets' / entry.parent
        shutil.copytree(source, local)
        (local / SCRIPT).write_bytes(changed)
        race['entry'] = entry.as_posix()
        (root / 'games.json').write_text(json.dumps(registry, indent=2) + '\n')
        yield root, dict(seed=seed, stock_seed=STOCK_SEED, entry=race['entry'],
                         stock_script_sha256=STOCK_SHA, practice_script_sha256=sha256(changed).hexdigest())
