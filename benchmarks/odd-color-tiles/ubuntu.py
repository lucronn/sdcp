"""Rebuild the frozen notebook and save both real runs for each declared board."""
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile

from build import BASE, build
from play import run

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent


def main(root):
    input_dir = root / "input"
    prepare = run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))
    pins = json.loads((BASE/"package.json").read_bytes())
    prepare["stage"](input_dir, notebook_release={**pins, "release":"compact-policy-sources"}, keep_source_archive=True)
    receipt = build(input_dir/"practice-source.tar.gz",input_dir/"kit",root/"build")
    assert receipt == json.loads((HERE/"package.json").read_bytes())
    parent = json.loads((BENCH/"ring-stacking/confirmed-moves/package.json").read_bytes())
    selected = root/"selected.ipynb"
    url = "https://github.com/lucronn/sdcp/releases/download/confirmed-ring-moves/sdcp-contest.ipynb"
    selected.write_bytes(prepare["verified"](prepare["fetch"](url),parent["notebook"],selected.name))
    out = root/"evidence"
    out.mkdir()
    (out/"package.json").write_text(json.dumps(receipt,indent=2)+"\n")
    sys.path.insert(0,str(BENCH/"ring-stacking"))
    add = run_path(str(BENCH/"ring-stacking/archives.py"))["add_game"]
    for case in ("wide","narrow","circles"):
        games = root/"games"
        run(input_dir/"source",input_dir/"kit",selected,root/"build/sdcp-contest.ipynb",games,[case])
        with tarfile.open(out/(case+".tar.gz"),"x:gz",compresslevel=3) as bundle:
            for role in ("selected","trial"):
                name = role+"-"+case
                add(bundle,name,games/name)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
