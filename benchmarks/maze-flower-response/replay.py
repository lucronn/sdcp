"""Run each maze decision again with the exact optical values supplied during practice."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace


def verify(runtime, folder):
    exported = (folder / "run.json.gz").is_file()
    if exported:
        with gzip.open(folder / "run.json.gz") as stream:
            game = json.load(stream)
        practice, served, turns = game["practice"], game["served"], game["turns"]
        stream = gzip.open(folder / "navigator.jsonl.gz")
        recorded = json.loads((folder / "arrivals.json").read_bytes())
    else:
        practice = json.loads((folder / "practice.json").read_bytes())
        served = json.loads((folder / "notebook/listening.json").read_bytes())["notebook_sha256"]
        turns = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
        log = folder / "arrivals.jsonl"
        recorded = list(map(json.loads,log.read_bytes().splitlines())) if log.exists() else []
        stream = (folder / "navigator.jsonl").open("rb")
    ids = json.loads((Path(__file__).with_name("identity.json")).read_bytes())
    key = "selected" if practice["notebook_sha256"] == ids["selected"] else "candidate"
    assert practice["notebook_sha256"] == served == ids[key] and len(turns) == practice["steps"]
    assert sha256((runtime / "agent.py").read_bytes()).hexdigest() == practice["source_sha256"] == ids[key + "_agent"]
    sys.path.insert(0, str(runtime))
    from agent import DungeonNavigator
    navigator = DungeonNavigator()
    choices = []
    optical = direct = 0
    with stream:
        for row, observed in zip(turns,map(json.loads,stream),strict=True):
            frame, digest = row["frame"], row["image_sha256"]
            assert observed["frame"] == frame and abs(observed["elapsed_s"] - row["seconds"]) < .001
            reading = observed["resolved"]
            if reading is None:
                path = folder / "pictures" / (digest + ".jpg") if exported else folder / "opening" / f"{frame:05}.jpg"
                image = path.read_bytes()
                assert sha256(image).hexdigest() == digest
                direct += 1
            else:
                navigator.last_image = image = digest.encode()
                navigator.last_scene = list(reading["cells"]), reading["hud"]
                optical += 1
            obs = SimpleNamespace(frame=frame, elapsed_s=observed["elapsed_s"], info=observed["info"],
                                  image=image,last_action=row["previous"] or {})
            actual = navigator.step(obs, require_match=observed["require_match"])
            assert (observed["tool"],observed["params"]) == (row["tool"],row["params"]) == (actual.tool,actual.params), frame
            if reading is not None:
                assert navigator.room_memory.reserves.target == reading["reserve"], frame
            offer = getattr(getattr(navigator.room_memory,"responses",None),"last_offer",None)
            if offer and offer["frame"] == frame:
                assert actual.params == {"key":offer["key"]}
                choices.append(offer)
    assert choices == [{k:v for k,v in e.items() if k not in ("kind","issued","tool")}
                       for e in recorded if e["kind"] == "choice"]
    return dict(decisions=optical+direct, supplied_optical_readings=optical, direct_jpegs=direct, choices=choices)


if __name__ == "__main__":
    print(json.dumps(verify(*(Path(p).resolve() for p in sys.argv[1:])),indent=2))
