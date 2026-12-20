"""Materialise the exact code cells and compile the native helpers from a frozen notebook."""
import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
PACKAGES={'installed':HERE.parent/'visible-cap/installed.ipynb','candidate':HERE/'candidate.ipynb'}


def unpack(role, dest, *, compile_helpers=True, directory=HERE):
    ids=json.loads((directory/'builds.json').read_bytes())
    packages=PACKAGES | {'candidate':directory/'candidate.ipynb'}
    package=packages[role].read_bytes()
    assert sha256(package).hexdigest()==ids[role]
    dest.mkdir(parents=True,exist_ok=True)
    cells=json.loads(package)['cells']
    for cell in cells:
        text=''.join(cell['source'])
        first,_,body=text.partition('\n')
        if first.startswith('%%writefile '):
            name=first.split()[1]
            assert name==Path(name).name and name.endswith('.py')
            (dest/name).write_text(body)
    native=next(''.join(c['source']) for c in cells if c['id']=='native-helpers')
    tree=ast.parse(native)
    call=next(n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)
              and n.func.id=='build_native_helpers')
    c_source=ast.literal_eval(call.args[0])['mask_windows_v1.so']
    (dest/'mask_windows.c').write_text(c_source)
    for name in ('agent.py','mask_windows.py','mask_windows.c'):
        assert sha256((dest/name).read_bytes()).hexdigest()==ids[name][role]
    if compile_helpers:
        subprocess.run([sys.executable,'-c',native],cwd=dest,stdout=subprocess.DEVNULL,check=True)
        assert (dest/'mask_windows_v1.so').is_file()
    return dest


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('role',choices=PACKAGES)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    unpack(a.role,a.output.resolve())
