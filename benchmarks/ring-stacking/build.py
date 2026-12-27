"""Build the ring player from the published selected notebook source."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
BASE = BENCH / "cavebots/sampled-block-votes/dig-rows/nearby"


def insert(text, anchor, extra):
    if text.count(anchor) != 1:
        raise ValueError("Unexpected parent source at " + anchor.strip())
    return text.replace(anchor, extra + anchor)


def modify(agent, builder):
    agent = insert(agent, "        from flap_flight import FlapFlight, flap_key\n",
                   "        from ring_stack import RingStack, ring_task\n"
                   "        self.rings = RingStack(goal) if ring_task(controls, goal) else None\n"
                   "        if self.rings is not None:\n            return\n")
    agent = insert(agent, "        if self.flap:\n            return self.flap.decide(obs,",
                   "        if self.rings is not None:\n            return self.rings.decide(obs)\n")
    builder = insert(builder, "            code_cell('minefield',",
                     "            code_cell('ring-stack', '%%writefile ring_stack.py\\n' + "
                     "Path(__file__).with_name('ring_stack.py').read_text(encoding='utf-8')),\n")
    return agent, builder


def build(parent, kit, out, dev=False):
    pins = json.loads((BASE / "package.json").read_bytes())
    if sha256(parent.read_bytes()).hexdigest() != pins["source"]:
        raise ValueError("Expected the selected source archive")
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        with tarfile.open(parent) as bundle:
            agent, builder = modify(*(bundle.extractfile(name).read().decode() for name in
                                     ("agent.py", "build_submission.py")))
            if dev:
                out.mkdir(parents=True, exist_ok=False)
                bundle.extractall(out, filter="data")
        files = {tmp/"agent.py": "agent.py", tmp/"build_submission.py":"build_submission.py",
                 HERE/"ring_stack.py":"ring_stack.py", HERE/"test_ring_stack.py":"tests/test_ring_stack.py"}
        (tmp/"agent.py").write_text(agent)
        (tmp/"build_submission.py").write_text(builder)
        if dev:
            for file, name in files.items():
                (out/name).write_bytes(file.read_bytes())
            subprocess.run([sys.executable, "-B", "build_submission.py", "sdcp-contest.ipynb"], cwd=out, check=True)
            return {"notebook":sha256((out/"sdcp-contest.ipynb").read_bytes()).hexdigest()}
        pack = run_path(str(BENCH / "flapping-gaps/court-and-opening/flap-window/build.py"))["build"]
        return pack(parent, kit, out, base=BASE, updates=files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ("parent","kit","out"):
        parser.add_argument(label, type=lambda p:Path(p).resolve())
    parser.add_argument("--dev", action="store_true")
    print(json.dumps(build(**vars(parser.parse_args())), indent=2))
