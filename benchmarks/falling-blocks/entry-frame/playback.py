"""Replay both installed controllers and count uses of the entry reader."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

from replay import HERE, load, packets


def game(path, role, module):
    reads, recovered, pairs, unmatched = [], [], [], []
    if role == "trial":
        entry = module.missed_entry

        def track(obs, *args):
            reads.append(obs.frame)
            result = entry(obs, *args)
            if result is not None:
                recovered.append(obs.frame)
            return result

        module.missed_entry = track

    player = None
    count = 0
    for obs, logged in packets(path):
        if player is None:
            keys = module.block_keys(obs.info["controls"], obs.info["description"])
            player = module.BlockPlayer(keys)
        action = player.decide(obs)
        if action != logged:
            unmatched.append(obs.frame)
        if action[0] == "sequence":
            pairs.append(obs.frame)
        count += 1
    if role == "trial":
        module.missed_entry = entry
    return dict(archive_sha256=sha256(path.read_bytes()).hexdigest(), replies=count,
                unmatched=unmatched, pair_count=len(pairs), entry_checks=reads, recovered=recovered)


def replay(selected, trial, folder):
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    sys.path.insert(0, str(selected))
    records = {}
    for role, root in (("selected", selected), ("trial", trial)):
        assert sha256((root / "falling_blocks.py").read_bytes()).hexdigest() == protocol["modules"][role]
        module = load(role, root)
        for board in protocol["boards"]:
            label = f"{board}-{role}"
            records[label] = game(folder / f"{label}.tar.xz", role, module)
    return records


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("selected", type=Path)
    parser.add_argument("trial", type=Path)
    parser.add_argument("--folder", type=Path, default=HERE)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = replay(args.selected, args.trial, args.folder)
    if args.check:
        assert report == json.loads((HERE / "controls.json").read_bytes())
    else:
        print(json.dumps(report, indent=2))
    assert not any(r["unmatched"] for r in report.values())
