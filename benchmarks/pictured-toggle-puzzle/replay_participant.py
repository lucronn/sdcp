"""Replay original contestant observations from one external puzzle in a fresh process."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace


def play(runtime, official, case, role, identity):
    sys.path[:0] = [str(runtime.resolve()), str(official.resolve())]
    from agent import Agent
    ids = json.loads(identity.read_bytes())
    agent_hash = sha256((runtime / "agent.py").read_bytes()).hexdigest()
    assert agent_hash == ids[role + "_agent"]
    helper = runtime / "tile_toggle.py"
    module_hash = sha256(helper.read_bytes()).hexdigest() if helper.is_file() else None
    expected = ids["module"] if role == "candidate" else ids.get("previous_module")
    assert module_hash == expected
    player = Agent()
    meta = json.loads((case / "meta.json").read_bytes())
    rows = [json.loads(line) for line in (case / "turns.jsonl").read_text().splitlines()]
    first_click = next((i for i, r in enumerate(rows) if r["tool"] == "click"), len(rows)-1)
    decisions = []
    for row in rows if role == "candidate" else rows[:first_click+1]:
        picture = (case / "pictures" / (row["image"]+".jpg")).read_bytes()
        assert sha256(picture).hexdigest() == row["image"]
        obs = SimpleNamespace(info=meta["info"], image=picture, frame=row["frame"], elapsed_s=row["elapsed_s"],
                              last_action=row["last_action"], held={}, program=[], frames=[])
        action = player.step(obs, [])
        if role == "candidate":
            assert (action.tool, action.params) == (row["tool"], row["params"])
        decisions.append([row["frame"], action.tool, action.params])
    return {"role": role, "agent_sha256": agent_hash, "module_sha256": module_hash, "decision_count": len(decisions),
            "opening": decisions[:first_click+1], "click_requests": sum(v[1] == "click" for v in decisions)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("runtime", "official", "case", "identity"):
        parser.add_argument(key,type=Path)
    parser.add_argument("role",choices=("parent", "candidate"))
    args=parser.parse_args()
    print(json.dumps(play(args.runtime, args.official, args.case, args.role, args.identity), indent=2))
