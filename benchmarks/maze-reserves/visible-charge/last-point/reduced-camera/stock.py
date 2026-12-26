"""Reconcile a fresh four-game circuit with the earlier selected notebook on the same host."""
import argparse
import json
from pathlib import Path
from runpy import run_path
import tarfile
from tempfile import TemporaryDirectory

from build import BENCH, HERE, digest


def compare(host, reference, trial, notebook):
    def read(f):
        return json.loads(f.read_bytes())
    old, new = read(HERE.parent/"package.json"), read(HERE/"package.json")
    pins = read(HERE.parent/("archives.json" if host=="ubuntu" else "mac-archive.json"))
    if digest(reference) != pins[f"{host}-stock.tar.gz"]["sha256"] or digest(notebook) != new["notebook"]:
        raise ValueError("Unexpected reference archive or trial notebook")
    scoring = run_path(str(BENCH/"submission-output/public-roster/hosted-linux/qualification.py"))
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        entries = []
        for role, asset, pin in (("parent",reference,old),("trial",trial,new)):
            folder = root/role
            with tarfile.open(asset) as packed:
                packed.extractall(folder,filter="data")
            current = folder/"current"
            if read(current/"practice.json")["source_sha256"] != pin["agent"]:
                raise ValueError("The circuit loaded a different participant")
            entries.append(scoring["read_circuit"](current,pin["notebook"]))
        games = scoring["compare_circuits"](*entries)
        saves = scoring["verify_saves"](root/"trial/saves",new,notebook,new["native_helpers"]) if host=="ubuntu" else []
    return dict(host=host, games=games, save_layouts=saves, passed=all(g["qualifies"] for g in games.values()))


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("host",choices=("mac","ubuntu"))
    for name in ("reference","trial","notebook","output"):
        cli.add_argument(name,type=Path)
    a=cli.parse_args()
    result=compare(a.host,a.reference,a.trial,a.notebook)
    a.output.write_text(json.dumps(result,indent=2)+"\n")
    print(result["passed"],result["save_layouts"])
