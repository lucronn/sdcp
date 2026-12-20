"""Verify the active registry links and the short maze played from each after qualification."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def snapshot(project, host, prefix, rebuilt=None):
    registry = project / "runs/verified-notebooks"
    current = registry / "current.ipynb"
    value = digest(current)
    receipt = json.loads(
        (registry / "qualifications" / value / f"{prefix}-{host}.json").read_bytes()
    )
    assert current.readlink() == Path(receipt["target"])
    return dict(
        current=value,
        target=str(current.readlink()),
        receipt=receipt,
        prior=digest(registry / "by-sha256" / (receipt["previous"] + ".ipynb")),
        rebuilt=digest(rebuilt) if rebuilt else None,
    )


def check(
    study=HERE,
    previous=HERE.parent,
    *,
    module_name="growing_trail",
    identity_file="identity.json",
):
    from circuits import circuit

    choice = json.loads((study / "qualification.json").read_bytes())
    frozen = json.loads((study / identity_file).read_bytes())
    promoted = choice["selection_supported"]
    selected = frozen["candidate"] if promoted else frozen["parent"]
    module = frozen["module"] if promoted else frozen.get("parent_module")
    if module is None:
        module = json.loads((previous / "identity.json").read_bytes())["module"]
    agent = frozen["agent"] if promoted else frozen.get("parent_agent", frozen["agent"])
    proof = (study if promoted else previous) / "qualification.json"
    hosts = {}
    for host in ("mac", "linux"):
        data = json.loads((study / "selected" / (host + ".json")).read_bytes())
        receipt = data["receipt"]
        assert receipt["host"] == host and receipt["qualification_sha256"] == digest(
            proof
        )
        assert data["current"] == receipt["notebook"] == selected
        assert data["target"] == receipt["target"] == f"by-sha256/{selected}.ipynb"
        assert data["prior"] == receipt["previous"] and receipt["module"] == module
        if promoted or data["rebuilt"] is not None:
            assert data["rebuilt"] == selected
        if promoted:
            assert data["prior"] == frozen["parent"]
        report, rows = circuit(
            study / "selected" / (host + ".tar.xz"), selected, {"blarglike"}, 6
        )
        assert (
            report["served"][module_name] == module
            and report["served"]["agent"] == agent
        )
        maze = report["games"]["blarglike"]
        assert maze["turns"] + maze["missed"] == 29 and not any(
            maze[k] for k in ("refused", "errors", "dropped")
        )
        first = next(
            r["frame"]
            for r in rows["blarglike"].values()
            if r["tool"] == "press_key" and r.get("key", "").startswith("Arrow")
        )
        hosts[host] = dict(
            served=selected,
            maze_points=maze["outcome"]["points"],
            first_arrow_frame=first,
            turns=maze["turns"],
            scheduled=29,
        )
    return dict(promoted=promoted, active_notebook=selected, hosts=hosts)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--snapshot", nargs=2, metavar=("PROJECT", "HOST"))
    p.add_argument("--promoted", action="store_true")
    p.add_argument("--rebuilt", type=Path)
    studies = p.add_mutually_exclusive_group()
    studies.add_argument(
        "--vacated", action="store_true", help="Verify the vacated-square selection"
    )
    studies.add_argument(
        "--pockets", action="store_true", help="Verify the follow-up space check"
    )
    args = p.parse_args()
    if args.snapshot:
        project, host = args.snapshot
        assert host in ("mac", "linux")
        selected, retained = (
            ("pocket-trail", "long-trail")
            if args.pockets
            else ("long-trail", "growing-trail")
        )
        if args.vacated:
            selected, retained = "vacated-trail", "long-trail"
        output = snapshot(
            Path(project), host, selected if args.promoted else retained, args.rebuilt
        )
    elif args.vacated:
        output = check(HERE.parent / "vacated", HERE)
    else:
        output = check(HERE.parent / "pockets", HERE) if args.pockets else check()
    print(json.dumps(output, indent=2))
