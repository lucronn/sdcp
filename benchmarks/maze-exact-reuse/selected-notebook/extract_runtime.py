"""Materialize the frozen contestant and build its actual optional helpers for this host."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

notebook, target = (Path(arg).resolve() for arg in sys.argv[1:3])
value=notebook.read_bytes()
assert sha256(value).hexdigest()==sys.argv[3]
target.mkdir(exist_ok=False)
os.chdir(target)
sys.path.insert(0,str(target))
cells=json.loads(value)['cells']
for cell in cells:
    code=''.join(cell.get('source',[]))
    if code.startswith('%%writefile '):
        header,body=code.split('\n',1)
        file=header.split(' ',1)[1]
        assert Path(file).name==file and file.endswith('.py')
        Path(file).write_text(body)
    if cell.get('id')=='native-helpers':
        namespace={}
        exec(compile(code,'frozen-native-helpers','exec'),namespace)
        assert len(namespace['results'])==6 and all(namespace['results'].values()),namespace['results']
assert (target/'agent.py').is_file()
print(target,sha256((target/'agent.py').read_bytes()).hexdigest())
