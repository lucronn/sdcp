"""Exercise the installed participant at the actual August and November purchase pictures."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from types import SimpleNamespace
import sys

from PIL import Image


def episode(game, order_frame):
    rows = {r["frame"]: r for r in map(json.loads, (game / "turns.jsonl").read_text().splitlines())}
    snapshots = {r["frame"]: r for r in json.loads((game / "pictures.json").read_bytes())}
    assert (rows[order_frame]["tool"], rows[order_frame]["params"]) == ("press_key", {"key": "q"})
    states = []
    for frame in range(order_frame, order_frame + 9, 4):
        item = snapshots[frame]
        picture = (game / "pictures" / (item["image"] + ".jpg")).read_bytes()
        assert rows[frame]["image_sha256"] == item["image"] == sha256(picture).hexdigest()
        with Image.open(BytesIO(picture)) as image:
            width, height = image.size
        states.append(SimpleNamespace(image=picture, frame=frame, elapsed_s=frame/20,
            info={"width": width, "height": height, "grid_frames": 4}, held=item["held"],
            last_action=rows[frame]["previous"]))
    return states


def start(agent, states):
    obs = states[0]
    x, y = obs.held["pointer"]
    hover = round(960*x/obs.info["width"]), round(540*y/obs.info["height"])
    manager = agent.CaveManager()
    manager.active = True
    manager.order = agent.CaveOrder("inspect site", hover, obs.elapsed_s - 1, frame=obs.frame-4, hover=hover)
    manager.sites[hover] = 0
    assert manager.decide(obs) == ("press_key", {"key":"q"})
    return manager, hover


def exercise(parent, trial, disputed, ordinary):
    cases = {}
    for case, game, frame, expected in (("august", disputed, 8828, (False, True)),
                                       ("november", ordinary, 840, (True, True))):
        states = episode(game, frame)
        results = {}
        for label, module, built in zip(("parent", "trial"), (parent, trial), expected, strict=True):
            manager, site = start(module, states)
            assert manager.decide(states[1]) == ("skip", {})
            move = manager.decide(states[2])
            assert (site in manager.built) == built
            assert manager.counts["smelter"] == int(built)
            results[label] = {"built":built, "decision": move}
        if case == "november":
            assert results["parent"] == results["trial"]
        cases[case] = results

    changed = ("missing receipt", "wrong tool", "late receipt", "missing skip", "replaced",
               "refusal", "earlier receipt", "pointer left then returned", "gap", "unchanged offer")
    for issue in changed:
        s = deepcopy(episode(disputed, 8828))
        manager, site = start(trial, s)
        if issue == "missing receipt":
            s[1].last_action = {}
        elif issue == "wrong tool":
            s[1].last_action["tool"] = "click"
        elif issue == "late receipt":
            s[1].last_action["received_frame"] = s[1].frame + 1
        elif issue == "earlier receipt":
            s[1].last_action["run_frame"] = s[0].frame
        elif issue == "missing skip":
            s[2].last_action = {}
        elif issue == "replaced":
            s[1].last_action["replaced"] = True
        elif issue == "refusal":
            s[1].last_action["ok"] = False
        elif issue == "pointer left then returned":
            s[1].held["pointer"][0] += 1
        elif issue == "unchanged offer":
            s[2].image = s[0].image
        if issue != "gap":
            manager.decide(s[1])
        manager.decide(s[2])
        assert site not in manager.built and manager.counts["smelter"] == 0, issue
    return {"camera_pairs": cases, "rejected_controls": list(changed)}


if __name__ == "__main__":
    parent_dir, trial_dir, source, kit, disputed, ordinary = map(Path,sys.argv[1:])
    sys.path[:0] = [str(trial_dir), str(source), str(kit)]
    from importlib.util import spec_from_file_location, module_from_spec
    def agent_at(directory, name):
        spec=spec_from_file_location(name, directory / "agent.py")
        module=module_from_spec(spec)
        sys.modules[name]=module
        spec.loader.exec_module(module)
        return module
    print(json.dumps(exercise(agent_at(parent_dir,"price_parent"), agent_at(trial_dir,"heading_trial"),
                              disputed, ordinary), indent=2))
