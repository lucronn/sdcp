"""Count the trial's shield decisions by replaying only the public game photographs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def measure(root, name, agent):
    folder = root / name
    pilot = agent.Agent()
    packets = json.loads((folder / "pictures.json").read_bytes())
    rows = list(map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines()))
    original = agent.wave_crosses_pickup
    considered, deferred = [], []

    def observe(ship, pickup, dashes):
        crosses = original(ship, pickup, dashes)
        considered.append(seconds)
        if crosses:
            deferred.append(seconds)
        return crosses

    prior, info = -1, {}
    with patch.object(agent, "wave_crosses_pickup", observe):
        for packet, row in zip(packets, rows, strict=True):
            seconds = packet["seconds"]
            info.update(packet.get("info") or {})
            jpeg = (root / "pictures" / (packet["image"] + ".jpg")).read_bytes()
            assert sha256(jpeg).hexdigest() == row["image_sha256"]
            choice = pilot.choose(jpeg, info, consecutive=.15 <= seconds - prior <= .25)
            if row["tool"] == "click":
                assert choice.reason == "Play" and not choice.keys
            elif row["tool"] == "sequence":
                assert all(s.get("keys") == list(choice.keys) for s in row["params"]["steps"])
            else:
                assert row["tool"] == "skip" and not choice.keys
            prior = seconds
    return dict(matching_movement_requests=len(rows), turns_with_shield_considered=len(considered),
                turns_with_shield_deferred=deferred)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("evidence", type=Path)
    cli.add_argument("source", type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    import agent

    values = {name: measure(args.evidence, name, agent)
              for name in ("calibration-detour", "A-trial", "B-trial", "linux-B-trial")}
    receipt = HERE / "pickups.json"
    if args.write:
        receipt.write_text(json.dumps(values, indent=2) + "\n")
    else:
        assert json.loads(receipt.read_bytes()) == values
    print(values)
