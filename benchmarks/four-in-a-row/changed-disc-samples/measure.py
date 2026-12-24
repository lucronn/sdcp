"""Time unchanged SDK decisions and independently grade the sampled colors on original cameras."""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import thread_time_ns

HERE = Path(__file__).resolve().parent
GAMES = ("development", "transfer")
ROLES = ("release", "trial")


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def observations(game):
    from gga.protocol import Observation, tools
    packets = read(game / "pictures.json")
    turns = [json.loads(line) for line in (game / "turns.jsonl").read_bytes().splitlines()]
    seconds = read(game / "practice.json")["game_s"]
    @lru_cache(maxsize=12)
    def get(key):
        data = (game / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data
    for packet, row in zip(packets, turns, strict=True):
        assert packet["frame"] == row["frame"] and packet["image"] == row["image_sha256"]
        if packet["info"]:
            info = packet["info"]
        t = packet["seconds"]
        obs = Observation(image=get(packet["image"]), elapsed_s=t,
                          info={**info, "remaining_s": seconds - t}, last_action=row["previous"],
                          held=packet["held"], frames=[(t, get(k)) for t, k in packet["recent"]],
                          frame=packet["frame"])
        yield obs, tools(info["width"], info["height"]), row


def setup(role, source, kit):
    pins = read(HERE / "builds.json")[role]
    assert digest(source / "agent.py") == pins["agent"] and digest(source / "column_game.py") == pins["reader"]
    sys.path[:0] = [str(source.resolve()), str(kit.resolve())]


def timed(role, source, kit, game, profile):
    setup(role, source, kit)
    from agent import Agent
    import column_game

    search_ns = []
    if profile:
        search = column_game.choose_column
        def measured(*args, **kwargs):
            start = thread_time_ns()
            value = search(*args, **kwargs)
            search_ns.append(thread_time_ns() - start)
            return value
        column_game.choose_column = measured

    player = Agent()
    cpu = []
    clicks = []
    controls = []
    for obs, tools, row in observations(game):
        start = thread_time_ns()
        chosen = player.step(obs, tools)
        cpu.append(thread_time_ns() - start)
        control = [chosen.tool, chosen.params]
        assert control == [row["tool"], row["params"]], (row["frame"], control, row["tool"], row["params"])
        controls.append(control)
        if chosen.tool == "click":
            clicks.append(len(cpu))
    last = clicks[-1]
    return dict(turns=len(cpu), drops=len(clicks), through_last_drop=last, last_drop_seconds=last*.2,
                first_ms=cpu[0]/1e6, active_ms=sum(cpu[:last])/1e6, full_ms=sum(cpu)/1e6,
                controls_sha256=sha256(json.dumps(controls, sort_keys=True).encode()).hexdigest(),
                search_ms=sum(search_ns)/1e6 if profile else None)


def panel(release, trial, kit, cameras, pairs):
    samples = []
    for pair in range(pairs):
        for idx, game in enumerate(GAMES):
            for role in ROLES if (pair+idx) % 2 == 0 else ROLES[::-1]:
                command = [sys.executable, str(Path(__file__).resolve()), "one", role,
                           release if role == "release" else trial, kit, cameras / (game+"-trial")]
                result = json.loads(subprocess.check_output(command))
                samples.append(dict(game=game, role=role, pair=pair+1, **result))
    summaries = {}
    for game in GAMES:
        rows = [row for row in samples if row["game"] == game]
        assert len({row["controls_sha256"] for row in rows}) == 1
        stats = {role:{metric:median(row[metric] for row in rows if row["role"] == role)
                       for metric in ("active_ms","full_ms","first_ms")} for role in ROLES}
        saved = {k:round(100 * (1 - stats["trial"][k] / stats["release"][k]), 2)
                 for k in stats["release"]}
        summaries[game] = dict(median_ms=stats, saved_percent=saved, turns=rows[0]["turns"],
                               through_last_drop=rows[0]["through_last_drop"], drops=rows[0]["drops"])
    return dict(platform=platform.platform(), python=platform.python_version(), pairs=pairs,
                scope="Thread CPU inside each normal SDK decision. Active includes the last issued drop.",
                games=summaries, samples=samples)


def audit(source, kit, game):
    setup("trial", source, kit)
    import numpy as np
    import agent
    import column_game

    player = agent.Agent()
    original_thumb = agent.game_thumbnail
    original_median = np.median
    counts = Counter()
    step = Counter()

    def thumbnail(*args):
        step["decoded"] += 1
        return original_thumb(*args)

    def counted(values, *args, **kwargs):
        axis = kwargs.get("axis")
        if axis == (1, 2):
            step["medians"] += len(values)
        elif axis == (0, 1):
            step["medians"] += 1
        return original_median(values, *args, **kwargs)

    agent.game_thumbnail = thumbnail
    previous = None
    rows = []
    for obs, tools, row in observations(game):
        step.clear()
        np.median = counted
        try:
            chosen = player.step(obs, tools)
        finally:
            np.median = original_median
        assert [chosen.tool, chosen.params] == [row["tool"], row["params"]]
        board = player.unfamiliar.columns
        assert board is not None and board.grid is not None
        im = original_thumb(obs.image, 600)
        xs, ys = board.grid
        radius = max(1,round((xs[-1]-xs[0])/6*.10))
        patches = [im.crop((x-radius,y-radius,x+radius+1,y+radius+1)).tobytes()
                   for x in xs for y in reversed(ys)]
        changed = list(range(42)) if previous is None else [k for k in range(42) if patches[k] != previous[k]]
        assert np.array_equal(board.samples.colors, column_game.cell_colors(im, board.grid))
        assert (step["decoded"], step["medians"]) == (int(not rows or rows[-1]["jpeg"] != row["image_sha256"]), len(changed))
        previous = patches
        counts.update(step)
        rows.append(dict(frame=row["frame"], jpeg=row["image_sha256"], tool=chosen.tool, changed=changed,
                         thumbnail_size=im.size, xs=list(map(int,xs)), ys=list(map(int,ys)), radius=radius,
                         decoded=step["decoded"], medians=step["medians"]))
    active = max(i for i, row in enumerate(rows, 1) if row["tool"] == "click")
    def group(group_rows):
        return dict(turns=len(group_rows), exact_colors=42*len(group_rows),
                    decoded=sum(r["decoded"] for r in group_rows), medians=sum(r["medians"] for r in group_rows))
    return dict(active=group(rows[:active]), full=group(rows), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("one")
    one.add_argument("role", choices=ROLES)
    for name in ("source","kit","game"):
        one.add_argument(name,type=Path)
    one.add_argument("--profile",action="store_true")
    batch = sub.add_parser("panel")
    for name in ("release","trial","kit","cameras"):
        batch.add_argument(name,type=Path)
    batch.add_argument("--pairs",type=int,default=6)
    check = sub.add_parser("audit")
    for name in ("trial","kit","game"):
        check.add_argument(name,type=Path)
    args = parser.parse_args()
    if args.command == "one":
        result = timed(args.role, args.source, args.kit, args.game, args.profile)
    elif args.command == "panel":
        result = panel(args.release, args.trial, args.kit, args.cameras, args.pairs)
    else:
        result = audit(args.trial, args.kit, args.game)
    print(json.dumps(result, indent=2))
