"""Verify the active registry links and the short maze played from each after qualification."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def snapshot(project, host, selected, rebuilt=None):
    registry = project / "runs/verified-notebooks"
    current = registry / "current.ipynb"
    value = digest(current)
    prefix = "long-trail" if selected else "growing-trail"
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


def check():
    from circuits import circuit

    choice = json.loads((HERE / "qualification.json").read_bytes())
    frozen = json.loads((HERE / "identity.json").read_bytes())
    promoted = choice["selection_supported"]
    selected = frozen["candidate"] if promoted else frozen["parent"]
    module = frozen["module"] if promoted else frozen["parent_module"]
    proof = (HERE if promoted else HERE.parent) / "qualification.json"
    hosts = {}
    for host in ("mac", "linux"):
        data = json.loads((HERE / "selected" / (host + ".json")).read_bytes())
        receipt = data["receipt"]
        assert receipt["host"] == host and receipt["qualification_sha256"] == digest(
            proof
        )
        assert data["current"] == receipt["notebook"] == selected
        assert data["target"] == receipt["target"] == f"by-sha256/{selected}.ipynb"
        assert data["prior"] == receipt["previous"] and receipt["module"] == module
        if promoted:
            assert data["prior"] == frozen["parent"] and data["rebuilt"] == selected
        report, rows = circuit(
            HERE / "selected" / (host + ".tar.xz"), selected, {"blarglike"}, 6
        )
        assert (
            report["served"]["growing_trail"] == module
            and report["served"]["agent"] == frozen["agent"]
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
    args = p.parse_args()
    if args.snapshot:
        project, host = args.snapshot
        assert host in ("mac", "linux")
        output = snapshot(Path(project), host, args.promoted, args.rebuilt)
    else:
        output = check()
    print(json.dumps(output, indent=2))
