"""Verify that both registries kept the incumbent after a failed qualification."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def report():
    results = json.loads((HERE / "results.json").read_bytes())
    assert not results["qualifies_for_circuits"]
    assert not results["race_gate"] or not results["generated_gate"]
    parent = results["identity"]["parent"]
    sources = json.loads((HERE / "registries.json").read_bytes())
    assert set(sources) == {"mac", "linux"}
    for pair in sources.values():
        previous = pair["before"]
        assert previous == pair["after"] and previous["notebook"] == parent
        assert (
            previous["selected_modules"]["agent.py"]
            == results["identity"]["parent_agent"]
        )
        assert previous["target"] == f"by-sha256/{parent}.ipynb"
    return {
        "selected": parent,
        "promoted": False,
        "hosts": {name: {"selected": parent} for name in sources},
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
