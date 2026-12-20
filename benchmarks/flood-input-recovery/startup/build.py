"""Rebuild the candidate from the exact held contest notebook by changing its startup cell."""

from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
CONTROL_SHA = "c61bca9b5153718def9c1f32a38e6bcf3c73447848bb26b2d52e7c6bfc07ade8"
BEFORE = "GGAInferenceServer().run()\n"
AFTER = """import gc
from time import perf_counter

server = GGAInferenceServer()
started = perf_counter()
reclaimed = gc.collect()
print(f"[SDCP] Startup collection reclaimed {reclaimed} objects in {(perf_counter() - started) * 1000:.3f} ms", flush=True)
server.run()
"""


def digest(raw):
    return sha256(raw).hexdigest()


def change(source):
    assert source.count(BEFORE) == 1 and AFTER not in source
    return source.replace(BEFORE, AFTER)


def rebuild(control, output):
    raw = control.read_bytes()
    assert digest(raw) == CONTROL_SHA
    book = json.loads(raw)
    (cell,) = [c for c in book["cells"] if c["id"] == "server"]
    cell["source"] = change("".join(cell["source"])).splitlines(keepends=True)
    payload = (json.dumps(book, indent=1) + "\n").encode()
    with output.open("xb") as stream:
        stream.write(payload)
    return digest(payload)


if __name__ == "__main__":
    print(rebuild(HERE.parent / "candidate.ipynb", Path(sys.argv[1])))
