"""Play a fresh registered game and time the corresponding archived long recording."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
FAMILY = HERE.parent / "flash-format/independent-modes/printed-buttons"
PRIOR = FAMILY / "first-turn/pad-surfaces"
sys.path.insert(0, str(FAMILY))
from run_games import game, hosted

CASES = json.loads((HERE / "cases.json").read_bytes())


def verify_hosted(root, case):
    settings = CASES[case]
    hosted(case, root, settings=settings, pins={"previous":HERE/"parent.json","trial":HERE/"candidate.json"})
    mode = settings[0]
    archive = f"ubuntu-endurance-{mode}.tar.xz"
    receipt = json.loads((PRIOR/"archives.json").read_bytes())[archive]
    url = "https://github.com/lucronn/sdcp/releases/download/painted-pad-interiors/" + archive
    with urlopen(url, timeout=90) as response:
        data = response.read()
    assert sha256(data).hexdigest() == receipt["sha256"]
    with tarfile.open(fileobj=BytesIO(data)) as tar:
        tar.extractall(root/"original", filter="data")
    for role in settings[4]:
        package = root/role
        book = json.loads((package/"sdcp-contest.ipynb").read_bytes())
        helpers, = [cell for cell in book["cells"] if cell["id"]=="native-helpers"]
        subprocess.run([sys.executable,"-c","".join(helpers["source"])+"\nassert len(results)==6 and all(results.values())"],
                       cwd=package/"source",check=True)
    subprocess.run([sys.executable,HERE/"replay.py","--compare",root/"previous/source",root/"trial/source",
                    root/"trial/kit",root/"original"/f"november-{mode}-trial",
                    "--output",root/"evidence"/f"cpu-{mode}.json"],check=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=CASES)
    cli.add_argument("root", type=Path)
    cli.add_argument("--hosted", action="store_true")
    for name in ("kit","cache","previous","trial"):
        cli.add_argument("--"+name, type=Path)
    args = cli.parse_args()
    root = args.root.resolve()
    if args.hosted:
        verify_hosted(root,args.case)
    else:
        root.mkdir(parents=True,exist_ok=True)
        game(args.case, root, args.kit.resolve(), args.cache.resolve(),
             {"previous":args.previous.resolve(),"trial":args.trial.resolve()},settings=CASES[args.case])
