"""Compare both four-game records to the selected contest release on the same host."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
SELECTED = BENCH/"maze-reserves/visible-charge/last-point/reduced-camera"


def read(path):
    return json.loads(path.read_bytes())


def compare(host, baseline, candidate, book, *, selected=SELECTED, study=HERE, archives="live-archives.json"):
    prior = read(selected/"package.json")
    trial = read(study/"package.json")
    pins = read(selected/archives)["files"][host+"-stock.tar.gz"]
    with baseline.open("rb") as f:
        if baseline.stat().st_size != pins["bytes"] or file_digest(f, "sha256").hexdigest() != pins["sha256"]:
            raise ValueError("Wrong reference circuit")
    checks = run_path(str(BENCH/"submission-output/public-roster/hosted-linux/qualification.py"))
    with TemporaryDirectory() as tmp:
        circuits = []
        for role, path, pin in (("prior", baseline, prior), ("trial", candidate, trial)):
            folder = Path(tmp)/role
            with tarfile.open(path) as archive:
                archive.extractall(folder, filter="data")
            if read(folder/"current/practice.json")["source_sha256"] != pin["agent"]:
                raise ValueError("Wrong participant in the circuit")
            circuits.append(checks["read_circuit"](folder/"current", pin["notebook"]))
        games = checks["compare_circuits"](*circuits)
        saves = checks["verify_saves"](Path(tmp)/"trial/saves", trial, book, trial["native_helpers"]) if host == "ubuntu" else []
    return dict(host=host, previous=prior["notebook"], candidate=trial["notebook"], games=games, save_layouts=saves,
                passed=all(g["qualifies"] for g in games.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("host", choices=("mac", "ubuntu"))
    for name in ("baseline", "candidate", "book", "output"):
        cli.add_argument(name, type=Path)
    a = cli.parse_args()
    report = compare(a.host, a.baseline, a.candidate, a.book)
    a.output.write_text(json.dumps(report, indent=2)+"\n")
    print(report["passed"], report["save_layouts"])
