"""Inspect the selected registry links and verify the fresh games they served."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def snapshot(project, host, rebuilt):
    root = project / "runs/verified-notebooks"
    link = root / "current.ipynb"
    book = digest(link)
    receipt = json.loads(
        (root / "qualifications" / book / f"growing-trail-{host}.json").read_bytes()
    )
    return dict(
        link=str(link.readlink()),
        current=book,
        previous=digest(root / "by-sha256" / (receipt["previous"] + ".ipynb")),
        rebuilt=digest(rebuilt),
        receipt=receipt,
    )


def verify():
    sys.path.insert(0, str(HERE.parent / "unfamiliar-paddle"))
    from check_circuits import circuit

    ids = json.loads((HERE / "early-identity.json").read_bytes())
    result = {}
    for host in ("mac", "linux"):
        registry = json.loads((HERE / "selected" / (host + ".json")).read_bytes())
        receipt = registry["receipt"]
        assert (
            receipt["qualification_sha256"] == digest(HERE / "qualification.json")
            and receipt["host"] == host
        )
        assert (
            registry["current"]
            == registry["rebuilt"]
            == receipt["notebook"]
            == ids["candidate"]
        )
        assert registry["previous"] == receipt["previous"] == ids["parent"]
        assert (
            registry["link"]
            == receipt["target"]
            == f"by-sha256/{ids['candidate']}.ipynb"
        )
        summary, rows = circuit(
            HERE / "selected" / (host + ".tar.xz"), ids["candidate"], {"blarglike"}, 6
        )
        assert (
            summary["served"]["growing_trail"] == ids["module"]
            and summary["served"]["agent"] == ids["agent"]
        )
        maze = summary["games"]["blarglike"]
        assert maze["turns"] + maze["missed"] == 29 and not any(
            maze[key] for key in ("errors", "dropped", "refused")
        )
        first_arrow = next(
            r["frame"]
            for r in rows["blarglike"].values()
            if r["tool"] == "press_key" and r.get("key", "").startswith("Arrow")
        )
        result[host] = dict(
            installed=registry["current"],
            previous=registry["previous"],
            game="blarglike",
            turns=maze["turns"],
            scheduled=29,
            first_arrow_frame=first_arrow,
            maze_points=maze["outcome"]["points"],
        )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", nargs=3, metavar=("PROJECT", "HOST", "REBUILT"))
    args = parser.parse_args()
    if args.snapshot:
        project, host, book = args.snapshot
        assert host in ("linux", "mac")
        answer = snapshot(Path(project), host, Path(book))
    else:
        answer = verify()
    print(json.dumps(answer, indent=2))
