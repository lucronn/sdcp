"""Check the selected notebook on both hosts against the recorded release decision."""

from hashlib import sha256
import json
import re

from qualification import qualify
from verify import HERE, read


def selection():
    proof = HERE / "qualification.json"
    report = qualify()
    assert report == read(proof)
    ids = read(HERE / "identity.json")
    installed = report["selection_supported"]
    expected = ids["candidate" if installed else "parent"]
    hosts = {}
    for host in ("mac", "linux"):
        before = read(HERE / (host + "-native.json"))
        after = read(HERE / (host + "-installed.json"))
        assert before["registry"] == ids["parent"] and after["registry"] == expected
        assert {k: v for k, v in before.items() if k != "registry"} == {
            k: v for k, v in after.items() if k != "registry"
        }
        if installed:
            receipt = read(HERE / (host + "-registry.json"))
            assert (receipt["host"], receipt["previous"], receipt["notebook"]) == (
                host,
                ids["parent"],
                expected,
            )
            assert (
                receipt["source"] == ids["agent"] and receipt["module"] == ids["module"]
            )
            assert (
                receipt["qualified_sample_turns"] == 596
                and receipt["project_tests"] == 407
            )
            assert (
                receipt["qualification_sha256"]
                == sha256(proof.read_bytes()).hexdigest()
            )
            if host == "mac":
                assert set(receipt["updated_project_sources"]) == {
                    "build_submission.py",
                    "flood_puzzle.py",
                }
        hosts[host] = after["registry"]
    if installed:
        rebuild = read(HERE / "editable-build.json")
        assert (
            rebuild["notebook"] == expected
            and rebuild["builder"] == read(HERE / "builds.json")["builder_after"]
            and rebuild["flood"] == ids["module"]
        )
        suite = (HERE / "editable-suite.txt").read_text().rstrip()
        assert suite.endswith("OK") and re.search(r"Ran 407 tests in ", suite)
    return dict(
        installed=installed,
        selected=expected,
        hosts=hosts,
        failed_checks=[key for key, value in report["criteria"].items() if not value],
    )


if __name__ == "__main__":
    print(json.dumps(selection(), indent=2))
