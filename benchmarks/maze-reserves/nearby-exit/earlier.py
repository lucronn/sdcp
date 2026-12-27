"""Find the first different proposed move on each previously recorded maze.

Stop comparing actions after the first difference. Later pictures belong to
the recorded player, so this test cannot establish a new score.
"""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
TEN = BENCH / "maze-flower-approach/shared-arrow/ten-minutes"
sys.path[:0] = [str(TEN), str(TEN.parent / "pictured-landings/qualification")]
from camera_stream import frames
from restore_pair import read, restore_member


def first_change(installed, kit, case, role, cache, *, study=HERE, previous=HERE.parent / "repeated-walk"):
    sys.path[:0] = [str(installed), str(kit)]
    import agent

    participant = read(study / "package.json")
    if sha256((installed / "agent.py").read_bytes()).hexdigest() != participant["agent"]:
        raise ValueError("The installed agent differs from the trial")
    old = read(previous / "archives.json")
    pair = old["pairs"]["ubuntu-" + case]
    archive = restore_member(pair["practice-records.tar.gz"], old, cache)
    with tarfile.open(archive) as source, gzip.open(source.extractfile(role + "/turns.jsonl.gz")) as log:
        turns = [json.loads(line) for line in log]
    stream = restore_member(pair[role + "-decisions.zst"], old, cache)
    public = read(kit / "games.json")["games"]["blarglike"]
    info = {k: public[k] for k in ("description", "controls")}
    info.update(fps=20, grid_frames=4, width=1600, height=1000)
    player = agent.Agent()
    change = None
    matched = 0
    for row, jpeg in frames(stream, turns):
        if change is not None:
            continue
        info["remaining_s"] = round(max(0.0, 240 - row["seconds"]), 2)
        obs = SimpleNamespace(frame=row["frame"], elapsed_s=row["seconds"], info=info, image=jpeg,
                              last_action=row["previous"], held={"keys": [], "buttons": []})
        action = player.step(obs, [])
        if (action.tool, action.params) == (row["tool"], row["params"]):
            matched += 1
            continue
        board, hud = player.dungeon.last_scene
        position, stairs = board.index("@"), board.index(">")
        route = agent.grid_routes(30, bytes(c in "#f" for c in board), position, agent.DUNGEON_KEYS)
        change = dict(frame=row["frame"], seconds=row["seconds"], sha256=row["image_sha256"],
                      recorded=[row["tool"], row["params"]], proposed=[action.tool, action.params],
                      position=position, stairs=stairs, clear_path=route.get(stairs), hud=hud)
    return dict(case=case, role=role, turns=len(turns), matched_prefix=matched, first_change=change,
                stream=old["files"][stream.name]["sha256"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("installed", type=Path)
    cli.add_argument("kit", type=Path)
    cli.add_argument("case", choices=["control", "diagnostic", "nov19", "nov20"])
    cli.add_argument("role", choices=["parent", "trial"])
    args = cli.parse_args()
    with TemporaryDirectory() as folder:
        result = first_change(args.installed, args.kit, args.case, args.role, Path(folder))
        print(json.dumps(result, indent=2))
