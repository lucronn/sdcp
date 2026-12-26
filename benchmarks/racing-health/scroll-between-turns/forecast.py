"""Replay each estimator on the same control cameras and grade the later visible motion."""

from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from run import HERE, ROLES, read, save
from compare import ledgers


def observations(game, source, kit, role):
    sys.path[:0] = [str(source), str(kit), str(HERE.parent / "visible-cap")]
    from agent import Agent
    from race_packets import CATALOG, restore

    pins = read(HERE / "builds.json")
    assert sha256((source / "agent.py").read_bytes()).hexdigest() == pins[role]["agent"]
    assert read(game / "practice.json")["notebook_sha256"] == pins["release"]["notebook"]
    player = Agent()
    toolset = None
    rows = {}

    @lru_cache(maxsize=64)
    def jpeg(key):
        raw = (game / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        return raw

    with (game / "packets.jsonl").open() as camera, (game / "turns.jsonl").open() as decisions:
        for record, line in zip(camera, decisions, strict=True):
            p, t = json.loads(record), json.loads(line)
            toolset = p.get(CATALOG, toolset)
            obs = SimpleNamespace(**restore(p, toolset, jpeg))
            action = player.step(obs, toolset)
            assert obs.frame == t["frame"] and p["image"] == t["image_sha256"]
            reply = [action.tool, action.params]
            if role == "release":
                assert reply == [t["tool"], t["params"]]
            meter = player.race_scroll
            rows[obs.frame] = dict(
                speed=meter.speed if meter.frame == obs.frame else None, reply=reply, picture=p["image"]
            )
    return rows


def compatible(a, b):
    return abs(a[0] - b[0]) <= 1 and abs(a[2] - b[2]) <= 1 and abs((a[3] - a[1]) - (b[3] - b[1])) <= 2


def center_y(box):
    return (box[1] + box[3] - 1) / 2


def pictured_marks(raw):
    from agent import race_colors, road_marks, track_image

    field = track_image(raw)
    return tuple(
        tuple(box)
        for box in road_marks(race_colors(field).hazards)
        if box[0] > 1 and box[2] < field.width - 1
    )


@lru_cache(maxsize=128)
def matched(before, after):
    # A repeated shape in the same column is ambiguous even when one match is closer.
    pairs = {}
    for i, a in enumerate(before):
        matches = [(j, b) for j, b in enumerate(after) if compatible(a, b)]
        if len(matches) != 1:
            continue
        j, b = matches[0]
        if sum(compatible(old, b) for old in before) == 1 and 0 < center_y(b) - center_y(a) <= 128:
            pairs[i] = j
    return pairs


def grade(game, sources, kit, traces, lookahead=12):
    sys.path[:0] = [str(sources), str(kit)]
    native = ledgers(game)[0]

    @lru_cache(maxsize=64)
    def marks(frame):
        key = native[frame]
        raw = (game / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        return pictured_marks(raw)

    sets = {"all": [], "changed": []}
    changes = []
    moves = []
    attempted = 0
    for key in sorted(traces["release"], key=int):
        f = int(key)
        left, right = (traces[r][key] for r in ROLES)
        assert left["picture"] == right["picture"] == native[f]
        if left["reply"] != right["reply"]:
            moves.append(dict(frame=f, picture=native[f], release=left["reply"], trial=right["reply"]))
        a, b = left["speed"], right["speed"]
        if a is None or b is None:
            assert a == b
            continue
        attempted += 1
        changed = a != b
        event = dict(frame=f, picture=native[f], release=a, trial=b, targets=[])
        if changed:
            changes.append(event)
        if any(t not in native for t in range(f, f + lookahead + 1)):
            continue
        first = marks(f)
        paths = {i: i for i in range(len(first))}
        for tick in range(f, f + lookahead):
            if not paths:
                break
            links = matched(marks(tick), marks(tick + 1))
            paths = {i: links[j] for i, j in paths.items() if j in links}
        for i, j in paths.items():
            final = marks(f + lookahead)[j]
            actual = center_y(final) - center_y(first[i])
            errors = (abs(a * lookahead - actual), abs(b * lookahead - actual))
            sets["all"].append(errors)
            if changed:
                sets["changed"].append(errors)
                event["targets"].append(
                    dict(
                        start=first[i],
                        end=final,
                        end_frame=f + lookahead,
                        end_picture=native[f + lookahead],
                        displacement=actual,
                        release_error=errors[0],
                        trial_error=errors[1],
                    )
                )

    def summarize(errors):
        return dict(
            tracks=len(errors),
            absolute_error_sum={role: sum(e[i] for e in errors) for i, role in enumerate(ROLES)},
            mean_absolute_error={
                role: sum(e[i] for e in errors) / len(errors) if errors else None
                for i, role in enumerate(ROLES)
            },
        )

    return dict(
        lookahead=lookahead,
        decisions=len(traces["release"]),
        racing_measurements=attempted,
        changed_rates=len(changes),
        changed_steering=len(moves),
        all=summarize(sets["all"]),
        changed=summarize(sets["changed"]),
        changes=changes,
        steering=moves,
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=lambda p: Path(p).resolve())
    cli.add_argument("case")
    cli.add_argument("operation", choices=(*ROLES, "grade"))
    cli.add_argument("output", type=Path)
    a = cli.parse_args()
    game = a.root / (a.case + "-release")
    if a.operation == "grade":
        traces = {r: read(a.root / "evidence" / (r + "-forecast-trace.json")) for r in ROLES}
        result = grade(game, a.root / "release", a.root / "kit", traces)
        print(a.case, result["changed_rates"], result["changed"], result["changed_steering"])
    else:
        result = observations(game, a.root / a.operation, a.root / "kit", a.operation)
    save(a.output, result)
