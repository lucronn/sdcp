"""Exercise the served Cavebots policy on recorded game pixels and explicit input controls."""

import argparse
from dataclasses import replace
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent


def read(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)


def probe(runtime, studies):
    sys.path.insert(0, str(runtime.resolve()))
    import agent

    digest = sha256(Path(agent.__file__).read_bytes()).hexdigest()
    ids = read(HERE / "identity.json")
    candidate = digest == ids["candidate_agent"]
    assert candidate or digest == ids["parent_agent"]
    game = read(studies / "games/mac-capture-repeat.json.gz")
    turns = {r["frame"]: r for r in game["turns"]}
    policy = {r["frame"]: r for r in game["policy"]}

    def picture(key):
        paths = [base / "pictures" / (key + ".jpg") for base in (HERE, studies)]
        data = next(p for p in paths if p.is_file()).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    def state(frame, *, active=True):
        row = policy[frame]
        manager = agent.CaveManager()
        manager.active = active
        manager.last = max(
            r["seconds"] for r in game["policy"] if r["frame"] < frame and r["balances"]
        )
        order = row["before"].copy()
        order["point"] = tuple(order["point"])
        order["hover"] = tuple(order["hover"])
        manager.order = agent.CaveOrder(**order)
        obs = SimpleNamespace(
            frame=frame,
            elapsed_s=row["seconds"],
            image=picture(turns[frame]["image_sha256"]),
            held=row["held"],
            last_action=row["receipt"],
            info=dict(width=1600, height=900, fps=20, grid_frames=4),
        )
        return manager, obs

    results = {}

    def run(label, manager, obs, expected):
        result = manager.decide(obs)
        assert result == expected, (label, result, expected)
        results[label] = list(result)

    skip = ("skip", {})
    clear = ("move", {"x": 800, "y": 853})
    expected = clear if candidate else skip
    run("clear_before_offer", *state(2368), skip)
    run("between_decisions", *state(2372), skip)
    mgr, obs = state(2376)
    run("covered_on_decision", mgr, obs, expected)
    assert mgr.order.action == "inspect site"
    # Fault injection only for the refusal and metadata controls. The JPEG is unchanged.
    obs.frame += 8
    obs.elapsed_s += 0.4
    obs.last_action = dict(tool="move", ok=False, frame=obs.frame, error="refused")
    run("still_covered_after_refusal", mgr, obs, expected)
    mgr, obs = state(2376)
    obs.held = {"pointer": [800, 853]}
    run("pointer_already_away", mgr, obs, skip)
    mgr, obs = state(2376)
    obs.frame = mgr.order.frame
    run("not_a_later_frame", mgr, obs, skip)
    mgr, obs = state(2376)
    mgr.order = replace(mgr.order, point=(108, 444), hover=(108, 434))
    obs.held = {"pointer": [180, 723]}
    run("no_site_heading_at_held_pointer", mgr, obs, skip)
    mgr, obs = state(2376)
    obs.held = {}
    run("missing_pointer", mgr, obs, skip)
    mgr, obs = state(2376)
    mgr.order = replace(mgr.order, time=obs.elapsed_s - 0.2)
    run("too_early_for_site", mgr, obs, skip)
    mgr, obs = state(2376)
    mgr.order = replace(mgr.order, action="inspect")
    run("different_order", mgr, obs, skip)
    mgr, obs = state(2376, active=False)
    run("inactive_battle", mgr, obs, skip)
    mgr, obs = state(2376)
    card = read(studies / "card-text.json")
    obs.image = picture(card["image"])
    run("defeat_screen", mgr, obs, ("click", {"x": 800, "y": 593}))
    return dict(agent=digest, cases=results)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("runtime", type=Path)
    p.add_argument("--study", type=Path, default=HERE.parent / "full-battles")
    args = p.parse_args()
    print(json.dumps(probe(args.runtime, args.study), indent=2))
