"""Read hand-labelled board digits from the independent game's original camera."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def audit(root, kit, study):
    sys.path[:0] = [str(kit), str(study.parents[2] / "unfamiliar-paddle"), str(study.parent)]
    from camera_replay import camera_turns
    from kaggle_evaluation.core.relay import Client
    from independent_score import ink, read_score

    serialize = Client("127.0.0.1").serialize_request
    anchors = json.loads((study / "endurance-anchors.json").read_bytes())
    folder = root / "endurance-before"
    opening = json.loads((folder / "pictures.json").read_bytes())
    pictures = {p["frame"]: p["image"] for p in opening}
    digits = {}
    for score, (tick, digest) in anchors.items():
        raw = (folder / "pictures" / (digest + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == pictures[tick] == digest
        digits[int(score)] = ink(raw)
    result = {}
    for side, release in (("before", study.parent), ("after", study)):
        folder = root / ("endurance-" + side)
        game = json.loads((folder / "practice.json").read_bytes())
        assert game["notebook_sha256"] == json.loads((release / "package.json").read_bytes())["notebook"]
        assert game["practice_date"] == "2031-05-08" and game["practice_seed_salt"] == "flight-duration-v1"
        assert not any(game[k] for k in ("agent_errors", "dropped", "refused"))
        turns = [t for t, *_ in camera_turns(folder, game["steps"], serialize)]
        assert [t["frame"] for t in turns] == list(range(4, 1800, 4))
        assert all(t["previous"]["ok"] for t in turns[1:])
        result[side] = read_score(folder, digits)
        scores = result[side]
        assert scores["camera_frames"] == 1796
        if scores["unreadable"]:
            raise ValueError(f"{side}: {scores['unreadable']} unreadable HUD frames")
        last = 0
        for event in scores["changes"]:
            assert event["score"] in (0, last + 1)
            last = event["score"]
        scores.update(steps=len(turns), seed=game["seed"], notebook=game["notebook_sha256"])
    assert result["before"]["seed"] == result["after"]["seed"]
    return result


if __name__ == "__main__":
    records, kit = map(Path, sys.argv[1:])
    print(json.dumps(audit(records, kit, Path(__file__).resolve().parent), indent=2))
