"""Compare the timed and untimed notebooks against the installed public-practice player."""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "unfamiliar-paddle"
sys.path.insert(0, str(PREVIOUS))
from check_circuits import circuit, compare


def check(hosts=("mac", "linux")):
    identities = {
        "control": json.loads((HERE / "protocol.json").read_bytes())["parent"]
    }
    for role, name in (("trial", "identity.json"), ("early", "early-identity.json")):
        identities[role] = json.loads((HERE / name).read_bytes())["candidate"]
    result = {}
    for host in hosts:
        result[host] = {}
        for role, book in identities.items():
            path = HERE / "circuits" / f"{host}-{role}.tar.xz"
            if (host, role) == ("mac", "control"):
                path = PREVIOUS / "circuits/mac-short.tar.xz"
            summary, rows = circuit(path, book)
            if role == "control":
                baseline = rows
                baseline_games = summary["games"]
            else:
                assert all(
                    baseline_games[k]["seed"] == g["seed"]
                    for k, g in summary["games"].items()
                )
                summary["versus_control"] = compare(baseline, rows)
            result[host][role] = summary
    return result


if __name__ == "__main__":
    print(json.dumps(check(tuple(sys.argv[1:]) or ("mac", "linux")), indent=2))
