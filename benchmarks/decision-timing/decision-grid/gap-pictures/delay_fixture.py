"""Build a test-only notebook that delays one ordinary reply in a six-second maze."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

SELECTED = "f19c42c1d3eff8984ef680569f0da0e6548f3e8a57d96862e923ef924764d734"
MARK = "    def step(self, obs, tools):\n"
TEST_DELAY = """        if obs.elapsed_s >= 3.2 and not getattr(self, '_gap_test_delayed', False):
            from time import sleep
            self._gap_test_delayed = True
            sleep(0.65)
"""


def build(source, destination):
    original = source.read_bytes()
    assert sha256(original).hexdigest() == SELECTED
    book = json.loads(original)
    (entry,) = [c for c in book["cells"] if c["id"] == "agent"]
    text = "".join(entry["source"])
    assert text.count(MARK) == 1
    edited = text.replace(MARK, MARK + TEST_DELAY)
    magic, body = edited.split("\n", 1)
    assert magic == "%%writefile agent.py"
    compile(body, "agent.py", "exec")
    entry["source"] = edited.splitlines(True)
    assert "".join(entry["source"]).replace(MARK + TEST_DELAY, MARK) == text
    data = (json.dumps(book, indent=1) + "\n").encode()
    with destination.open("xb") as f:
        f.write(data)
    return dict(parent=SELECTED, notebook=sha256(data).hexdigest(),
                agent=sha256(body.encode()).hexdigest(), seconds_at_or_after=3.2, pause_seconds=0.65)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.parent, args.output), indent=2))
