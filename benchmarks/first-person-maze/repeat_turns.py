"""Observe changes of turn direction while restoring every original decision on a frozen notebook."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

from survey_review import command
from survey_route import trace


def inspect(source, notebook, game):
    sys.path.insert(0, str(source.resolve()))
    from corridor import RepeatedRoute
    record = RepeatedRoute.record
    changes = []

    def observe(route, view, key):
        changed = record(route, view, key)
        if changed:
            changes.append({"frame": route.frame, "original_key": key, "sampled_view": sha256(view).hexdigest()})
        return changed

    with patch.object(RepeatedRoute, "record", observe):
        restored = trace(source, notebook, game)
    turns = [json.loads(line) for line in (game / "turns.jsonl").read_bytes().splitlines()]
    at = {turn["frame"]:i for i,turn in enumerate(turns)}
    for change in changes:
        index = at[change["frame"]]
        turn = turns[index]
        key, frames = command(turn)
        assert {key, change["original_key"]} == {"ArrowLeft", "ArrowRight"} and frames == 2
        change.update(seconds=turn["seconds"], actual_key=key, duration_frames=frames,
                      jpeg=turn["image_sha256"])
        if index+1 < len(turns):
            next_turn = turns[index+1]
            change["next_observation"] = {"frame":next_turn["frame"], "jpeg":next_turn["image_sha256"],
                                          "receipt":next_turn["previous"]}
    return {"reproduced_native_decisions":restored["matching_decisions"], "alternate_looks":changes}


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","notebook","game"):
        cli.add_argument(name,type=lambda p:Path(p).resolve())
    args=cli.parse_args()
    print(json.dumps(inspect(args.source,args.notebook,args.game),indent=2))
