"""Show the +250 ms cameras and all six verified delay comparisons."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from os import link
from pathlib import Path
from runpy import run_path
from subprocess import PIPE, Popen
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw


PLAYERS = {
    "parent": "5f1c12431ecd544fe12ce31d12a5beebc9ecdc523bbaded60cc7fe49d7dbc8e3",
    "candidate": "0c5300e9130a8237c0ae3e2d956b47c3d634ef4e85d541d849024e02b95676c2",
}
GAME, FPS, SIZE = "jujump", 20, 1200
BOARD = (120, 0, 520, 400)
DETAIL = (198, 68, 270, 140)
INK, PAPER, DIM = "#0c1826", "#f5f7fa", "#bbcddd"
ORANGE, MINT, LINE = "#ffbe71", "#55dfbd", "#2b4158"


def track(folder, pictures, replies, locate):
    """Pair each press with its actual delivery, including the missed decision at frame 48."""
    assert sorted(pictures) == list(range(1, 1197))
    views = [pictures[t] for t in range(1, 1197)]
    packets = map(json.loads, (folder / "camera-requests.jsonl").read_bytes().splitlines())
    captures = json.loads((folder / "pictures.json").read_bytes())
    taps, down = [], set()
    previous = None
    for frame, packet, capture in zip(replies, packets, captures, strict=True):
        assert frame == packet["frame"] == capture["frame"]
        assert [key for _, key in capture["recent"]] == views[frame - 4:frame]
        assert capture["image"] == views[frame - 1]
        if previous is not None:
            fields = packet["fields"]
            receipt = fields["last_action"]
            tool, params = replies[previous]
            assert receipt["ok"] and receipt["frame"] == frame and receipt["tool"] == tool
            if tool == "press_key":
                assert params == {"key": "Space", "hold_ms": 100}
                key, = [p for p in fields["program"] if p["keys"]]
                assert key["keys"] == capture["held"]["keys"] == ["Space"]
                assert (key["start_frame"], key["end_frame"]) == (frame, frame + 2)
                taps.append(dict(request=previous, down=frame, up=frame + 2))
                down.update((frame, frame + 1))
            else:
                assert tool == "skip" and not capture["held"]["keys"]
        previous = frame
    positions = {}
    for tick in range(38, 647):
        data = (folder / "pictures" / (pictures[tick] + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == pictures[tick]
        positions[tick] = locate(data)
    # Mark the first stationary picture on a ledge, after motion and before another supported picture.
    contacts = []
    for tick in range(44, 646):
        before, now, after = (positions[i] for i in (tick - 1, tick, tick + 1))
        if (now.touching and after.touching and abs(now.x - after.x) <= .75
                and abs(now.x - before.x) >= 1 and not now.over):
            contacts.append(tick)
    assert taps[2] == dict(request=44, down=52, up=54)
    return dict(views=views, replies=replies, positions=positions, down=down, taps=taps, contacts=contacts)


def verify_motion(cameras):
    left, right = cameras.values()
    assert left["views"][:65] == right["views"][:65] and left["views"][65] != right["views"][65]
    assert next(t for t in left["replies"] if left["replies"][t] != right["replies"][t]) == 60
    assert [p["taps"][3]["down"] for p in (left, right)] == [72, 64]
    old, new = left["positions"], right["positions"]
    assert all(new[t].x > new[t + 1].x for t in range(49, 53))
    assert all(new[t].x < new[t + 1].x for t in range(53, 56)) and new[56].y < new[52].y
    assert new[66].x < new[65].x < old[66].x
    assert left["contacts"][:4] == [67, 133, 166, 182]
    assert right["contacts"][:4] == [67, 132, 163, 176]
    assert old[84].x < old[76].x and new[84].x > new[76].x
    assert [t["down"] for t in right["taps"] if 67 < t["down"] < 132] == [76]
    assert [t["down"] for t in left["taps"] if 67 < t["down"] < 133] == [72, 84]
    assert 641 in right["contacts"]
    assert next(f for f, p in old.items() if p.over) == 638
    assert not any(p.over for p in new.values())


def footage(benchmarks, episodes, root, style):
    rounds = benchmarks / "round-entry"
    reader = run_path(str(rounds / "one-key/evidence.py"))["Recordings"](benchmarks)
    ledger = run_path(str(rounds / "landing/live.py"))["ledger"]
    locate = run_path(str(rounds / "landing/flight.py"))["locate"]
    parent = rounds / "landing/episodes/250"
    summary = episodes / "summary.json"
    panel = style["read"](summary)
    assert panel["game"] == GAME and panel["players"] == PLAYERS
    assert panel["previous"] == style["digest"](parent.parent / "summary.json")
    pair, = [p for p in panel["pairs"] if p["delay_ms"] == 250]
    assert pair["issued"] == 44 and pair["delivery"] == 52 and pair["seconds"] == 60
    assert pair["comparison"]["first_difference"] == 60 and pair["comparison"]["first_different_picture"] == 66
    cameras, sources = {}, {}
    for role, pin in PLAYERS.items():
        row = pair["live"][role]
        meta = style["pinned"](episodes / "250" / (role + ".json"), row["report"])
        assert meta["delay_ms"] == 250 and meta["role"] == role and meta["game"] == GAME
        assert meta["seed"] == pair["seed"] and meta["seconds"] == 60
        card, replay = meta["recorded"], meta["replay"]
        assert meta["notebook"] == card["notebook"] == replay["notebook"] == pin
        assert card["steps"] == replay["matching"] == 298 and card["receipts"] == 297
        assert card["ordered_requests"] == replay["ordered_requests"]
        assert card["at_handoff"] == row["at_handoff"] and card["at_handoff"]["receipt"]["frame"] == 52
        if role == "parent":
            original = style["pinned"](parent / "candidate.json", meta["prior_report"])
            assert original["recorded"] == card and original["replay"] == replay
        archive = (parent if role == "parent" else episodes / "250") / "candidate.tar.xz"
        assert meta["archive_role"] == "candidate" and meta["archive"] == row["archive"]
        assert style["digest"](archive) == meta["archive"]["sha256"]
        _, pictures, replies = ledger(reader, archive, "candidate", card, 250)
        raw = root / role
        assert reader.restore(archive, ["candidate"], raw) == meta["archive"]["pictures"]
        folder = root / GAME / role
        folder.parent.mkdir(exist_ok=True)
        (raw / "candidate").rename(folder)
        style["verify_files"](folder, card["evidence"])
        play = track(folder, pictures, replies, locate)
        score = card["scores"]["60"]
        assert score["points"] == row["points"]["60"]
        assert row["witnesses"]["60"] == dict(frame=score["frame"], jpegs=score["jpegs"])
        play["score"] = dict(points=score["points"], **row["witnesses"]["60"])
        cameras[role] = play
        sources[role] = dict(notebook=pin, report=row["report"], archive=row["archive"]["sha256"],
                             ordered_requests=card["ordered_requests"], matching=replay["matching"],
                             score=play["score"], contacts=play["contacts"],
                             taps=[tap for tap in play["taps"] if tap["request"] <= 642])
    verify_motion(cameras)
    scores = {"30": [], "60": []}
    for trial, delay in zip(panel["pairs"][1:], (250, 450, 650, 850, 1050, 1250), strict=True):
        assert trial["delay_ms"] == delay and trial["seconds"] == 60
        for rows in scores.values():
            rows.append(dict(delay_ms=delay))
        for role, pin in PLAYERS.items():
            arm = trial["live"][role]
            report = style["pinned"](episodes / str(delay) / (role + ".json"), arm["report"])
            assert report["notebook"] == report["replay"]["notebook"] == pin
            assert report["recorded"]["steps"] == report["replay"]["matching"]
            for checkpoint, rows in scores.items():
                score = report["recorded"]["scores"][checkpoint]
                assert score["frame"] <= int(checkpoint) * FPS and len(score["jpegs"]) == 2
                rows[-1][role] = score["points"]
            assert scores["60"][-1][role] == arm["points"]["60"]
    assert all(row["parent"] < row["candidate"] for row in scores["30"])
    assert all(row["parent"] > row["candidate"] for row in scores["60"][-2:])
    assert panel["selected"] == PLAYERS["parent"] and not panel["panel_passed"]
    return cameras, dict(summary=style["digest"](summary), seed=pair["seed"], delay_ms=250,
                         first_different_request=60, first_different_picture=66,
                         players=sources, results=scores)


def storyboard():
    scenes = []

    def clip(start, end, copies, title, caption, mode="play"):
        scenes.append(dict(first=start, last=end, copies=copies, title=title, caption=caption, mode=mode))

    def pause(tick, seconds, *args):
        clip(tick, tick, round(seconds * FPS), *args)

    pause(44, 3.0, "One delayed jump", "I added 250 ms to the same tap for both players.")
    clip(45, 56, 5, "The game keeps moving", "Space makes the green block jump and turn.")
    pause(56, 6.0, "How SDCP 49 spots the turn", "It checks the direction before it steers.", "detail")
    clip(57, 60, 5, "SDCP 49 asks for a turn", "The request takes effect in 200 ms.")
    pause(60, 1.8, "SDCP 49 asks for a turn", "The request takes effect in 200 ms.")
    clip(61, 68, 6, "Watch the right block turn", "The key goes down at 3.20 seconds.")
    pause(68, 2.0, "Same ledge, different approaches", "The next tap sends them opposite ways.")
    clip(69, 84, 3, "Watch the next jump", "SDCP 49 heads straight for the right ledge.")
    clip(85, 134, 2, "Both reach the second ledge", "Count the taps since the first landing.", "crossing")
    clip(135, 184, 2, "Two more ledges", "The circles mark where each block lands.", "contacts")
    clip(540, 642, 1, "Jump ahead to 27 seconds", "Follow the block on the left as it falls.", "contacts")
    pause(642, 2.1, "First round over on the left", "SDCP 49 has just landed again.", "contacts")
    pause(642, 4.0, "Best score at +250 ms", "Both scores stayed visible for two frames.", "result")
    pause(642, 7.0, "At 30 seconds, SDCP 49 led all six",
          "Then I let the clock run another 30 seconds.", "30")
    pause(642, 9.0, "At 60 seconds, it led three",
          "SDCP 48 won both new tests. I kept it.", "60")
    return scenes


def detail(view):
    """Show the actual eight pictures around delivery. Both players saw the same scene."""
    for row, label in enumerate(("Four frames show the block moving left", "The next four show it rising to the right")):
        y = 244 + 392 * row
        view.text(48, y, label, 40, MINT if row else PAPER, True, 1104)
        for column in range(4):
            tick = 49 + 4 * row + column
            x = 48 + 280 * column
            tile = view.frame(GAME, "candidate", tick).crop(DETAIL)
            view.canvas.paste(tile.resize((264, 264), Image.Resampling.NEAREST), (x, y + 58))
            view.text(x + 132, y + 338, f"{tick / FPS:.2f} s", 29, DIM, True, anchor="mt")


def panel(view, tick, mode):
    for i, (role, color) in enumerate(zip(PLAYERS, (ORANGE, MINT), strict=True)):
        x = 48 + i * 568
        player = view.cameras[GAME][role]
        result = mode == "result"
        frame = player["score"]["frame"] if result else tick
        if result:
            label = f"At {frame / FPS:.2f} s"
        elif mode == "contacts":
            label = f"{sum(f <= tick for f in player['contacts'])} landings"
        elif mode == "crossing":
            taps = sum(67 < t["down"] <= tick for t in player["taps"])
            label = "1 tap" if taps == 1 else f"{taps} taps"
        else:
            label = f"{sum(t['down'] <= tick for t in player['taps'])} taps"
        view.text(x, 247, f"SDCP {48 + i}", 43, color, True)
        view.text(x + 536, 254, label, 35, PAPER, True, 285, "rt")
        board = view.frame(GAME, role, frame).crop(BOARD)
        view.canvas.paste(board.resize((536, 536), Image.Resampling.NEAREST), (x, 314))
        view.draw.rectangle((x, 850, x + 535, 856), color)
        if result:
            view.text(x + 268, 901, f"{player['score']['points']:,} points", 74, color, True, 530, "mt")
            continue

        def point(t):
            position = player["positions"][t]
            return x + round((position.x - 60) * 2.68), 314 + round(position.y * 2.68)

        for t in range(max(38, tick - 9), tick - 3, 2):
            cx, cy = point(t)
            view.draw.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill="#00614f")
        if any(0 <= tick - f < 4 for f in player["contacts"]):
            cx, cy = point(tick)
            view.draw.ellipse((cx - 33, cy - 33, cx + 33, cy + 33), outline="#00614f", width=5)
        down = tick in player["down"]
        pending = any(t["request"] <= tick < t["down"] for t in player["taps"])
        view.draw.rounded_rectangle((x, 899, x + 252, 978), 14, color if down else LINE)
        view.text(x + 126, 922, "Space down" if down else "Space up", 35,
                  INK if down else PAPER, True, 236, "mt")
        state = "Tap queued" if pending else "Waiting"
        view.text(x + 535, 921, "100 ms" if down else state, 37, color, True, anchor="rt")


def results(view, rows):
    view.text(51, 230, "Best score so far with one reply delayed", 40, DIM, True)
    view.text(51, 337, "Extra delay", 41, DIM, True)
    view.text(741, 337, "SDCP 48", 41, ORANGE, True, anchor="rt")
    view.text(1148, 337, "SDCP 49", 41, MINT, True, anchor="rt")
    for i, row in enumerate(rows):
        y = 410 + i * 99
        if i >= 4:
            view.draw.rectangle((35, y - 7, 1165, y + 91), "#142a3d")
        view.text(51, y + 13, f"{row['delay_ms']:,} ms", 48, PAPER, True)
        if i >= 4:
            view.text(342, y + 24, "NEW", 29, DIM, True)
        for role, x, color in (("parent", 741, ORANGE), ("candidate", 1148, MINT)):
            win = row[role] == max(row["parent"], row["candidate"])
            view.text(x, y + 8, f"{row[role]:,}", 57, color if win else DIM, True, anchor="rt")


def paint(view, scene, tick, scores):
    view.canvas = Image.new("RGB", (SIZE, SIZE), INK)
    view.draw = ImageDraw.Draw(view.canvas)
    mode = scene["mode"]
    view.text(48, 44, "SDCP    /    JUJUMP", 32, MINT, True)
    if mode == "result" or mode in scores:
        label = "LOCAL PRACTICE"
    elif mode == "detail":
        label = "CAMERA DETAIL"
    else:
        label = "PAUSED" if scene["first"] == scene["last"] else f"{scene['copies']}× SLOWER"
        if scene["copies"] == 1:
            label = "REAL TIME"
        view.text(600, 44, f"{tick / FPS:.2f} s", 34, PAPER, True, anchor="mt")
    view.text(1152, 44, label, 32, DIM, True, anchor="rt")
    view.text(48, 120, scene["title"], 69, PAPER, True, 1104)
    if mode == "detail":
        detail(view)
    elif mode in scores:
        results(view, scores[mode])
    else:
        panel(view, tick, mode)
    view.draw.line((48, 1030, 1152, 1030), LINE, 3)
    view.text(600, 1086, scene["caption"], 46, PAPER, True, 1104, "mt")
    return view.canvas


def render(benchmarks, episodes, output, root):
    style = run_path(str(benchmarks / "round-entry/still-questions/film.py"))
    cameras, sources = footage(benchmarks, episodes, root, style)
    view = style["Renderer"](benchmarks.parent / "site/fonts", root, {GAME: cameras}, sources)
    scenes = storyboard()
    encoded = root / "film.mp4"
    command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{SIZE}x{SIZE}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(encoded)]
    frames = 0
    with Popen(command, stdin=PIPE) as encoder:
        with encoder.stdin:
            for scene in scenes:
                scene["starts_at_s"] = frames / FPS
                for tick in range(scene["first"], scene["last"] + 1):
                    pixels = paint(view, scene, tick, sources["results"]).tobytes()
                    for _ in range(scene["copies"]):
                        encoder.stdin.write(pixels)
                        frames += 1
        assert encoder.wait() == 0
    assert frames == 1177
    link(encoded, output)
    return dict(video=style["digest"](output), game=GAME, sources=sources, fps=FPS, frames=frames,
                seconds=frames / FPS, scenes=scenes, board_crop=BOARD, detail_crop=DETAIL,
                original_jpegs={GAME: {role: sorted(keys) for role, keys in view.used[GAME].items()}})


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "episodes", "output"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        raise FileExistsError(args.output)
    with TemporaryDirectory(dir=args.output.parent) as temp:
        print(json.dumps(render(args.benchmarks, args.episodes, args.output, Path(temp)), indent=2, allow_nan=False))
