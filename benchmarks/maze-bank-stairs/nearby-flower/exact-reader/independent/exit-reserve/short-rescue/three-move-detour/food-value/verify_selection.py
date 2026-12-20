"""Audit the selected notebooks, both preserved predecessors and the first post-install practices."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
PADDLE = HERE.parents[7] / "unfamiliar-paddle"
sys.path.insert(0, str(PADDLE))
CIRCUIT = run_path(str(PADDLE / "check_circuits.py"))["circuit"]


def verify():
    decision = HERE / "qualification.json"
    choice = json.loads(decision.read_bytes())
    frozen = json.loads((HERE / "release-identity.json").read_bytes())
    assert choice["selection_supported"] and choice["candidate"] == frozen["candidate"]
    hosts = {}
    for host in ("mac", "linux"):
        data = json.loads((HERE / "selected" / f"{host}.json").read_bytes())
        receipt = data["receipt"]
        assert receipt["host"] == host and receipt["qualification_sha256"] == sha256(decision.read_bytes()).hexdigest()
        assert data["current"] == data["rebuilt"] == receipt["notebook"] == frozen["candidate"]
        assert data["prior"] == receipt["previous"] == frozen["parent"]
        assert data["target"] == receipt["target"] == f"by-sha256/{frozen['candidate']}.ipynb"
        assert receipt["module"] == frozen["module"] and receipt["source"] == frozen["agent"]
        expected_files = {"agent.py", "jpeg_rows.py", *frozen["supporting_sources"]} if host == "mac" else set()
        assert set(receipt["updated_project_sources"]) == expected_files
        report, ledgers = CIRCUIT(HERE / "selected" / f"{host}.tar.xz", data["current"], {"blarglike"}, 6)
        assert report["served"]["agent"] == frozen["agent"]
        maze = report["games"]["blarglike"]
        assert maze["turns"] + maze["missed"] == 29 and not any(maze[k] for k in ("refused", "errors", "dropped"))
        arrow = next(row["frame"] for row in ledgers["blarglike"].values()
                     if row["tool"] == "press_key" and row.get("key", "").startswith("Arrow"))
        hosts[host] = dict(served=data["current"], prior=data["prior"], rebuilt=data["rebuilt"], turns=maze["turns"],
                           scheduled=29, first_arrow_frame=arrow, pictured_points=maze["outcome"]["points"])
    return dict(active=frozen["candidate"], hosts=hosts, stock=run_path(str(HERE / "qualification.py"))["stock_call"]())


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
