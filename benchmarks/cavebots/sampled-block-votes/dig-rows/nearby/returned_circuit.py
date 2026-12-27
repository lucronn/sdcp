"""Play the private Kaggle version beside the selected notebook on four fresh starters."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "purchase"))
from starters import check_circuit
from build import PARENT

DAY = "2032-03-09"
SALT = "cave-near-march09-v1"


def check(root, hosted):
    original = json.loads((HERE/"package.json").read_bytes())
    selected = json.loads((PARENT/"package.json").read_bytes())
    report = json.loads(hosted.read_bytes())
    assert report["is_private"] and report["status"]=="COMPLETE"
    assert report["release_notebook"]==original["notebook"] and report["source_cells"]==28
    assert report["compiled_helpers_in_output"]==original["native_helpers"]
    games = check_circuit(root, DAY, SALT, report["returned_sha256"], selected["notebook"])
    return {"date":DAY, "salt":SALT, "returned":report["returned_sha256"],
            "selected":selected["notebook"], "games":games}


if __name__ == "__main__":
    root, hosted, *play = [Path(s).resolve() for s in sys.argv[1:]]
    if play:
        harness, kit, selected = play
        assert sha256(harness.read_bytes()).hexdigest()=="599018002efdc0c9cefba3a83499e164fe36d1ef9f8f8d5bcd13d9abbe031b27"
        returned = hosted.with_name("returned.ipynb")
        assert sha256(returned.read_bytes()).hexdigest()==json.loads(hosted.read_bytes())["returned_sha256"]
        assert sha256(selected.read_bytes()).hexdigest()==json.loads((PARENT/"package.json").read_bytes())["notebook"]
        with root.with_suffix(".log").open("x") as log:
            subprocess.run([sys.executable, harness, returned, root, "--official", kit, "--game", "all",
                            "--minutes", ".5", "--practice-date", DAY, "--practice-seed-salt", SALT,
                            "--hash-frames", "--compare-notebook", selected],
                           cwd=harness.parent, stdout=log, stderr=subprocess.STDOUT, check=True)
    print(json.dumps(check(root,hosted),indent=2))
