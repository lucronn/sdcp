"""Apply the measured vote change to the selected release and rebuild its notebook."""
import json
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
PARENT = BENCH / ("flapping-gaps/painted-course/documented-start/launch-response/"
                  "established-actor/pictured-restart/moving-scorecard/retry-outcome")


def build(archive, kit, output, *, parent=PARENT, study=HERE, test="test_sample_votes.py"):
    pins = json.loads((parent / "package.json").read_text())
    if sha256(archive.read_bytes()).hexdigest() != pins["source"]:
        raise ValueError("Unexpected parent source")
    with TemporaryDirectory() as temp:
        agent = Path(temp) / "agent.py"
        with tarfile.open(archive) as source:
            agent.write_bytes(source.extractfile("agent.py").read())
        subprocess.run(["patch", "-p1", "-i", study / "reader.patch"], cwd=temp, check=True)
        pack = run_path(str(BENCH / "flapping-gaps/court-and-opening/flap-window/build.py"))["build"]
        return pack(archive, kit, output, base=parent, updates={
            agent: "agent.py", study / test: "tests/" + test
        })


if __name__ == "__main__":
    print(json.dumps(build(*[Path(value).resolve() for value in sys.argv[1:]]), indent=2))
