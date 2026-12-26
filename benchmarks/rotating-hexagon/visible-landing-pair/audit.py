"""Reconcile both notebooks' moves, photographed scores and the original organizer clocks."""

import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from hosted import HERE, PUZZLE, read, save

sys.path.insert(0, str(PUZZLE / "contest"))
from measure import lines, matching, recording
from records import closing_crop, photo, timeline

ROLES = ("release", "trial")


def replay(folder, source, kit, role, *, pins=None, recorded=None, stop_at_difference=False):
    sys.path[:0] = [str(source), str(kit)]
    from agent import Agent
    import hexagon
    from gga.protocol import Observation, tools

    if pins is None:
        pins = read(HERE / "builds.json")[role]
    assert sha256((source / "agent.py").read_bytes()).hexdigest() == pins["agent"]
    assert sha256(Path(hexagon.__file__).read_bytes()).hexdigest() == pins["hexagon"]
    receipt = read(folder / "practice.json")
    recorded = pins if recorded is None else recorded
    assert receipt["notebook_sha256"] == recorded["notebook"]
    assert receipt["source_sha256"] == recorded["agent"]
    packets, frames = timeline(folder)
    turns = lines(folder / "turns.jsonl")
    brief = packets[0]["info"]
    assert not {"game_id", "title", "genre"}.intersection(brief)
    catalog = tools(brief["width"], brief["height"])
    player = Agent()

    @lru_cache(maxsize=12)
    def image(key):
        raw = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        return raw

    for index, (pkt, turn) in enumerate(zip(packets, turns, strict=True)):
        assert (pkt["frame"], pkt["image"]) == (turn["frame"], turn["image_sha256"])
        info = {
            **brief,
            **(pkt.get("info") or {}),
            "remaining_s": round(60 * receipt["minutes"] - pkt["seconds"], 5),
        }
        obs = Observation(
            image=image(pkt["image"]),
            elapsed_s=pkt["seconds"],
            frame=pkt["frame"],
            info=info,
            held=pkt["held"],
            frames=[(t, image(k)) for t, k in pkt["recent"]],
            last_action=turn["previous"],
        )
        action = player.step(obs, catalog)
        if stop_at_difference and (action.tool, action.params) != (turn["tool"], turn["params"]):
            return dict(matching_replies=index, frame=pkt["frame"], seconds=pkt["seconds"],
                        picture=pkt["image"], recorded=[turn["tool"], turn["params"]],
                        replayed=[action.tool, action.params])
        assert (action.tool, action.params) == (turn["tool"], turn["params"]), (
            folder,
            pkt["frame"],
        )
    acknowledgments = sum(
        bool(
            current["previous"].get("ok")
            and not current["previous"].get("dropped")
            and current["previous"].get("tool") == previous["tool"]
        )
        for previous, current in zip(turns, turns[1:])
    )
    return dict(
        replies=len(turns),
        pictures=len(frames),
        following_acknowledgments=acknowledgments,
    )


