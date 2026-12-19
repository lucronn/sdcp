"""Check the active links against the bytes that served each fresh maze game."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def snapshot(project, host):
    registry = project / "runs/verified-notebooks"
    link = registry / "current.ipynb"
    book = digest(link)
    receipt = json.loads(
        (
            registry / "qualifications" / book / f"unfamiliar-paddle-{host}.json"
        ).read_bytes()
    )
    prior = registry / "by-sha256" / (receipt["previous"] + ".ipynb")
    return {
        "link": str(link.readlink()),
        "selected_bytes": book,
        "previous_bytes": digest(prior),
        "receipt": receipt,
    }


def verify():
    from check_circuits import circuit

    registries = json.loads((HERE / "registries.json").read_bytes())
    ids = json.loads((HERE / "short-identity.json").read_bytes())
    proof = HERE / "qualification.json"
    decision = json.loads(proof.read_bytes())
    assert decision["selection_supported"]
    result = {}
    for host, registry in registries.items():
        receipt = registry["receipt"]
        assert registry["selected_bytes"] == receipt["notebook"] == ids["candidate"]
        assert registry["rebuilt_sha256"] == ids["candidate"]
        assert registry["previous_bytes"] == receipt["previous"] == ids["parent"]
        assert (
            registry["link"]
            == receipt["target"]
            == f"by-sha256/{ids['candidate']}.ipynb"
        )
        assert receipt["host"] == host and receipt["qualification_sha256"] == digest(
            proof
        )
        summary, rows = circuit(
            HERE / "selected" / (host + ".tar.xz"), ids["candidate"], {"blarglike"}, 6
        )
        assert (
            summary["served"]["agent"] == ids["agent"]
            and summary["served"]["paddle"] == ids["module"]
        )
        maze = summary["games"]["blarglike"]
        assert not any(maze[k] for k in ("errors", "refused", "dropped"))
        assert maze["turns"] + maze["missed"] == 29
        first_arrow = next(
            row["frame"]
            for row in rows["blarglike"].values()
            if row["tool"] == "press_key" and row["key"].startswith("Arrow")
        )
        result[host] = {
            "selected": registry["selected_bytes"],
            "previous": registry["previous_bytes"],
            "smoke_game": "blarglike",
            "served": summary["served"],
            "decisions": maze["turns"],
            "scheduled": 29,
            "first_arrow_frame": first_arrow,
            "maze_points": maze["outcome"]["points"],
        }
    assert set(result) == {"linux", "mac"}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--host", choices=["mac", "linux"])
    args = parser.parse_args()
    if bool(args.snapshot) != bool(args.host):
        parser.error("--snapshot and --host go together")
    print(
        json.dumps(
            snapshot(args.snapshot, args.host) if args.snapshot else verify(), indent=2
        )
    )
