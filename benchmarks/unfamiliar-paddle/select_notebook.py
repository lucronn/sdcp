"""Install a qualified, tested notebook under the contest registry lock."""

import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def register(project, notebook, staged, circuit, proof, host, preview):
    ids = read(proof / "short-identity.json")
    decision = read(proof / "qualification.json")
    assert decision["selection_supported"] and all(decision["criteria"].values())
    assert ids["candidate"] == decision["candidate"] == digest(notebook)
    registry = project / "runs/verified-notebooks"
    current = registry / "current.ipynb"
    target = Path("by-sha256") / (ids["candidate"] + ".ipynb")
    actual = read(circuit / "practice.json")
    assert (
        actual["notebook_sha256"] == ids["candidate"]
        and actual["source_sha256"] == ids["agent"]
    )
    assert (
        read(circuit / "notebook/listening.json")["notebook_sha256"] == ids["candidate"]
    )
    assert (
        digest(circuit / "notebook/paddle.py") == ids["module"]
        and digest(circuit / "notebook/agent.py") == ids["agent"]
    )
    assert (
        sum(e["steps"] for e in actual["episodes"])
        == decision["hosts"][host]["all_game_turns"][1]
    )
    stage = read(proof / "stage.json")
    assert stage["rebuilt_notebook"] == ids["candidate"]
    expected = {
        "agent.py": ids["agent"],
        "paddle.py": ids["module"],
        "build_submission.py": stage["builder_after"],
    }
    assert all(digest(staged / name) == value for name, value in expected.items())
    parents = {
        "agent.py": read(proof / "circuits.json")[host]["control"]["served"]["agent"],
        "paddle.py": None,
        "build_submission.py": stage["builder_before"],
    }
    with (registry / ".qualify.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        old = digest(current)
        assert old in (ids["parent"], ids["candidate"]) and current.readlink() == Path(
            "by-sha256"
        ) / (old + ".ipynb")
        assert digest(registry / target) in (None, ids["candidate"])
        source_files = {}
        if host == "mac":
            assert all(
                not (project / k).is_symlink()
                and digest(project / k) in (parents[k], expected[k])
                for k in expected
            )
            source_files = {
                k: staged / k for k in ("paddle.py", "agent.py", "build_submission.py")
            }
        receipt = dict(
            host=host,
            previous=ids["parent"],
            notebook=ids["candidate"],
            source=ids["agent"],
            module=ids["module"],
            target=str(target),
            qualified_sample_turns=sum(e["steps"] for e in actual["episodes"]),
            project_tests=decision["hosts"][host]["tests"],
            qualification_sha256=digest(proof / "qualification.json"),
            updated_project_sources=list(source_files),
            editable_agent_sha256=ids["agent"]
            if source_files
            else digest(project / "agent.py"),
        )
        if preview:
            return receipt
        with TemporaryDirectory(dir=registry) as scratch:
            tmp = Path(scratch)
            if not (registry / target).exists():
                shutil.copyfile(notebook, tmp / "payload")
                os.replace(tmp / "payload", registry / target)
            assert digest(registry / target) == ids["candidate"]
            folder = registry / "qualifications" / ids["candidate"]
            folder.mkdir(exist_ok=True)
            (tmp / "receipt").write_text(json.dumps(receipt, indent=2) + "\n")
            (tmp / "link").symlink_to(target)
            writes = []
            for name, source in source_files.items():
                shutil.copyfile(source, tmp / name)
                dest = project / name
                (tmp / name).chmod(
                    dest.stat().st_mode & 0o777 if dest.exists() else 0o644
                )
                writes.append((tmp / name, dest))
            writes.append(
                (tmp / "receipt", folder / ("unfamiliar-paddle-" + host + ".json"))
            )
            changed = []
            try:
                for file, dest in writes:
                    backup = None
                    if dest.exists():
                        backup = tmp / ("old-" + file.name)
                        shutil.copy2(dest, backup)
                    os.replace(file, dest)
                    changed.append((dest, backup))
                os.replace(tmp / "link", current)
            except BaseException:
                for dest, backup in reversed(changed):
                    if backup is None:
                        dest.unlink()
                    else:
                        os.replace(backup, dest)
                raise
        assert digest(current) == ids["candidate"]
        return receipt


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("project", "notebook", "staged", "circuit", "proof"):
        p.add_argument(arg, type=Path)
    p.add_argument("host", choices=["mac", "linux"])
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    print(
        json.dumps(
            register(
                a.project, a.notebook, a.staged, a.circuit, a.proof, a.host, a.check
            ),
            indent=2,
        )
    )