def assess(root, players):
    ids = read(HERE / "builds.json")
    courses = read(HERE / "courses.json")
    labels = read(HERE / "scores.json")
    images, selected = set(), {}
    for name, course in courses.items():
        evidence = root / name / "evidence"
        host = read(evidence / "host.json")
        assert (
            host["course"] == name
            and host["system"] == "Linux"
            and host["builds"] == ids
        )
        assert host["stage"]["verified_files"] == 102 and host["package"] == read(
            HERE / "package.json"
        )
        attempts = {}
        for attempt in ("first", "repeat"):
            dest = evidence / attempt
            if not dest.is_dir():
                continue
            data, inputs, photos = {}, {}, {}
            for role in ROLES:
                folder = dest / role
                data[role], inputs[role], photos[role] = recording(
                    folder, course, ids[role], labels
                )
                result = subprocess.check_output(
                    [
                        sys.executable,
                        __file__,
                        "replay",
                        folder,
                        players / role,
                        players / "kit",
                        role,
                    ],
                    text=True,
                )
                data[role]["replay"] = json.loads(result)
                replayed = data[role]["replay"]
                assert (
                    replayed["replies"] == data[role]["decisions"]
                    and replayed["pictures"] == data[role]["delivered"]
                )
                data[role]["clean"] &= (
                    replayed["following_acknowledgments"] == len(inputs[role]) - 1
                )
                assert (
                    data[role]["raw_score"] is None and data[role]["written_score"] == 0
                )
                images.add(data[role]["final_picture"])
            assert data["release"]["seed"] == data["trial"]["seed"]
            if name == "august" and attempt == "first":
                for item in read(HERE / "score-checkpoints.json"):
                    for role in ROLES:
                        label = item[role]
                        key = photos[role][item["frame"]]
                        assert key == label["picture"]
                        crop = closing_crop(photo(dest / role / "pictures", key))
                        assert sha256(crop.tobytes()).hexdigest() == label["crop_sha256"]
            responses = matching(inputs["release"], inputs["trial"])
            pictures = matching(photos["release"], photos["trial"])
            first = responses["first_difference"]
            before = (
                None
                if first is None
                else {
                    r: dict(image=photos[r].get(first), reply=inputs[r].get(first))
                    for r in ROLES
                }
            )
            attempts[attempt] = dict(
                players=data,
                controls=responses,
                pictures=pictures,
                clock=all(row["clock"] for row in data.values()),
                clean=all(row["clean"] for row in data.values()),
                first_changed_turn=before,
            )
        assert ("repeat" in attempts) == (not attempts["first"]["clock"])
        used = "repeat" if "repeat" in attempts else "first"
        selected[name] = dict(attempts=attempts, used=used)
    assert images == set(labels)
    by = {n: v["attempts"][v["used"]] for n, v in selected.items()}
    totals = {}
    for group in ("familiar", "new"):
        totals[group] = {}
        for role in ROLES:
            values = [
                by[n]["players"][role]["score"]["value"]
                for n, c in courses.items()
                if c["group"] == group
            ]
            totals[group][role] = (
                sum(values) if all(v is not None for v in values) else None
            )
    readable = all(
        score is not None for group in totals.values() for score in group.values()
    )
    gates = dict(
        clocks=all(v["clock"] and v["clean"] for v in by.values()),
        readable=readable,
        familiar_total=readable
        and totals["familiar"]["trial"] >= totals["familiar"]["release"],
        new_total=readable and totals["new"]["trial"] > totals["new"]["release"],
        no_new_loss=readable
        and all(
            by[n]["players"]["trial"]["score"]["value"]
            >= by[n]["players"]["release"]["score"]["value"]
            for n, c in courses.items()
            if c["group"] == "new"
        ),
    )
    return dict(
        courses=selected, totals=totals, gates=gates, passes_boards=all(gates.values())
    )


def print_cards(root, output, courses=None):
    from PIL import Image, ImageDraw, ImageFont

    if courses is None:
        courses = read(HERE / "courses.json")
    folders = [
        (n, a, r, root / n / "evidence" / a / r)
        for n in courses
        for a in ("first", "repeat")
        for r in ROLES
        if (root / n / "evidence" / a / r / "pictures.json").is_file()
    ]
    pairs = list(dict.fromkeys((n, a) for n, a, _, _ in folders))
    out = Image.new("RGB", (1020, 365 * len(pairs)), "#f6f3e9")
    draw = ImageDraw.Draw(out)
    font = ImageFont.truetype(str(HERE.parents[2] / "site/fonts/dm-sans-bold.ttf"), 22)
    keys = {}
    for n, a, r, folder in folders:
        _, frames = timeline(folder)
        tick = max(frames)
        key = frames[tick]
        picture = photo(folder / "pictures", key)
        x, y = (15 + ROLES.index(r) * 505, pairs.index((n, a)) * 365)
        draw.text(
            (x, y + 6),
            f"{n.title()} · {r} · {a} · {tick / 20:.2f} s",
            font=font,
            fill="#182b25",
        )
        picture.thumbnail((482, 320))
        out.paste(picture, (x, y + 38))
        keys["/".join((n, a, r))] = key
    out.save(output)
    print(json.dumps(keys))


if __name__ == "__main__":
    if sys.argv[1] == "replay":
        print(json.dumps(replay(*map(Path, sys.argv[2:5]), sys.argv[5])))
    elif sys.argv[1] == "cards":
        print_cards(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("root", type=Path)
        parser.add_argument("players", type=Path)
        parser.add_argument("--check", action="store_true")
        args = parser.parse_args()
        report = assess(args.root.resolve(), args.players.resolve())
        if args.check:
            assert report == read(HERE / "results.json")
        else:
            save(HERE / "results.json", report)
        print(report["totals"], report["gates"])
