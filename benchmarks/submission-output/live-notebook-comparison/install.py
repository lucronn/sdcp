"""Add the optional comparison to an unmodified pictured-hop-player source release."""
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ORIGINAL = 'a5e98c1acb5a60314ffd62c44b969056e6003695cd95b0d79dba6c0927cb0063'
PATCHED = '599018002efdc0c9cefba3a83499e164fe36d1ef9f8f8d5bcd13d9abbe031b27'


def install(source):
    entry = source / 'practice_notebook.py'
    module = source / 'practice_compare.py'
    helper = (HERE / module.name).read_bytes()
    digest = sha256(entry.read_bytes()).hexdigest()
    if module.exists() and module.read_bytes() != helper:
        raise ValueError('The existing comparison module has local edits')
    if digest not in (ORIGINAL, PATCHED):
        raise ValueError('Expected the pictured-hop-player practice entry point')
    with TemporaryDirectory(dir=source) as tmp:
        scratch = Path(tmp)
        if digest == ORIGINAL:
            shutil.copy2(entry, scratch / entry.name)
            subprocess.run(['patch', '-p1', '-i', str(HERE / 'practice.patch')], cwd=scratch, check=True)
            if sha256((scratch / entry.name).read_bytes()).hexdigest() != PATCHED:
                raise ValueError('Patched practice entry point differs')
        (scratch / module.name).write_bytes(helper)
        (scratch / module.name).replace(module)
        if digest == ORIGINAL:
            (scratch / entry.name).replace(entry)


if __name__ == '__main__':
    install(Path(sys.argv[1]).resolve())
