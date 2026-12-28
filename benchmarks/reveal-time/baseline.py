"""Find the previous player's extra wait on the verified 20 Hz camera from issue 371."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def measure(earlier, camera, replay):
    report = earlier / "comparison.json"
    assert sha256(report.read_bytes()).hexdigest() == "0f9fa8577d13d8071a9c7c4f500958900d3292a0be94afecf07914424d8500de"
    card = read(report)["games"]["field"]["trial"]
    original = read(replay)
    assert original["notebook"] == card["notebook"] == "197b1914999e7a90d29b3bc59bdc038b62f7d917918ff3003c509b8301d1efcd"
    assert original["games"]["field"]["matching_actions"] == card["steps"] == 99
    assert original["games"] == read(earlier / "local-replay.json")["games"]
    for name, key in card["evidence"].items():
        assert sha256((camera / name).read_bytes()).hexdigest() == key
    images = {round(t * 20): key for row in read(camera / "pictures.json") for t, key in row["recent"]}
    assert sorted(images) == list(range(1, 397))
    for key in set(images.values()):
        assert sha256((camera / "pictures" / (key + ".jpg")).read_bytes()).hexdigest() == key
    turns = {t["frame"]: t for t in map(json.loads, (camera / "turns.jsonl").read_bytes().splitlines())}
    clicks = card["outcome"]["actions"]
    gaps = []
    for click, following in zip(clicks, clicks[1:]):
        tick = click["request"]
        assert click["frame"] == tick + 6 and following["request"] == tick + 12
        assert turns[tick + 4]["tool"] == turns[tick + 8]["tool"] == "skip"
        assert turns[tick + 12]["tool"] == "click" and images[tick + 12] == images[tick + 8]
        stable = all(images[tick + i] == click["after"] for i in (6, 7, 8))
        gaps.append(dict(request=tick, visible=tick + 6, repeated=stable,
                         waiting=tick + 8, next_click=tick + 12, target=turns[tick + 12]["params"]))
    assert len(gaps) == 31 and not gaps[0]["repeated"] and all(g["repeated"] for g in gaps[1:])
    return dict(notebook=card["notebook"], calls=len(turns), images=len(images), safe_clicks=len(clicks),
                repeated=sum(g["repeated"] for g in gaps), first_reveal=clicks[0]["frame"], gaps=gaps)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("earlier", "camera", "replay", "output"):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    if not __debug__:
        cli.error("Enable Python assertions")
    result = measure(args.earlier, args.camera, args.replay)
    with args.output.open("x") as out:
        print(json.dumps(result, indent=2), file=out)
    print(result["repeated"], "of", len(result["gaps"]), "intervals with three matching pictures")
