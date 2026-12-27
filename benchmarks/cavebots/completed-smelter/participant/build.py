"""Build the candidate from the pinned notebook and the frozen optical measurement."""
import argparse
import base64
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
PARENT = "b4b59090cbb572fa49c542522ea22f04634d5990ba32b50894f6fd9f4501eae2"
READER = "1e4566340aa94a4493946259459bd2984f397a156dbb0a09ebc985345c5bbce1"


def runtime(source, photo):
    sys.path[:0] = [str(source), str(HERE.parent)]
    import numpy as np
    import heading
    from agent import cave_image

    original = (HERE.parent / "heading.py").read_bytes()
    assert sha256(original).hexdigest() == READER and sha256(photo).hexdigest() == heading.REFERENCE_HASH
    tones = heading.strip(cave_image(photo, bands=True), (278, 82))[2:15, 3:3 + heading.WIDTH]
    packed = (tones * 2).astype("<u2")
    assert np.array_equal(packed.astype("f4") / 2, tones)
    data = base64.b64encode(zlib.compress(packed.tobytes(), 9)).decode()
    text = original.decode()
    optics = text[text.index("def strip("):text.index("class SmelterHeading:")]
    method = text[text.index("    def visible("):text.index("def smelter_offer(")]
    return (
        "import base64\nimport zlib\nfrom functools import lru_cache\nimport numpy as np\n\n"
        + f"TEXT = {heading.TEXT!r}\nWIDTH = 8 * len(TEXT)\n"
        + "PRINTED = np.array([letter != ' ' for letter in TEXT])\n\n\n" + optics
        + "class SmelterHeading:\n    def __init__(self):\n"
        + f"        reference = zlib.decompress(base64.b64decode({data!r}))\n"
        + '        tones = np.frombuffer(reference, dtype="<u2").reshape(13, WIDTH).astype("f4") / 2\n'
        + "        self.glyphs, _ = characters(tones)\n\n" + method
        + "@lru_cache(maxsize=1)\ndef reader():\n    return SmelterHeading()\n\n\n"
        + "def visible(view, point):\n    return reader().visible(view, point)\n"
    )


def build(parent, source, reference, destination):
    raw = parent.read_bytes()
    assert sha256(raw).hexdigest() == PARENT
    book = json.loads(raw)
    agent_cell, = [c for c in book["cells"] if c["id"] == "agent"]
    marker, code = "".join(agent_cell["source"]).split("\n", 1)
    assert marker == "%%writefile agent.py"
    destination.mkdir(parents=True, exist_ok=True)
    agent = destination / "agent.py"
    agent.write_text(code)
    subprocess.run(["patch", "-s", str(agent), str(HERE / "agent.patch")], check=True)
    patched = agent.read_text()
    compile(patched, "agent.py", "exec")
    agent_cell["source"] = (marker + "\n" + patched).splitlines(keepends=True)
    code = runtime(source, reference.read_bytes())
    compile(code, "smelter_heading.py", "exec")
    (destination / "smelter_heading.py").write_text(code)
    new_cell = deepcopy(agent_cell)
    new_cell.update(id="smelter-heading", source=("%%writefile smelter_heading.py\n" + code).splitlines(keepends=True))
    book["cells"].insert(1, new_cell)
    notebook = (json.dumps(book, ensure_ascii=False, indent=1) + "\n").encode()
    (destination / "sdcp-contest.ipynb").write_bytes(notebook)
    return {"parent": PARENT, "notebook": sha256(notebook).hexdigest(),
            "agent": sha256(patched.encode()).hexdigest(), "heading_module": sha256(code.encode()).hexdigest()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ("parent", "source", "reference", "destination"):
        parser.add_argument(label, type=Path)
    args = parser.parse_args()
    print(json.dumps(build(*(p.resolve() for p in vars(args).values())), indent=2))
