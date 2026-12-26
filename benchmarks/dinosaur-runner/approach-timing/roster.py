"""Give the two notebooks identical archived requests from eight other game episodes."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def compare(camera, kit, selected, candidate, output):
    sys.path[:0] = [str(kit), str(selected / "installed"), str(HERE.parents[1] / "unfamiliar-paddle")]
    from camera_replay import camera_turns, episodes, participant
    from kaggle_evaluation.gga_gateway import _parse_action

    output.mkdir()
    pins = json.loads((HERE / "builds.json").read_bytes())
    report = {}
    with ExitStack() as resources:
        clients = []
        for role, package in (("release", selected), ("trial", candidate)):
            client, identity = resources.enter_context(participant(package / "installed", kit, package / "sdcp-contest.ipynb", output / role))
            if identity != pins[role]["notebook"]:
                raise ValueError("The notebook identity differs from its registered build")
            clients.append(client)
        for name, directory, steps in episodes(camera):
            wire, replies = sha256(), sha256()
            count = 0
            for turn, receipt, _, _, request in camera_turns(directory, steps, clients[0].serialize_request):
                actions = []
                for client in clients:
                    result = client.send("predict", request)
                    if not isinstance(result, dict) or not isinstance(result.get("tool"), str) or (result.get("meta") or {}).get("error"):
                        raise RuntimeError(f"Bad reply for {name} frame {turn['frame']}")
                    actions.append(_parse_action(result))
                if actions[0] != actions[1]:
                    raise ValueError(f"Different controls for {name} frame {turn['frame']}")
                wire.update(bytes.fromhex(receipt["wire_sha256"]))
                replies.update(json.dumps(actions[0], sort_keys=True, separators=(",",":")).encode() + b"\n")
                count += 1
            if count != steps or count != 149:
                raise ValueError(f"An incomplete episode was replayed for {name}")
            report[name] = {"identical_actions": count, "requests_sha256": wire.hexdigest(), "actions_sha256": replies.hexdigest()}
    if len(report) != 8:
        raise ValueError("Expected all eight mixed-camera episodes")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("camera", "kit", "selected", "candidate", "output"):
        parser.add_argument(name, type=lambda s: Path(s).resolve())
    args = parser.parse_args()
    print(json.dumps(compare(**vars(args)), indent=2))
