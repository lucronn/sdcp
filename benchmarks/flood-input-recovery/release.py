"""Verify the contest registry on each host against the complete observed qualification."""

import json
from tempfile import TemporaryDirectory
from pathlib import Path

from audit import HERE, PARENT, build, digest, qualification, read


def selection():
    proof = HERE / "qualification.json"
    report = qualification()
    assert report == read(proof)
    ids = read(HERE / "identity.json")
    installed = report["selection_supported"]
    expected = ids["candidate"] if installed else ids["parent"]
    hosts = {}
    for host in ("mac", "linux"):
        old = read(HERE / (host + "-native.json"))
        new = read(HERE / (host + "-installed.json"))
        assert old["registry"] == ids["parent"] and new["registry"] == expected
        assert (
            old["registry_agent"] == ids["parent_agent"]
            and new["registry_agent"] == ids["agent" if installed else "parent_agent"]
        )
        assert new["native_notebook"] == old["native_notebook"] == ids["candidate"]
        if installed:
            receipt = read(HERE / (host + "-registry.json"))
            assert (
                receipt["host"] == host
                and receipt["previous"] == ids["parent"]
                and receipt["notebook"] == expected
            )
            assert (
                receipt["source"] == ids["agent"] and receipt["module"] == ids["module"]
            )
            assert (
                receipt["qualified_sample_turns"] == 596
                and receipt["project_tests"] == report["hosts"][host]["tests"]
            )
            assert receipt["qualification_sha256"] == digest(proof)
        if host == "mac":
            assert new["editable_agent"] == new["registry_agent"]
        hosts[host] = new["registry"]
    with TemporaryDirectory() as folder:
        payload = Path(folder) / "trial.ipynb"
        assert build(payload) == ids and digest(PARENT) == ids["parent"]
        assert payload.read_bytes() == (HERE / "candidate.ipynb").read_bytes()
    return dict(installed=installed, expected_notebook=expected, hosts=hosts)


if __name__ == "__main__":
    print(json.dumps(selection(), indent=2))
