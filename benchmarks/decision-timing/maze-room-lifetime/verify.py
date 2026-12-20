"""Rebuild the notebook, replay both query streams and check the release receipts."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from build import PARENT, build
from capture import BOARDS
from check import HERE, qualification, read
from paired import materialize


def verify():
    ids = read(HERE / "identity.json")
    recorded = read(HERE / "qualification.json")
    assert qualification() == recorded
    if recorded["selection_supported"]:
        selected, agent = ids["candidate"], ids["agent"]
    else:
        selected, agent = ids["parent"], ids["parent_agent"]
    for host in ("mac", "linux"):
        native = read(HERE / (host + "-build.json"))
        assert native["registry"] == selected and native["registry_agent"] == agent
        assert (
            native["native_notebook"] == ids["candidate"]
            and native["native_agent"] == ids["agent"]
        )
        if host == "mac":
            assert native["editable_agent"] == agent
        if recorded["selection_supported"]:
            registration = read(HERE / (host + "-registry.json"))
            assert (
                registration["host"] == host
                and registration["previous"] == ids["parent"]
            )
            assert (
                registration["notebook"] == selected and registration["source"] == agent
            )
            assert (
                registration["qualified_sample_turns"] == 596
                and registration["project_tests"] == 394
            )
            assert (
                registration["qualification_sha256"]
                == sha256((HERE / "qualification.json").read_bytes()).hexdigest()
            )
    with TemporaryDirectory() as directory:
        temp = Path(directory)
        trial = temp / "candidate.ipynb"
        assert build(PARENT, trial) == ids
        if recorded["selection_supported"]:
            assert trial.read_bytes() == (HERE / "selected.ipynb").read_bytes()
        for role, notebook in (("parent", PARENT), ("candidate", trial)):
            runtime = temp / role
            materialize(notebook, runtime, temp)
            for board in BOARDS:
                observed = json.loads(
                    subprocess.check_output(
                        [
                            sys.executable,
                            HERE / "measure.py",
                            runtime,
                            HERE / (board + ".json.gz"),
                            "memory",
                        ]
                    )
                )
                previous = read(HERE / "mac-pairs.json")["roles"][role]["diagnostics"][
                    board
                ]["memory"]
                for key in (
                    "agent",
                    "rooms",
                    "hits",
                    "active",
                    "evictions",
                    "samples",
                    "retired_before_collection",
                    "retired_after_collection",
                ):
                    assert observed[key] == previous[key], (board, role, key)
            env = dict(os.environ, PYTHONPATH=str(runtime))
            reference = HERE.parent / "decision-thread-gc/maze-passages/room_scores.py"
            subprocess.run([sys.executable, reference], env=env, check=True)
            if role == "candidate":
                subprocess.run(
                    [sys.executable, "-m", "unittest", "test_lifetime"],
                    cwd=HERE,
                    env=env,
                    check=True,
                )
    print(
        "Verified both rebuilt notebooks, exact forecast values, evicted caches, public games and registry selection."
    )


if __name__ == "__main__":
    verify()
