"""Verify the selected notebook, observer and an ordinary game served from each selected link."""

import json
from hashlib import sha256

from verify import HERE, game_run, read


def check():
    r = read(HERE / "results.json")
    ids = r["identity"]
    installed = read(HERE / "registries.json")
    assert set(installed) == {"mac", "linux"}
    hosts = {}
    for host, data in installed.items():
        before, after = data["before"], data["after"]
        assert (
            before["notebook"] == ids["parent"]
            and before["observer"] == ids["parent_observer"]
        )
        if not r["qualified"]:
            assert before == after
            hosts[host] = {"notebook": after["notebook"], "observer": after["observer"]}
            continue
        assert (
            after["notebook"] == ids["candidate"]
            and after["target"] == f"by-sha256/{ids['candidate']}.ipynb"
        )
        assert (
            after["selected_modules"]["agent.py"] == ids["candidate_agent"]
            and after["observer"] == ids["candidate_observer"]
        )
        if host == "linux":
            assert before["editable"] == after["editable"]
        else:
            assert (
                after["editable"]["agent.py"] == ids["candidate_agent"]
                and data["rebuilt"] == ids["candidate"]
            )
            assert (
                before["editable"] | {"agent.py": ids["candidate_agent"]}
                == after["editable"]
            )
        receipt = data["receipt"]
        assert (
            receipt["host"] == host
            and receipt["notebook_sha256"] == ids["candidate"]
            and receipt["previous"] == ids["parent"]
        )
        assert (
            receipt["circuit_turns"] == 596
            and receipt["evidence_sha256"]
            == sha256((HERE / "results.json").read_bytes()).hexdigest()
        )
        assert receipt["companion_sources"] == {
            "cave_practice_digits.py": ids["candidate_observer"]
        }
        launch = data["launch"]
        assert (
            launch["host"] == host
            and launch["entry"] == "runs/verified-notebooks/current.ipynb"
        )
        assert (
            launch["target"] == after["target"]
            and launch["served_notebook"] == ids["candidate"]
        )
        assert (
            launch["served_agent"] == ids["candidate_agent"]
            and launch["observer"] == ids["candidate_observer"]
        )
        practice_file = HERE / "games" / (host + "-installed") / "practice.json"
        assert (
            sha256(practice_file.read_bytes()).hexdigest() == launch["practice_sha256"]
        )
        games, _ = game_run(ids, host, "installed", 0.5)
        cave = games["cavebots"]
        assert cave["turns"] > 0 and cave["errors"] == 0 and cave["digs"] > 0
        hosts[host] = {
            "notebook": after["notebook"],
            "observer": after["observer"],
            "fresh_practice": cave,
        }
    return {"promoted": r["qualified"], "hosts": hosts}


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
