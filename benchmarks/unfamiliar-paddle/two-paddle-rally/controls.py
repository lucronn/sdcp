"""Compare the existing one-paddle decisions through both installed players."""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'changed-outlines'))
from measure import CASES, packets, play, source_path


def controls(source, kit, archives):
    source_path(source, kit)
    return {case:play(*packets(archives/(case+'.tar.xz')))[0] for case in CASES}


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        print(json.dumps(controls(*(Path(v) for v in sys.argv[2:]))))
    else:
        parent, trial, kit, archive, output = map(Path, sys.argv[1:])
        results = [json.loads(subprocess.check_output([sys.executable,__file__,'one',s,kit,archive])) for s in (parent,trial)]
        summary = {}
        for name in CASES:
            a,b = [row[name] for row in results]
            assert len(a) == len(b) == 149
            summary[name] = dict(matching=sum(x==y for x,y in zip(a,b)), turns=len(a))
        output.write_text(json.dumps(summary,indent=2)+'\n')
