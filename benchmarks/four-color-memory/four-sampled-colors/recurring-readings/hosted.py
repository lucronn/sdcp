"""Rebuild both native packages and run the selected comparison on a Linux worker."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
from play_fresh import BENCH, REFERENCE, play, read


def main(mode, root):
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    before, trial = root / "before", root / "trial"
    pin = read(REFERENCE / "release.json")
    prepare = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))
    prepare["stage"](before, notebook_release=pin, keep_source_archive=True)
    kit = before / "kit"
    subprocess.run([sys.executable,HERE / "build.py",before / "practice-source.tar.gz",kit,trial],check=True)
    if read(trial / "package.json") != read(HERE / "package.json"):
        raise ValueError("Linux notebook build differs")
    if mode == "fresh":
        play(root / "games", kit, before, trial, evidence)
        return
    if mode == "stock":
        run_path(str(REFERENCE / "qualify.py"))["standard"]("ubuntu", root / "stock", kit, trial, evidence,
                                                           study=HERE, reference=REFERENCE)
        return
    if mode != "timing":
        raise ValueError("Unrecognized study")
    helper, = [cell for cell in read(before / "sdcp-contest.ipynb")["cells"] if cell["id"] == "native-helpers"]
    helper_code = "\n".join(("".join(helper["source"]), "assert len(results) == 6 and all(results.values())"))
    subprocess.run([sys.executable, "-c", helper_code], cwd=before / "source", check=True)
    for case,asset,episode in (("hard","hard-full-after.tar.gz",""), ("easy","mac-fresh.tar.gz","delayed-easy-after")):
        dest = root / ("recorded-" + case)
        with urlopen("https://github.com/lucronn/sdcp/releases/download/"+pin["release"]+"/"+asset, timeout=90) as response:
            data = response.read()
        if sha256(data).hexdigest() != read(REFERENCE / "archives.json")[asset]["sha256"]:
            raise ValueError("Camera checksum differs")
        with tarfile.open(fileobj=BytesIO(data)) as packed:
            packed.extractall(dest, filter="data")
        subprocess.run([sys.executable,HERE.parent / "replay.py","--compare",before/"source",trial/"installed",kit,dest/episode,
                        "--builds",HERE / "builds.json","--output",evidence / ("cpu-"+case+".json")], check=True)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]).resolve())
