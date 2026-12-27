"""Add the relative-color reader to the compact, frozen contest package."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"submission-output/compact-policy-sources"


def before(text,anchor,new):
    if text.count(anchor)!=1: raise ValueError("Unexpected contestant source at "+anchor)
    return text.replace(anchor,new+anchor)


def modify(agent,builder):
    agent=before(agent,"        from ring_stack import RingStack, ring_task",
                 "        from odd_color import OddColor, shade_task\n"
                 "        self.shade = OddColor() if shade_task(controls, goal) else None\n"
                 "        if self.shade is not None:\n            return\n")
    agent=before(agent,"        if self.rings is not None:\n            return self.rings.decide(obs)",
                 "        if self.shade is not None:\n            return self.shade.decide(obs, square_faces)\n")
    builder=before(builder,"            code_cell('ring-stack',",
                   "            code_cell('odd-color', '%%writefile odd_color.py\\n' + "
                   "Path(__file__).with_name('odd_color.py').read_text(encoding='utf-8')),\n")
    return agent,builder


def build(archive,kit,dest):
    pins=json.loads((BASE/"package.json").read_bytes())
    if sha256(archive.read_bytes()).hexdigest()!=pins["source"]: raise ValueError("Expected the compact source package")
    with tarfile.open(archive) as bundle:
        agent,builder=modify(*(bundle.extractfile(n).read().decode() for n in ("agent.py","build_submission.py")))
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        (folder/"agent.py").write_text(agent)
        (folder/"build_submission.py").write_text(builder)
        pack=run_path(str(HERE.parent/"flapping-gaps/court-and-opening/flap-window/build.py"))["build"]
        return pack(archive,kit,dest,base=BASE,updates={folder/"agent.py":"agent.py",folder/"build_submission.py":"build_submission.py",
                    HERE/"odd_color.py":"odd_color.py",HERE/"test_odd_color.py":"tests/test_odd_color.py"})


if __name__=="__main__":
    print(json.dumps(build(*(Path(arg).resolve() for arg in sys.argv[1:])),indent=2))
