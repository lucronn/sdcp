"""Read the camera checks, ordinary public-game circuits and private notebook save."""
import json
from pathlib import Path
import sys


def read(path):
    return json.loads(path.read_bytes())


def correct_labels(results):
    first = read(results / "mac-correct.json")
    roles = ("selected", "trial")
    if all(first[role]["complete"] for role in roles):
        return first, "mac-correct.json"
    retry = read(results / "mac-correct-repeat.json")
    for role in roles:
        for field in ("notebook", "seed", "viewport", "opening"):
            if first[role][field] != retry[role][field]:
                raise ValueError(f"Correct-label repeat changed {role} {field}")
    return retry, "mac-correct-repeat.json"


def decision(results):
    challenges = ("exchanged", "handoff", "late")
    cases = {name: read(results / f"mac-{name}.json") for name in challenges}
    cases["correct"], correct_record = correct_labels(results)
    linux = read(results / "ubuntu-handoff.json")
    hosts = {name: read(results / f"stock-{name}.json") for name in ("mac", "ubuntu")}
    replayed = read(results / "kaggle-check.json")["replayed_controls"]
    repeat = read(results / "repeat.json")
    tests = {
        "mac_courts": all(case["passed"] for case in cases.values()),
        "ubuntu_handoff": linux["passed"],
        "public_circuits": all(host["passed"] and host["kit_files"] == 102 for host in hosts.values()),
        "ubuntu_save_layouts": hosts["ubuntu"]["save_layouts"] == ["flat", "nested"],
        "returned_notebook": replayed == dict.fromkeys(challenges, 299),
        "fresh_repeat": repeat["matching_moves"] == 299 and repeat["matching_pictures"] == 1196,
    }
    return {
        "eligible": all(tests.values()),
        "checks": tests,
        "scored_correct_labels": correct_record,
        "matching_standard_moves": {
            name: sum(game["matching_controls"] for game in host["games"].values())
            for name, host in hosts.items()
        },
        "matching_returned_controls": sum(replayed.values()),
        "repeat": repeat,
    }


if __name__ == "__main__":
    folder, output = map(Path, sys.argv[1:])
    result = decision(folder)
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(result)
