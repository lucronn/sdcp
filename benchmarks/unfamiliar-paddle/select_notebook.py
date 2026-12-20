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


def register(
    project,
    notebook,
    staged,
    circuit,
    proof,
    host,
    preview,
    *,
    identity_file="short-identity.json",
    module="paddle.py",
    stage_file="stage.json",
    receipt_prefix="unfamiliar-paddle",
    circuits_file="circuits.json",
):
    ids = read(proof / identity_file)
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
        digest(circuit / "notebook" / module) == ids["module"]
        and digest(circuit / "notebook/agent.py") == ids["agent"]
    )
    assert (
        sum(e["steps"] for e in actual["episodes"])
        == decision["hosts"][host]["all_game_turns"][1]
    )
    stage = read(proof / stage_file)
    assert stage.get("rebuilt_notebook", stage.get("candidate")) == ids["candidate"]
    expected = {
        "agent.py": ids["agent"],
        module: ids["module"],
        "build_submission.py": stage["builder_after"],
    }
    assert all(digest(staged / name) == value for name, value in expected.items())
    parent_agent = ids.get("parent_agent")
    if parent_agent is None:
        parent_agent = read(proof / circuits_file)[host]["control"]["served"]["agent"]
    parents = {
        "agent.py": parent_agent,
        module: ids.get("parent_module"),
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
            for name, hashes in ids.get("supporting_sources", {}).items():
                assert name == Path(name).name and name not in expected
                assert digest(staged / name) == hashes["candidate"]
                parents[name], expected[name] = hashes["parent"], hashes["candidate"]
            assert all(
                not (project / k).is_symlink()
                and digest(project / k) in (parents[k], expected[k])
                for k in expected
            )
            source_files = {
                k: staged / k
                for k in (module, "agent.py", "build_submission.py", *ids.get("supporting_sources", {}))
                if "parent_module" not in ids or parents[k] != expected[k]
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
                (tmp / "receipt", folder / (receipt_prefix + "-" + host + ".json"))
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
