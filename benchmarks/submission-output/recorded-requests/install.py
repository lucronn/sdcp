"""Install the recorded-request option beside the selected practice runner."""
from hashlib import sha256
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PATCHED = 'f3848e3492ce1ca8c02446b5c66f7d5bd2bbc85c95431d4c9386f89b44c8bd06'


def install(source):
    spec = importlib.util.spec_from_file_location('live_install', HERE.parent / 'live-notebook-comparison/install.py')
    live = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(live)
    entry = source / 'practice_notebook.py'
    module = source / 'practice_replay.py'
    helper = HERE / module.name
    if module.exists() and module.read_bytes() != helper.read_bytes():
        raise ValueError('The installed replay module differs from this release')
    if sha256(entry.read_bytes()).hexdigest() != PATCHED:
        live.install(source)
        with TemporaryDirectory(dir=source) as directory:
            staged = Path(directory) / entry.name
            shutil.copy2(entry, staged)
            subprocess.run(['patch', '-p1', '-i', str(HERE / 'record.patch')], cwd=directory, check=True)
            if sha256(staged.read_bytes()).hexdigest() != PATCHED:
                raise ValueError('Practice runner differs after applying the recording patch')
            helper_staged = Path(directory) / module.name
            shutil.copy2(helper, helper_staged)
            helper_staged.replace(module)
            staged.replace(entry)
    elif not module.exists():
        shutil.copy2(helper, module)


if __name__ == '__main__':
    install(Path(sys.argv[1]).resolve())
