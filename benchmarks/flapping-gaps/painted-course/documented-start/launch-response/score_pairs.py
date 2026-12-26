"""Reconstruct the exact organizer requests and read photographed scores in every pair."""
from pathlib import Path
from hashlib import sha256
import json
import sys
from trials import BENCH, CASES, HERE, STUDY, load

sys.path.insert(0, str(STUDY))
from audit import score, split, templates


def audit(root, calibration, sdk, *, cases=CASES):
    sys.path[:0] = [str(sdk), str(BENCH/"unfamiliar-paddle")]
    from kaggle_evaluation.core.relay import Client
    serialize = Client("127.0.0.1").serialize_request
    refs = templates(calibration)
    result = {}
    for name,day,salt,_ in cases:
        pair = {}
        for role,study in (("parent",HERE.parent),("revised",HERE)):
            folder = root/f"{name}-{role}"
            info = load(folder/"practice.json")
            if (info["practice_date"],info["practice_seed_salt"],info["notebook_sha256"]) != (
                    day,salt,load(study/"package.json")["notebook"]):
                raise ValueError(f"Incorrect {name} {role} input")
            pair[role] = score(folder,refs,serialize)
        a,b = pair["parent"],pair["revised"]
        if a[0]["seed"] != b[0]["seed"] or a[2][1] != b[2][1]:
            raise ValueError(f"Unmatched opening on {name}")
        result[name] = {k:v[0] for k,v in pair.items()}
        result[name]["first_different_action"] = split(a,b)
        result[name]["identical_camera_frames"] = sum(a[2].get(i)==v for i,v in b[2].items())
        result[name]["opening_jpeg"] = a[2][1]
    return result


if __name__ == "__main__":
    print(json.dumps(audit(*map(Path,sys.argv[1:])),indent=2))
