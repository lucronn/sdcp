"""Repeat the participant tests from rebuilt notebooks and check the native receipts."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory

from build_candidate import build
from build_control import HERE, PARENT


def verify():
    installed = json.loads((HERE / "protocol.json").read_bytes())
    identities = {
        role: json.loads((HERE / (role + ".json")).read_bytes())
        for role in ("candidate", "landing")
    }
    hosts = [
        json.loads((HERE / (name + "-build.json")).read_bytes())
        for name in ("mac", "linux")
    ]
    assert all(
        hosts[0][key] == hosts[1][key]
        for key in ("selected", "selected_agent", "stages")
    )
    receipt = hosts[0]
    decision = json.loads((HERE / "selection.json").read_bytes())
    selected = identities["landing"] if decision["promoted"] else installed
    assert receipt["selected"] == selected["notebook"]
    assert receipt["selected_agent"] == selected["agent"]
    assert receipt["editable_agent"] == selected["agent"]
    if decision["promoted"]:
        qualification = (HERE / "qualification.json").read_bytes()
        for host, native in zip(("mac", "linux"), hosts, strict=True):
            register = json.loads((HERE / (host + "-registry.json")).read_bytes())
            assert (
                register["host"] == host
                and register["previous"] == installed["notebook"]
            )
            assert register["notebook"] == native["selected"] == selected["notebook"]
            assert register["source"] == selected["agent"]
            assert register["target"] == "by-sha256/" + selected["notebook"] + ".ipynb"
            assert (
                register["qualified_sample_turns"] == 596
                and register["project_tests"] == 392
            )
            assert register["qualification_sha256"] == sha256(qualification).hexdigest()
    for role, expected in identities.items():
        assert receipt["stages"][role] == dict(**expected, builder=receipt["builder"])
        landing = role == "landing"
        suite = "landing-suite" if landing else "suite"
        count = 392 if landing else 390
        for host in ("mac", "linux"):
            log = (HERE / f"{host}-{suite}.txt").read_text()
            assert re.search(rf"Ran {count} tests in [\d.]+s\s+OK\s*\Z", log)
        with TemporaryDirectory() as tmp:
            runtime = Path(tmp)
            notebook = runtime / "player.ipynb"
            assert build(PARENT, notebook, landing=landing) == expected
            if landing and decision["promoted"]:
                assert notebook.read_bytes() == (HERE / "selected.ipynb").read_bytes()
            for cell in json.loads(notebook.read_bytes())["cells"]:
                text = "".join(cell["source"])
                if text.startswith("%%writefile "):
                    header, body = text.split("\n", 1)
                    filename = header.removeprefix("%%writefile ")
                    assert Path(filename).name == filename
                    (runtime / filename).write_text(body)
            tests = ["test_short_jump"] + (["test_landing"] if landing else [])
            subprocess.run(
                [sys.executable, "-m", "unittest", *tests],
                cwd=HERE,
                env=dict(os.environ, PYTHONPATH=str(runtime)),
                check=True,
            )


if __name__ == "__main__":
    verify()
