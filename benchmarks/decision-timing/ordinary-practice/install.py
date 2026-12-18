"""Install the qualified practice runner and its tests using this host's original source hashes."""

import argparse
import fcntl
import json
import os
import shutil
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory


def digest(path):
    return sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def install(project, root, host, *, check=False):
    ids = json.loads((root / "identity.json").read_bytes())
    q = json.loads((root / "qualification.json").read_bytes())
    assert q["notebook"] == ids["notebook"] and q["suites"][host] > 0
    for name in ("mac-witness", "mac-release-witness", "linux-witness"):
        for game in q["games"][name].values():
            assert (
                game["errors"] == 0
                and game["turns"]
                == game["independent"]["turns"]
                == game["clocks"]["paired"]
            )
    profile = ids["hosts"][host]
    sources = [
        (
            name,
            root / "release" / host / name,
            profile["previous"][name],
            profile["release"][name],
        )
        for name in ("practice_timing.py", "practice_notebook.py")
    ]
    sources.append(
        (
            "tests/test_reply_clocks.py",
            root / "test_reply_clocks.py",
            None,
            ids["test_sha256"],
        )
    )
    registry = project / "runs/verified-notebooks"
    with (
        (registry / ".qualify.lock").open("a") as lock,
        TemporaryDirectory(dir=project) as tmp,
    ):
        fcntl.flock(lock, fcntl.LOCK_EX)
        link = registry / "current.ipynb"
        assert digest(link) == ids["notebook"]
        participant = digest(project / "agent.py")
        temp = Path(tmp)
        files = []
        for index, (name, source, original, selected) in enumerate(sources):
            target = project / name
            assert not target.is_symlink() and digest(target) in (original, selected)
            assert digest(source) == selected
            staged = temp / f"new-{index}"
            shutil.copy2(source, staged)
            previous = None
            if target.is_file():
                previous = temp / f"old-{index}"
                shutil.copy2(target, previous)
                staged.chmod(target.stat().st_mode & 0o777)
            files.append((target, staged, previous))
        if not check:
            changed = []
            try:
                for target, staged, previous in files:
                    os.replace(staged, target)
                    changed.append((target, previous))
                assert all(
                    digest(project / name) == selected
                    for name, _, _, selected in sources
                )
            except BaseException:
                for target, previous in reversed(changed):
                    if previous is None:
                        target.unlink()
                    else:
                        os.replace(previous, target)
                raise
        assert (
            digest(link) == ids["notebook"]
            and digest(project / "agent.py") == participant
        )
        return {
            "host": host,
            "check": check,
            "notebook": ids["notebook"],
            "notebook_target": str(link.readlink()) if link.is_symlink() else None,
            "editable_participant": participant,
            "qualification_sha256": digest(root / "qualification.json"),
            "installed": {name: digest(project / name) for name, _, _, _ in sources},
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("host", choices=("linux", "mac"))
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    print(
        json.dumps(
            install(args.project, args.root, args.host, check=args.check), indent=2
        )
    )
