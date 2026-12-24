"""Install the recorded-request option beside the selected practice runner."""
from hashlib import sha256
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
INITIAL_ENTRY = 'f3848e3492ce1ca8c02446b5c66f7d5bd2bbc85c95431d4c9386f89b44c8bd06'
INITIAL_MODULE = 'd297051ab0adb7e7dfa9adc5c823fb834a8be0d8372a65c8dc4f7d3697c4508c'
PATCHED = '3534bdcf2c9dee031f5041008e9ad51e6367cc135e677bddd120a5fc33b01c10'


def install(source):
    spec = importlib.util.spec_from_file_location('live_install', HERE.parent / 'live-notebook-comparison/install.py')
    live = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(live)
    entry = source / 'practice_notebook.py'
    module = source / 'practice_replay.py'
    helper = HERE / module.name
    if module.exists() and module.read_bytes() != helper.read_bytes() and sha256(module.read_bytes()).hexdigest() != INITIAL_MODULE:
        raise ValueError('The installed replay module has local edits')
    initial = sha256(entry.read_bytes()).hexdigest()
    patch = 'order.patch' if initial == INITIAL_ENTRY else 'record.patch'
    if initial not in (INITIAL_ENTRY, PATCHED):
        live.install(source)
    with TemporaryDirectory(dir=source) as directory:
        staged = Path(directory) / entry.name
        if initial != PATCHED:
            shutil.copy2(entry, staged)
            subprocess.run(['patch', '-p1', '-i', str(HERE / patch)], cwd=directory, check=True)
            if sha256(staged.read_bytes()).hexdigest() != PATCHED:
                raise ValueError('Practice runner differs after applying the recording patch')
        helper_staged = Path(directory) / module.name
        shutil.copy2(helper, helper_staged)
        helper_staged.replace(module)
        if initial != PATCHED:
            staged.replace(entry)


if __name__ == '__main__':
    install(Path(sys.argv[1]).resolve())
