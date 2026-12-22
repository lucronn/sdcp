"""Build the fixed one-click control used to check the practice brief."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

RELEASE = "a0d888b85b35b6c7affa99dc4410873d8c973dd394a373078792a3044f57c4c2"
PLAYER = """%%writefile agent.py
from gga.protocol import Action


class Agent:
    def __init__(self):
        self.clicked = False

    def step(self, obs, tools):
        if not self.clicked and obs.elapsed_s >= 1:
            self.clicked = True
            return Action("click", {"x": obs.info["width"] // 2, "y": obs.info["height"] // 2})
        return Action("skip", {})
"""


def build(release, output, *, pad=False, first_answer=False):
    data = release.read_bytes()
    if sha256(data).hexdigest() != RELEASE:
        raise ValueError("Unexpected base notebook")
    book = json.loads(data)
    cell = book["cells"][0]
    if not "".join(cell["source"]).startswith("%%writefile agent.py\n"):
        raise ValueError("Missing participant cell")
    player = PLAYER
    if pad:
        player = player.replace('obs.info["width"] // 2', 'obs.info["width"] // 3')
        player = player.replace('obs.info["height"] // 2', 'obs.info["height"] // 3')
    if first_answer:
        player = "%%writefile agent.py\n" + Path(__file__).with_name("first_answer.py").read_text()
    cell["source"] = player.splitlines(keepends=True)
    output.write_text(json.dumps(book, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    parser.add_argument("output", type=Path)
    variants = parser.add_mutually_exclusive_group()
    variants.add_argument("--pad", action="store_true", help="Click the visible upper-left pad")
    variants.add_argument("--first-answer", action="store_true", help="Enable the experimental camera reader")
    args = parser.parse_args()
    build(args.release, args.output, pad=args.pad, first_answer=args.first_answer)
