"""Verify the published bytes, rebuild each live report and check the standard circuits."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import tarfile
from tempfile import TemporaryDirectory

from report import summarize
from run import BENCH, CRATES, STUDY, read_json


def extract(archive, folder):
    folder.mkdir(parents=True)
    with tarfile.open(archive) as packed:
        packed.extractall(folder, filter="data")


def verify(assets, reference):
    for name, pin in read_json(STUDY / "archives.json").items():
        f = assets / name
        assert f.stat().st_size == pin["bytes"] and sha256(f.read_bytes()).hexdigest() == pin["sha256"]
    identity = read_json(STUDY / "package.json")
    parent = read_json(CRATES / "pictured-movement/release.json")
    standard_pins = read_json(CRATES / "pictured-movement/archives.json")
    checks = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/qualification.py"))
    for host in ("mac","ubuntu"):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            extract(assets / (host + "-pairs.tar"), root / "pairs")
            assert summarize(root / "pairs", host) == read_json(STUDY / (host + ".json"))
            name = host + "-stock.tar.gz"
            baseline = reference / name
            assert sha256(baseline.read_bytes()).hexdigest() == standard_pins[name]["sha256"]
            extract(baseline, root / "reference")
            extract(assets / name, root / "new")
            previous = checks["read_circuit"](root / "reference/current", parent["notebook"])
            actual = checks["read_circuit"](root / "new/current", identity["notebook"])
            measured = checks["compare_circuits"](previous, actual)
            recorded = read_json(STUDY / (host + "-stock.json"))
            kit_files = read_json(BENCH / "submission-output/public-roster/hosted-linux/inputs.json")["files"]
            assert recorded["kit_files"] == len(kit_files)
            assert measured == recorded["games"]
            assert recorded["passed"] == all(g["qualifies"] and g["matching_controls"] == g["matching_pictures"] == 149
                                             for g in measured.values())
            layouts = checks["verify_saves"](root / "new/saves", identity, assets / "sdcp-contest.ipynb",
                                              identity["native_helpers"]) if host == "ubuntu" else []
            assert layouts == recorded["save_layouts"]
            print(host, "camera comparisons, standard circuits and save records match", flush=True)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("assets", type=Path, help="Downloaded prepared-game-rules release")
    p.add_argument("reference", type=Path, help="Stock archives from pictured-warehouse-movement")
    a = p.parse_args()
    verify(a.assets,a.reference)
