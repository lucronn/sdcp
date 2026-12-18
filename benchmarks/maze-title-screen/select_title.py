"""Install only the measured notebook validated by both recorded four-game circuits."""

import argparse
import fcntl
import json
import os
import shutil
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory


def digest(data):
    return sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def select(project, notebook, proof, run, host, dry_run=False):
    ids = read(proof / "identity.json")
    outcome = read(proof / "selection.json")
    assert outcome["qualified"] and outcome["notebook"] == ids["candidate"]
    for data in outcome["hosts"].values():
        assert (
            data["suite_ok"]
            and data["through_first_arrow_cheaper"]
            and data["maintained_scores"]
        )
        assert data["complete_games"] and data["identical_controls_and_pictures"]
        assert (
            data["opening_at_least_half_cheaper"]
            and data["circuit"]["decision_count"] == 296
            and data["circuit"]["clean"]
        )
    return install_verified(
        project,
        notebook,
        ids,
        proof / "selection.json",
        run,
        host,
        dry_run,
        outcome["hosts"][host]["tests"],
        "maze-title",
    )


def install_verified(
    project,
    notebook,
    ids,
    evidence,
    run,
    host,
    dry_run,
    tests,
    family,
    *,
    game_seconds=15,
    extra_sources=None,
):
    """Install the exact tested bytes under the project registry lock."""
    payload = notebook.read_bytes()
    assert digest(payload) == ids["candidate"]
    cell = next(cell for cell in json.loads(payload)["cells"] if cell["id"] == "agent")
    text = "".join(cell["source"])
    magic, source = text.split("\n", 1)
    source = source.encode()
    assert magic == "%%writefile agent.py" and digest(source) == ids["candidate_agent"]
    assert (run / "notebook/agent.py").read_bytes() == source
    assert read(run / "notebook/listening.json")["notebook_sha256"] == ids["candidate"]
    episodes = read(run / "practice.json")["episodes"]
    assert len(episodes) == 4 and {e["game"] for e in episodes} == {
        "blarglike",
        "asteroid_capitalist",
        "off_line",
        "cavebots",
    }
    assert game_seconds > 0 and game_seconds * 5 == int(game_seconds * 5)
    assert all(
        e["steps"] == game_seconds * 5 - 1
        and e["game_s"] == game_seconds
        and e["wall_capped_s"] is None
        and e["refused"] == e["agent_errors"] == e["dropped"] == 0
        and (e["notebook_sha256"], e["source_sha256"])
        == (ids["candidate"], ids["candidate_agent"])
        for e in episodes
    )
    registry = project / "runs/verified-notebooks"
    current = registry / "current.ipynb"
    relative = Path("by-sha256") / (ids["candidate"] + ".ipynb")
    receipt = {
        "host": host,
        "notebook_sha256": ids["candidate"],
        "source_sha256": ids["candidate_agent"],
        "previous": ids["selected"],
        "evidence_sha256": digest(evidence.read_bytes()),
        "suite": tests,
        "circuit_turns": sum(e["steps"] for e in episodes),
    }
    with (
        (registry / ".qualify.lock").open("a") as lock,
        TemporaryDirectory(dir=registry) as directory,
    ):
        fcntl.flock(lock, fcntl.LOCK_EX)
        assert current.is_symlink() and current.readlink().parent == relative.parent
        assert digest(current.read_bytes()) in (ids["selected"], ids["candidate"])
        sources = dict(extra_sources or {})
        if host == "mac":
            sources["agent.py"] = (
                ids["selected_agent"],
                ids["candidate_agent"],
                source,
            )
        for name, (previous_hash, next_hash, content) in sources.items():
            assert Path(name).name == name and digest(content) == next_hash
            assert digest((project / name).read_bytes()) in (previous_hash, next_hash)
        if extra_sources:
            receipt["companion_sources"] = {
                name: entry[1] for name, entry in extra_sources.items()
            }
        if dry_run:
            return dict(preflight=True, **receipt)
        temp = Path(directory)
        archive = registry / relative
        if not archive.exists():
            (temp / "notebook").write_bytes(payload)
            os.replace(temp / "notebook", archive)
        assert archive.read_bytes() == payload
        folder = registry / "qualifications" / ids["candidate"]
        folder.mkdir(parents=True, exist_ok=True)
        (temp / "receipt").write_text(json.dumps(receipt, indent=2) + "\n")
        (temp / "link").symlink_to(relative)
        receipt_path = folder / (family + "-" + host + ".json")
        replacements = []
        for name, (_, _, content) in sources.items():
            target = project / name
            pending = temp / ("new-" + name)
            pending.write_bytes(content)
            pending.chmod(target.stat().st_mode & 0o777)
            replacements.append((pending, target))
        replacements.append((temp / "receipt", receipt_path))
        # The selected link changes last. Keep the previous source and receipt bytes
        # so a failed rename leaves the previous selection usable on retry.
        restored = []
        try:
            for pending, target in replacements:
                backup = None
                if target.exists():
                    backup = temp / ("backup-" + pending.name)
                    shutil.copy2(target, backup)
                os.replace(pending, target)
                restored.append((target, backup))
            os.replace(temp / "link", current)
        except BaseException:
            for target, backup in reversed(restored):
                if backup is None:
                    target.unlink()
                else:
                    os.replace(backup, target)
            raise
        assert digest(current.read_bytes()) == ids["candidate"]
        return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for key in ("project", "notebook", "proof", "run"):
        parser.add_argument(key, type=Path)
    parser.add_argument("host", choices=("mac", "linux"))
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    print(
        json.dumps(
            select(
                args.project, args.notebook, args.proof, args.run, args.host, args.check
            ),
            indent=2,
        )
    )
