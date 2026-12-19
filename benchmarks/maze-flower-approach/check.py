"""Check the frozen identities, original July pictures and the three native replay receipts."""
import gzip
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "maze-flower-rescue"


def digest(blob):
    return sha256(blob).hexdigest()


def main():
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert digest((HERE / "approach.patch").read_bytes()) == ids["patch"]
    assert ids["parent"] == json.loads((PARENT / "identity.json").read_bytes())["candidate"]
    native = json.loads((HERE / "native.json").read_bytes())
    parent_run = json.loads(gzip.decompress((PARENT / "july/run.json.gz").read_bytes()))
    assert parent_run["served"] == parent_run["practice"]["notebook_sha256"] == ids["parent"]
    pictures = {p.stem: p for folder in (HERE/"pictures", PARENT/"july/pictures") for p in folder.glob("*.jpg")}
    fork_photo = PARENT / "floor-52/floor-50-turn.jpg"
    pictures[digest(fork_photo.read_bytes())] = fork_photo
    turns = {row["frame"]: row for row in parent_run["turns"]}
    for frame in range(7072,7345,4):
        key = turns[frame]["image_sha256"]
        assert digest(pictures[key].read_bytes()) == key

    modes = {}
    for mode in ("parent", "trial", "shadow"):
        raw = (HERE / (mode + "-replay.json")).read_bytes()
        assert digest(raw) == native["mac"][mode] == native["linux"][mode]
        receipt = json.loads(raw)
        assert receipt["mode"] == mode
        assert receipt["source"] == ids[("parent" if mode == "parent" else "candidate") + "_agent"]
        days = receipt["days"]
        for day, moves in (("april", 2999), ("september", 2997)):
            assert days[day]["recorded"] == days[day]["replay"]["matched"] == moves
            assert days[day]["replay"]["first_changed"] is None and not days[day]["proposed"]
        july = days["july"]
        matched = july["replay"]["matched"]
        assert matched == (1833 if mode == "trial" else 1836)
        if mode == "trial":
            change = july["replay"]
            assert change["first_changed"] == 7336 and change["picture"] == turns[7336]["image_sha256"]
            assert change["selected"] == [turns[7336]["tool"], turns[7336]["params"]] == ["press_key", {"key": "ArrowDown"}]
            assert change["replayed"] == ["press_key", {"key": "ArrowRight"}]
        else:
            assert july["replay"]["first_changed"] is None and july["original_pictures"] == 69
        proposals = [x["frame"] for x in july["proposed"]]
        assert proposals == {"trial":[7336], "shadow":[7336,7344], "parent":[]}[mode]
        modes[mode] = {"april":2999, "september":2997, "july_starting_matches":matched, "proposed_at":proposals}
    print(json.dumps(modes, indent=2))


if __name__ == "__main__":
    main()
