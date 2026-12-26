"""Run the SDCP desktop watcher on the same opening tile in both saved games."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
WATCH = HERE.parents[1]/"desktop-demos/selected-pixel-return/practice_camera.py"


def compare(project, cameras):
    outcome = {}
    for role in ("selected","candidate"):
        game = cameras/("both-"+role)/"game"
        # Both opening pictures show the character centered at native (638,702).
        stdout = subprocess.check_output([sys.executable,WATCH,project,game,"--frames","1","41",
                                          "--bounds","630","694","16","16"])
        result = json.loads(stdout)
        opening = json.loads((game/"pictures.json").read_bytes())[0]["recent"][0][1]
        assert sha256((game/"pictures"/(opening+".jpg")).read_bytes()).hexdigest() == opening
        outcome[role] = dict(opening=opening,**result)
        assert result["image_bytes"] == 0
    assert outcome["selected"]["opening"] == outcome["candidate"]["opening"]
    return outcome


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project",type=Path)
    cli.add_argument("cameras",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    args.output.write_text(json.dumps(compare(args.project.resolve(),args.cameras.resolve()),indent=2)+"\n")
