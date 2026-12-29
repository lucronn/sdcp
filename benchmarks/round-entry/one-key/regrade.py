"""Audit a single-button episode from its original organizer request ledger."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import counter
from panel import CONTROLS, digest, read


class Judge:
    def __init__(self, benchmarks, kit, cache):
        official = run_path(str(benchmarks / "independent-circuit/grade.py"))
        self.board, self.camera, self.serialize, self.validate = official["readers"](benchmarks, kit)
        self.receipt = official["receipt"]
        self.read_score = counter.reader(cache / "bundle.js")
        self.unpack = run_path(str(benchmarks / official["driver"]["READERS"][-1]))["python_cells"]

    def identity(self, notebook):
        modules = {name: sha256(body).hexdigest() for name, body in self.unpack(read(notebook))}
        assert "agent.py" in modules
        return dict(notebook=digest(notebook), modules=modules)

    def installed(self, folder, player):
        assert read(folder / "listening.json")["notebook_sha256"] == player["notebook"]
        assert all(digest(folder / name) == pin for name, pin in player["modules"].items())

    def measure(self, folder, case, role, player):
        practice, official = self.board["clock"](folder, case, player["notebook"])
        assert practice["source_sha256"] == player["modules"]["agent.py"]
        assert not any(practice["missed_reply_clocks"].values())
        steps = practice["steps"]
        views, moves, times, points = [], [], [], []
        calls, wires = Counter(), sha256()
        size = 0
        previous = pressed = first = None
        stream = self.camera(folder, steps, self.serialize)
        for tick, (row, context, obs, _, _) in zip(range(4, steps * 4 + 1, 4), stream, strict=True):
            info = obs["info"]
            assert obs["frame"] == tick and obs["elapsed_s"] == tick / 20
            assert info["remaining_s"] == round(case["seconds"] - tick / 20, 1)
            assert info["fps"] == row["fps"] == 20 and info["grid_frames"] == row["grid_frames"] == 4
            assert [info["width"], info["height"]] == case["viewport"]
            assert not {"title", "genre", "game_id", "game"}.intersection(info)
            assert all(info[key] == case["registry"][key] for key in ("controls", "description"))
            assert 0 <= row["relay_ms"] < 200, (folder.name, tick, row["relay_ms"])
            assert obs["frames"][-1][1] == obs["image"] and row["image_bytes"] == len(obs["image"])
            self.receipt(obs, previous)
            pressed = delivery(obs, previous, pressed)
            for frame, (seconds, image) in zip(range(tick - 3, tick + 1), obs["frames"], strict=True):
                assert seconds == frame / 20
                views.append(sha256(image).hexdigest())
                points.append(self.read_score(image))
            tool, params = row["tool"], row["params"]
            assert self.validate(tool, params, *case["viewport"]) == params
            if role in (*CONTROLS, "idle"):
                tap = (role == "once" and tick == 4) or (role == "periodic" and tick % 8 == 4)
                assert (tool, params) == (("press_key", {"key": "Space"}) if tap else ("skip", {}))
            if tool != "skip":
                assert tool == "press_key" and params["key"] == "Space" and pressed is None
                if first is None:
                    first = tick
            calls[tool] += 1
            times.append(row["relay_ms"])
            moves.append([tool, params])
            size += len(obs["image"])
            wires.update(bytes.fromhex(context["wire_sha256"]))
            previous = row
        assert practice["frame_hashes"] == dict(frames=steps, jpeg_bytes=size)
        assert calls["skip"] == official["cadence_stats"]["skipped"]
        scores = {}
        for seconds in sorted({min(30, case["seconds"]), case["seconds"]}):
            trace = points[:seconds * 20 - 4]
            score = counter.best(trace)
            if score["points"] > 0:
                assert first and score["frame"] > first + 4
            assert len(trace) == seconds * 20 - 4
            scores[str(seconds)] = score
        card = dict(notebook=player["notebook"], agent=practice["source_sha256"], seed=case["seed"],
                    steps=steps, receipts=steps - 1, pictures=len(views), distinct=len(set(views)),
                    calls=dict(calls), first_action=first, scores=scores,
                    browser=official["render_stats"]["browser"], ordered_requests=wires.hexdigest(),
                    relay_ms=dict(median=median(times), p95=sorted(times)[(95 * steps - 1)//100],
                                  maximum=max(times)),
                    evidence={name: digest(folder / name) for name in self.board["FILES"]})
        return card, views, moves


def delivery(obs, previous, pressed):
    """The picture precedes input. Held state and program at that same tick follow input."""
    tick = obs["frame"]
    if pressed and tick >= pressed["end_frame"]:
        pressed = None
    if previous and previous["tool"] == "press_key":
        assert not pressed
        frames = max(1, round(previous["params"].get("hold_ms", 100) / 50))
        pressed = dict(start_frame=tick, end_frame=tick + frames, keys=["Space"], buttons=[], x=None, y=None)
    program = [p for p in obs["program"] if p["keys"] or p["buttons"]]
    assert program == ([pressed] if pressed else []), (tick, program, pressed)
    assert obs["held"] == dict(keys=["Space"] if pressed else [], buttons=[], pointer=None)
    assert obs["program_left_s"] == ((pressed["end_frame"] - tick) / 20 if pressed else 0)
    return pressed


def prefix(older, newer):
    """Before the first different command takes effect the SDK must render identical pictures."""
    left, before, prior = older
    right, after, actions = newer
    assert left["browser"] == right["browser"] and left["seed"] == right["seed"]
    changes = (4 * n for n, (a, b) in enumerate(zip(prior, actions, strict=True), 1) if a != b)
    first = next(changes, None)
    common = first + 4 if first else len(before)
    common = min(common, len(before))
    if before[:common] != after[:common]:
        raise ValueError("Different pictures before the first different input")
    return dict(first_difference=first, matched_pictures=common)
