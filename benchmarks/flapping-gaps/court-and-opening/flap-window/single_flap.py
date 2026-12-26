"""Build the diagnostic notebook that changes one emitted action on the March 11 replay."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE=Path(__file__).resolve().parent

def stage(parent,root):
    pins=json.loads((HERE.parent/"package.json").read_bytes())
    if sha256(parent.read_bytes()).hexdigest()!=pins["source"]:
        raise ValueError("Need the unchanged previous flight source")
    source=root/"source"
    source.mkdir(parents=True)
    with tarfile.open(parent) as tar:tar.extractall(source,filter="data")
    module=source/"flap_flight.py"
    code=module.read_text()
    old="    def decide(self, obs, thumbnail, components, locate):\n"
    if code.count(old)!=1:raise ValueError("Cannot identify the previous flight step")
    wrapper="""    def decide(self, obs, thumbnail, components, locate):
        # Diagnostic only. Let the original controller run and update its state first.
        tool, params = self.original_decide(obs, thumbnail, components, locate)
        if round(obs.elapsed_s * obs.info["fps"]) == 252:
            expected = [{"keys": [], "duration_frames": 1},
                        {"keys": ["Space"], "duration_frames": 1},
                        {"keys": [], "duration_frames": 0}]
            if (tool, params) != ("sequence", {"steps":expected}):
                raise ValueError("Unexpected control at the registered intervention frame")
            expected[0] = {"keys": [], "duration_frames": 2}
            return tool, {"steps":expected}
        return tool, params

    def original_decide(self, obs, thumbnail, components, locate):
"""
    module.write_text(code.replace(old,wrapper))
    book=root/"single-action.ipynb"
    subprocess.run([sys.executable,"build_submission.py",book],cwd=source,check=True,
                   env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
    return sha256(book.read_bytes()).hexdigest()

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("parent",type=Path);cli.add_argument("root",type=Path)
    print(stage(**vars(cli.parse_args())))
