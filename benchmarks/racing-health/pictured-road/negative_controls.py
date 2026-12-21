"""Replay a driving brief on eight original pictures apiece from four other games."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
SOURCES = {
    "warehouse": "crate-push-20261221/trial",
    "matching cards": "card-pairs-20261221/fruit-trial",
    "2048": "number-merge-full-board-20261221/early",
    "falling blocks": "block-last-column-20261220/mac-candidate",
}


def collect(runs):
    groups = {}
    with tarfile.open(HERE / "other-games.tar.gz", "x:gz") as archive:
        for label, folder in SOURCES.items():
            root = runs / folder
            index = (root / "pictures.json").read_bytes()
            distinct = {}
            for row in json.loads(index):
                distinct.setdefault(row["image"], row["frame"])
            keys = list(distinct)
            assert len(keys) >= 8
            pictures = []
            for i in range(8):
                key = keys[i * (len(keys) - 1) // 7]
                original = root / "pictures" / (key + ".jpg")
                assert sha256(original.read_bytes()).hexdigest() == key
                archive.add(original, arcname=original.name)
                pictures.append(dict(frame=distinct[key], sha256=key))
            groups[label] = dict(source=folder, index_sha256=sha256(index).hexdigest(),
                                 distinct_decision_pictures=len(keys), sampled=pictures)
    (HERE / "other-games.json").write_text(json.dumps(groups, indent=2) + "\n")


def replay(player, kit):
    sys.path[:0] = [str(player.resolve()), str(kit.resolve())]
    from agent import RaceScroll, possible_road_brief, race_action

    assert sha256((player / "agent.py").read_bytes()).hexdigest() == json.loads(
        (HERE / "identity.json").read_bytes())["trial_source"]
    groups = json.loads((HERE / "other-games.json").read_bytes())
    configs = json.loads((HERE / "cases.json").read_bytes())
    assert set(groups) == set(SOURCES)
    keys = set()
    with tarfile.open(HERE / "other-games.tar.gz") as archive:
        for group in groups.values():
            assert len(group["sampled"]) == 8
            for sample in group["sampled"]:
                key = sample["sha256"]
                jpg = archive.extractfile(key + ".jpg").read()
                assert sha256(jpg).hexdigest() == key and key not in keys
                keys.add(key)
                for config in configs.values():
                    assert possible_road_brief(config["controls"].lower(), config["description"].lower())
                    obs = SimpleNamespace(image=jpg, frame=sample["frame"], program=[],
                                          info={**config, "grid_frames": 4})
                    assert race_action(obs, RaceScroll(), require_match=True) is None, (group["source"], key)
    print(f"{len(keys)} distinct original pictures, {len(configs)} compatible briefs, zero racing actions")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("player", type=Path)
    parser.add_argument("kit", type=Path)
    parser.add_argument("--collect", type=Path, metavar="RUNS")
    args = parser.parse_args()
    if args.collect:
        collect(args.collect)
    replay(args.player, args.kit)
