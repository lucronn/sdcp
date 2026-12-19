"""Locate the participant change and trace routing on real public-game pictures."""

import argparse
import ast
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image


def source_scope(parent, candidate, added_cell="paddle"):
    def modules(path):
        cells = json.loads(path.read_bytes())["cells"]
        return {cell["id"]: "".join(cell["source"]) for cell in cells}

    a, b = modules(parent), modules(candidate)
    assert set(b) - set(a) == {added_cell} and set(a) <= set(b)
    assert [cell for cell in a if a[cell] != b[cell]] == ["agent"]
    trees = [ast.parse(modules["agent"].split("\n", 1)[1]) for modules in (a, b)]
    classes = [
        next(
            n
            for n in tree.body
            if isinstance(n, ast.ClassDef) and n.name == "UnfamiliarGame"
        )
        for tree in trees
    ]
    methods = {n.name: n for n in classes[1].body if isinstance(n, ast.FunctionDef)}
    changed = []
    for i, old in enumerate(classes[0].body):
        if isinstance(old, ast.FunctionDef) and ast.dump(old) != ast.dump(
            methods[old.name]
        ):
            changed.append(old.name)
            classes[0].body[i] = methods[old.name]
    assert sorted(changed) == ["configure", "decide"] and ast.dump(
        trees[0]
    ) == ast.dump(trees[1])
    return ["UnfamiliarGame." + method for method in changed]


def probe(parent, candidate, kit, run):
    scope = source_scope(parent, candidate)
    runtime = run / "notebook"
    sys.path[:0] = [str(runtime), str(kit)]
    import agent
    from gga.protocol import Observation, tools

    digest = sha256(candidate.read_bytes()).hexdigest()
    saved = json.loads((run / "practice.json").read_bytes())
    assert saved["notebook_sha256"] == digest
    assert (
        sha256((runtime / "agent.py").read_bytes()).hexdigest()
        == saved["source_sha256"]
    )
    registry = json.loads((kit / "games.json").read_bytes())["games"]
    targets = (
        agent.CaveManager.decide,
        agent.DungeonNavigator.step,
        agent.race_action,
        agent.Agent.choose,
        agent.UnfamiliarGame.decide,
        agent.UnfamiliarGame.configure,
    )
    watched = {f.__code__: f.__qualname__ for f in targets}
    samples = {}
    for e in saved["episodes"]:
        game = e["game"]
        spec = registry[game]
        assert spec["published"]
        folder = run / "games" / game
        first = min((folder / "opening").glob("*.jpg"))
        last = json.loads((folder / "last-hud.json").read_bytes())["frame"]
        result = []
        for file, frame in ((first, int(first.stem)), (folder / "last-hud.jpg", last)):
            data = file.read_bytes()
            with Image.open(BytesIO(data)) as im:
                w, h = im.size
            info = {k: spec[k] for k in ("description", "controls", "title", "genre")}
            info.update(
                game_id=game,
                width=w,
                height=h,
                fps=20,
                grid_frames=4,
                remaining_s=30 - frame / 20,
            )
            obs = Observation(
                image=data,
                elapsed_s=frame / 20,
                frame=frame,
                info=info,
                frames=[(frame / 20, data)],
                held={"keys": [], "buttons": [], "pointer": None},
            )
            controller = agent.Agent()
            entered = []

            def trace(call, event, arg):
                if event == "call" and call.f_code in watched:
                    entered.append(watched[call.f_code])

            catalog = tools(w, h)
            sys.setprofile(trace)
            try:
                controller.step(obs, catalog)
            finally:
                sys.setprofile(None)
            assert entered and not any(s.startswith("UnfamiliarGame.") for s in entered)
            result.append(
                dict(frame=frame, picture=sha256(data).hexdigest(), entered=entered)
            )
        samples[game] = result
    return dict(notebook=digest, changed_existing_methods=scope, pictures=samples)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("parent", "candidate", "kit", "run"):
        p.add_argument(key, type=Path)
    a = p.parse_args()
    print(
        json.dumps(
            probe(*(v.resolve() for v in (a.parent, a.candidate, a.kit, a.run))),
            indent=2,
        )
    )
