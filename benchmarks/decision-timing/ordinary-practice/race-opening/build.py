"""Build both notebooks with the ordinary builder in a private stage."""

import json
import shutil
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

PARENT = "f19c42c1d3eff8984ef680569f0da0e6548f3e8a57d96862e923ef924764d734"
START = "    def __init__(self):\n        self.dungeon = DungeonNavigator()"
PREPARE = """    def __init__(self):
        Image.preinit()
        try:
            from jpeg_rows import _decoder
        except ImportError:
            pass
        else:
            if _decoder() is None:
                _decoder.cache_clear()
        labels = getattr(change_scan, 'label_reader', None)
        if np is not None and labels is not None:
            if labels() is None:
                labels.cache_clear()
            else:
                race_color_tables()
        self.dungeon = DungeonNavigator()"""


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def build(source, current, work):
    assert digest(current) == PARENT
    stage = work / "source"
    stage.mkdir()
    for pattern in ("*.py", "*.c"):
        for path in source.glob(pattern):
            shutil.copy2(path, stage / path.name)
    builder = stage / "build_submission.py"
    parent, candidate = work / "parent.ipynb", work / "candidate.ipynb"
    subprocess.run([sys.executable, builder, parent], check=True)
    assert parent.read_bytes() == current.read_bytes()
    agent = stage / "agent.py"
    before = agent.read_text()
    assert before.count(START) == 1
    original = digest(agent)
    agent.write_text(before.replace(START, PREPARE))
    subprocess.run([sys.executable, builder, candidate], check=True)
    old, new = [json.loads(p.read_bytes()) for p in (parent, candidate)]
    changed = [
        b["id"] for a, b in zip(old["cells"], new["cells"], strict=True) if a != b
    ]
    assert changed == ["agent"]
    return {
        "parent": PARENT,
        "candidate": digest(candidate),
        "parent_agent": original,
        "candidate_agent": digest(agent),
        "builder": digest(builder),
        "changed": changed,
    }


if __name__ == "__main__":
    print(json.dumps(build(*(Path(a).resolve() for a in sys.argv[1:])), indent=2))
