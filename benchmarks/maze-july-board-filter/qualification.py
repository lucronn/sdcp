"""Check the same live turns in both circuit archives and apply the measured selection criteria."""
import gzip
import json
from pathlib import Path
import runpy
import tarfile

from check import check
from dated_game import compare

HERE = Path(__file__).resolve().parent
CHECK_SCORES = runpy.run_path(str(HERE.parent / "maze-next-refill/circuit.py"))["check"]
CHECK_CLOCKS = runpy.run_path(str(HERE.parent / "maze-last-flower-move/circuit.py"))["inspect"]


def qualify():
    ids_file = HERE / "identity.json"
    ids = json.loads(ids_file.read_bytes())
    hosts = {}
    for host in ("mac", "linux"):
        folder = HERE / (host + "-circuit")
        scores = CHECK_SCORES(folder, ids_file)
        assert scores == json.loads((HERE / (host + "-games.json")).read_bytes())
        archive = HERE / "circuits" / (host + "-clocks.tar.gz")
        clocks = CHECK_CLOCKS(host, "candidate", archive, ids_file)
        assert clocks == json.loads((HERE / (host + "-clocks.json")).read_bytes())
        document = json.loads(gzip.decompress((folder / "circuit.json.gz").read_bytes()))
        with tarfile.open(archive) as tape:
            for game in clocks["order"]:
                turns = [json.loads(line) for line in tape.extractfile(game + "/turns.jsonl")]
                assert turns == document["games"][game]["turns"]
                assert scores["games"][game]["missing"] == clocks["games"][game]["missing"]
        assert scores["clean"] == clocks["clean"]
        native = check(host)
        hosts[host] = dict(passed_cpu=native["passed_cpu_target"], delivered=clocks["delivered"],
                           clean=scores["clean"], missed_by_game={name:r["missing"] for name,r in scores["games"].items()})
    july = compare("july", HERE / "july")
    assert july == json.loads((HERE / "mac-july.json").read_bytes())
    dated = {}
    for name in ("april", "september"):
        if (HERE / name / "run.json.gz").is_file():
            dated[name] = compare(name, HERE / name)["passed_score_and_delivery"]
    eligible = july["passed_score_and_delivery"] and all(h["passed_cpu"] and h["clean"] for h in hosts.values())
    passed = eligible and all(dated.get(name) is True for name in ("april", "september"))
    selected = {}
    registries = json.loads((HERE / "registries.json").read_bytes())
    for host, records in registries.items():
        before, after = records["before"], records["after"]
        if passed:
            assert after["notebook"] == ids["candidate"]
        else:
            assert before == after and after["notebook"] != ids["candidate"]
        assert after["target"] == "by-sha256/" + after["notebook"] + ".ipynb"
        selected[host] = after["notebook"]
    assert set(selected) == set(hosts) and len(set(selected.values())) == 1
    return dict(candidate=ids["candidate"], hosts=hosts, july_points=july["trial"]["points"],
                july_delivered=july["trial"]["delivered"], july_clean=july["passed_score_and_delivery"],
                eligible_after_circuits_and_july=eligible, other_dated_runs=dated, qualified=passed, selected=selected)


if __name__ == "__main__":
    print(json.dumps(qualify(), indent=2))
