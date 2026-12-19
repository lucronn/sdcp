"""Replay a selected game with its own receipts and readings tied to the same frame and JPEG."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent


def game(folder):
    with gzip.open(folder / "run.json.gz") as stream:
        return json.load(stream)


def observations(target, donors):
    by_frame = {row["frame"]: row for row in target}
    readings = {}
    for folder in donors:
        turns = game(folder)["turns"]
        with gzip.open(folder / "navigator.jsonl.gz") as stream:
            for row, line in zip(turns, stream, strict=True):
                frame = row["frame"]
                requested = by_frame.get(frame)
                if (
                    requested is None
                    or requested["image_sha256"] != row["image_sha256"]
                ):
                    continue
                trace = json.loads(line)
                assert (
                    trace["frame"] == frame
                    and requested["seconds"] == trace["elapsed_s"] == row["seconds"]
                )
                optical = trace["resolved"]
                cells_hud = (
                    None if optical is None else (optical["cells"], optical["hud"])
                )
                entry = (trace["info"], trace["require_match"], cells_hud)
                if frame in readings:
                    assert readings[frame][:3] == entry, frame
                else:
                    readings[frame] = (*entry, folder)
    return readings


def replay(navigator, baseline, donors):
    ids = json.loads((HERE / "identity.json").read_bytes())
    archive = game(baseline)
    assert (
        archive["served"] == archive["practice"]["notebook_sha256"] == ids["selected"]
    )
    return replay_turns(navigator, archive["turns"], donors)


def replay_turns(navigator, steps, donors):
    readings = observations(steps, donors)
    sources = {}
    for index, row in enumerate(steps):
        frame, digest = row["frame"], row["image_sha256"]
        if frame not in readings:
            return dict(
                matched=index,
                missing_optical_input=frame,
                available=len(readings),
                donors=sources,
            )
        info, required, optical, donor = readings[frame]
        name = donor.parent.name + "/" + donor.name
        sources[name] = sources.get(name, 0) + 1
        if optical is None:
            data = (donor / "pictures" / (digest + ".jpg")).read_bytes()
            assert sha256(data).hexdigest() == digest
        else:
            navigator.last_image = data = digest.encode()
            navigator.last_scene = list(optical[0]), optical[1]
        obs = SimpleNamespace(
            frame=frame,
            elapsed_s=row["seconds"],
            info=info,
            image=data,
            last_action=row["previous"] or {},
        )
        result = navigator.step(obs, require_match=required)
        if (result.tool, result.params) != (row["tool"], row["params"]):
            return dict(
                matched=index,
                first_changed=frame,
                seconds=row["seconds"],
                picture=digest,
                selected=[row["tool"], row["params"]],
                replayed=[result.tool, result.params],
                donors=sources,
            )
    return dict(matched=len(steps), first_changed=None, donors=sources)


if __name__ == "__main__":
    runtime, official, control, *donors = [Path(p).resolve() for p in sys.argv[1:]]
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert sha256((runtime / "agent.py").read_bytes()).hexdigest() in (
        ids["selected_agent"],
        ids["candidate_agent"],
    )
    sys.path[:0] = [str(runtime), str(official)]
    from agent import DungeonNavigator

    print(json.dumps(replay(DungeonNavigator(), control, donors), indent=2))
