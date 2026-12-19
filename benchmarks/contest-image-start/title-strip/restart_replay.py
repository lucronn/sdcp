"""Replay both notebooks on the original decision histories, including real finish cards."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent.parent
sys.path.insert(0, str(BENCH / "held-out-racing"))
from replay import Film  # noqa: E402


def read(path):
    return json.loads(path.read_bytes())


def films():
    for course in ("a", "b"):
        for actor in ("guard", "local", "offline"):
            yield (
                course + "/" + actor,
                Film(BENCH / "race-local-restart/races" / course / actor),
            )


def record(runtime, kit, role, out):
    expected = read(HERE / "identity.json")[role + "_agent"]
    assert sha256((runtime / "agent.py").read_bytes()).hexdigest() == expected
    sys.path[:0] = [str(runtime), str(kit)]
    import agent

    assert Path(agent.__file__).resolve() == runtime / "agent.py"
    assert hasattr(agent, "race_title_present") == (role == "candidate")
    brief = read(kit / "games.json")["games"]["off_line"]
    info = {k: brief[k] for k in ("description", "controls")}
    info.update(width=640, height=640, fps=20, grid_frames=4)
    actions = {}
    for name, film in films():
        player = agent.Agent()
        log = []
        for row in film.decisions:
            frame = row["frame"]

            def pictures(key):
                assert all(film.digest(n) == h for n, h in row[key])
                return [(n / 20, film.jpeg(n)) for n, h in row[key]]

            obs = SimpleNamespace(
                info=info,
                image=film.jpeg(frame),
                frame=frame,
                elapsed_s=frame / 20,
                held=row["held"],
                program=row["program"],
                last_action=row["previous_receipt"],
                frames=pictures("strip"),
                history=pictures("history"),
            )
            known = player.race_scroll.next_car is not None
            move = player.step(obs, [])
            log.append([frame, row["photo"], move.tool, move.params, known])
        actions[name] = log
    data = {"agent": expected, "role": role, "races": actions}
    out.write_bytes(
        gzip.compress(json.dumps(data, separators=(",", ":")).encode(), mtime=0)
    )


def check():
    identity = read(HERE / "identity.json")
    actions = []
    for role in ("parent", "candidate"):
        with gzip.open(HERE / ("restart-" + role + ".json.gz")) as source:
            data = json.load(source)
        assert data["role"] == role and data["agent"] == identity[role + "_agent"]
        actions.append(data["races"])
    assert actions[0] == actions[1]
    races = {}
    for name, film in films():
        pts = film.optical()
        printed = read(film.folder / "printed.json")
        cards = {
            p["frame"]
            for p in printed
            if p["kind"] == "card" and p["hash"] == film.digest(p["frame"])
        }
        intervals = []
        start = None
        for i, (frame, screen, _) in enumerate(pts):
            if i and pts[i - 1][1] == "racing" and screen == "menu":
                start = frame
            if start is not None and (screen != "menu" or frame == len(pts)):
                end = frame if screen == "menu" else frame - 1
                intervals.append((start, end))
                start = None
        rows = actions[0][name]
        finish_presses = known_car = 0
        confirmed = {
            span for span in intervals if any(span[0] <= n <= span[1] for n in cards)
        }
        seen = set()
        for (n, h, tool, params, known), recorded in zip(
            rows, film.decisions, strict=True
        ):
            assert n == recorded["frame"] and h == recorded["photo"] == film.digest(n)
            assert (pts[n - 1][1] == "menu") == (
                tool == "press_key" and params == {"key": "Space"}
            )
            span = next((s for s in confirmed if s[0] <= n <= s[1]), None)
            if span:
                seen.add(span)
                finish_presses += 1
                known_car += known
        races[name] = {
            "decisions": len(rows),
            "road_to_menu_transitions": len(intervals),
            "printed_finish_cards": len(confirmed),
            "finish_cards_observed_at_decision": len(seen),
            "space_on_confirmed_card": finish_presses,
            "finish_presses_after_car_location": known_car,
        }
    return {
        "races": races,
        "total": {
            k: sum(r[k] for r in races.values()) for k in next(iter(races.values()))
        },
    }


if __name__ == "__main__":
    if sys.argv[1:]:
        record(
            Path(sys.argv[1]).resolve(),
            Path(sys.argv[2]).resolve(),
            sys.argv[3],
            Path(sys.argv[4]),
        )
    else:
        print(json.dumps(check(), indent=2))
