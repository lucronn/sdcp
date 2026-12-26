"""Time the ordinary contest player on original JPEGs and retain the visual and action evidence."""

from argparse import ArgumentParser
from hashlib import sha256
import gzip
import json
from pathlib import Path
import statistics
import sys
from time import process_time_ns
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
CAMERA = HERE.parents[3] / "maze-flower-approach/shared-arrow/ten-minutes"
sys.path.insert(0, str(CAMERA))
from audit import ledger
from camera_stream import frames


def play(source, kit, camera, notebook, output):
    script = (source / "agent.py").read_bytes()
    book = json.loads(notebook.read_bytes())
    files = {}
    for cell in book["cells"]:
        head, _, body = "".join(cell["source"]).partition("\n")
        if head.startswith("%%writefile "):
            files[head.split()[1]] = body.rstrip("\n")
    for name in ("agent.py", "jpeg_rows.py"):
        if files[name] != (source / name).read_text().rstrip("\n"):
            raise ValueError(f"Installed {name} differs from the notebook")

    sys.path[:0] = [str(source), str(kit)]
    import agent
    import jpeg_rows
    if jpeg_rows._decoder() is None:
        raise RuntimeError("Native JPEG helper unavailable")
    registry = json.loads((kit / "games.json").read_bytes())["games"]["blarglike"]
    duration = json.loads((camera / "practice.json").read_bytes())["game_s"]
    info = {k: registry[k] for k in ("controls", "description")}
    info.update(width=1600, height=1000, fps=20, grid_frames=4)
    player = agent.Agent()
    states, clocks = [], []
    pictured = last = 0
    for row, jpeg in frames(camera / "decisions.zst", ledger(camera)):
        info["remaining_s"] = duration - row["seconds"]
        obs = SimpleNamespace(frame=row["frame"], elapsed_s=row["seconds"], image=jpeg,
                              info=info, last_action=row["previous"], held={"keys": [], "buttons": []})
        start = process_time_ns()
        action = player.step(obs, [])
        elapsed = process_time_ns() - start
        nav = player.dungeon
        raw, hud = nav.last_scene or ([], {})
        view = nav.readings.terrain_view
        reduced = view is not None and type(view[1]).__name__ == "NativeMazePatch"
        states.append(dict(frame=row["frame"], jpeg=row["image_sha256"], cells="".join(raw), hud=hud.copy(),
                           terrain=nav.readings.terrain.latest, corrections=list(nav.readings.terrain.changes),
                           action=[action.tool, action.params], recorded=[row["tool"], row["params"]],
                           reduced=reduced))
        clocks.append(elapsed)
        pictured = max(pictured, hud.get("score", 0))
        last = row["frame"]
    output.mkdir(parents=True)
    with gzip.open(output / "states.json.gz", "wt", compresslevel=5) as out:
        json.dump(states, out, separators=(",", ":"))
    (output / "times.json").write_text(json.dumps(clocks)+"\n")
    result = dict(notebook=sha256(notebook.read_bytes()).hexdigest(), agent=sha256(script).hexdigest(),
                  frames=len(clocks), last_frame=last, pictured_peak=pictured,
                  matches_recorded_actions=sum(s["action"] == s["recorded"] for s in states),
                  used_reduced=sum(s["reduced"] for s in states), total_ms=sum(clocks)/1e6,
                  p95_ms=statistics.quantiles(clocks, n=100, method="inclusive")[94]/1e6)
    (output / "run.json").write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("source", "kit", "camera", "notebook", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    play(*(p.resolve() for p in (args.source, args.kit, args.camera, args.notebook, args.output)))
