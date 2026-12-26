"""Run the frozen notebook against the selected Mac and Linux organizer cameras."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from native import BENCH, HERE, load


def replay(root, kit, candidate, out, mac=None):
    sys.path[:0] = [str(kit), str(candidate / "installed"), str(BENCH / "unfamiliar-paddle")]
    from camera_replay import camera_turns, participant
    from kaggle_evaluation.gga_gateway import _parse_action

    previous = load(HERE.parent / "package.json")["notebook"]
    book = candidate / "sdcp-contest.ipynb"
    if sha256(book.read_bytes()).hexdigest() != load(HERE / "package.json")["notebook"]:
        raise ValueError("Notebook changed")
    out.mkdir()
    result = {}
    cases = [(name, root / (name + "-revised")) for name in ("may21", "june7", "june18")]
    if mac is not None:
        cases.extend(("mac-" + name, mac / (name + "-revised")) for name in ("april30", "may9", "may21"))
    for name, folder in cases:
        if load(folder / "practice.json")["notebook_sha256"] != previous:
            raise ValueError("Unexpected reference")
        changes = []
        digest = sha256()
        with participant(candidate / "installed", kit, book, out / name) as (client, _):
            for turn, context, _, _, request in camera_turns(folder, 149, client.serialize_request):
                digest.update(bytes.fromhex(context["wire_sha256"]))
                reply = client.send("predict", request)
                if (reply.get("meta") or {}).get("error"):
                    raise ValueError(f"Prediction failed on {name} at {turn['frame']}")
                action = list(_parse_action(reply))
                if action != [turn["tool"], turn["params"]]:
                    changes.append(dict(frame=turn["frame"], previous=[turn["tool"], turn["params"]], revised=action))
        result[name] = dict(requests=149, changes=changes, ordered_request_sha256=digest.hexdigest())
    return result


if __name__ == "__main__":
    print(json.dumps(replay(*map(Path, sys.argv[1:])), indent=2))
