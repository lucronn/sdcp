"""Check the staged release and preserve a single, independently replayable board."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "flower-detour"), str(HERE.parent / "repeated-walk")]
from restore import checked, read, trace
from archive import prepare
from pack import pack


def collect(work, case, role, output, study=HERE):
    plan = read(study / "series.json")
    day, roles = plan["days"][case]
    assert role in roles
    package = work / "packages" / role
    pin = read(study / plan[role + "_package"])
    for name, field in (("sdcp-contest.ipynb", "notebook"), ("practice-source.tar.gz", "source"),
                        ("installed/agent.py", "agent")):
        checked(package / name, pin[field])
    audit = read(work / "records" / role / "audit.json")
    assert audit["pictured_date"] == day and audit["notebook"] == pin["notebook"]
    assert audit["matched_actions"] == plan["seconds"] * 5 - 1
    assert audit["clean_inputs"] and audit["clock_complete"]
    saved = work / "evidence/pair"
    pack(work / "games", work / "records", saved, cases=(role,))
    label = f"ubuntu-{case}-{role}"
    prepare(saved, label, output)
    if role == "trial" and study.resolve() == HERE:
        report = trace(work / "games" / role, package, plan["seconds"], watch_return=True)
        (output / (label + "-trace.json")).write_text(json.dumps(report, indent=2) + "\n")
    print(label, audit["pictured_peak"]["score"], audit["matched_actions"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("work", type=Path)
    cli.add_argument("case")
    cli.add_argument("role", choices=("parent", "trial"))
    cli.add_argument("output", type=Path)
    cli.add_argument("--study", type=Path, default=HERE)
    collect(**vars(cli.parse_args()))
