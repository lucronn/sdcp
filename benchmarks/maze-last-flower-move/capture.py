"""Record the actual navigator inputs and nested flower calls during dated organizer practice."""
from dataclasses import asdict
from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace

PARENT = "77c40ed9a0b918b7061eb556597b097a7c0f5707c5949261f4f8d16bffed4b63"


def observe(participant, folder):
    module = sys.modules[type(participant.dungeon).__module__]
    original_step = module.DungeonNavigator.step
    original_rescue = module.rescue_flower
    images = folder / "pictures"
    images.mkdir(parents=True)
    turns = (folder / "navigator.jsonl").open("x", buffering=1)
    calls = []
    seen = set()

    def rescue(cells, player, stairs, charge, headings, **options):
        result = original_rescue(cells, player, stairs, charge, headings, **options)
        calls.append(dict(cells="".join(cells), player=player, stairs=stairs, charge=charge,
                          headings=list(headings.items()), options=options, result=result))
        return result

    def step(navigator, obs, *, require_match=False):
        calls.clear()
        action = original_step(navigator, obs, require_match=require_match)
        digest = sha256(obs.image).hexdigest()
        if digest not in seen:
            (images / (digest + ".jpg")).write_bytes(obs.image)
            seen.add(digest)
        values = dict(frame=obs.frame, elapsed_s=obs.elapsed_s, info=obs.info, last_action=obs.last_action,
                      require_match=require_match, image=digest, rescue=calls,
                      returned=None if action is None else asdict(action))
        turns.write(json.dumps(values,separators=(",",":"))+"\n")
        return action

    module.rescue_flower = rescue
    module.DungeonNavigator.step = step
    return participant


def main():
    if sys.argv[1].startswith("--serve"):
        project, official, folder = (Path(os.environ["MAZE_CAPTURE_"+key]) for key in ("PROJECT","OFFICIAL","FOLDER"))
        sys.path[:0] = [str(project),str(official)]
        from kaggle_evaluation.gga import gga_inference_server
        load = gga_inference_server._load_agent
        gga_inference_server._load_agent = lambda *args,**kwargs: observe(load(*args,**kwargs),folder)
        runpy.run_path(str(project/"practice_notebook.py"),run_name="__main__")
        return
    project, official, notebook, output = (Path(p).resolve() for p in sys.argv[1:])
    assert sha256(notebook.read_bytes()).hexdigest() == PARENT
    sys.path[:0] = [str(project),str(official)]
    import practice_notebook
    os.environ.update(MAZE_CAPTURE_PROJECT=str(project), MAZE_CAPTURE_OFFICIAL=str(official),
                      MAZE_CAPTURE_FOLDER=str(output/"capture"))
    practice_notebook.__file__ = __file__
    practice_notebook.practice(SimpleNamespace(notebook=notebook, output=output, games="blarglike", minutes=.5,
        practice_date=date(2026,7,23), hash_frames=True, profile_decisions=True, reuse_tool_catalog=True),official)


if __name__ == "__main__":
    main()
