"""Independently verify a pickup against the original Snake pictures and replies."""

from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import argparse
import tarfile

import numpy as np
import polars as pl
from PIL import Image

HERE = Path(__file__).resolve().parent


def contents(path):
    with tarfile.open(path, "r|xz") as archive:
        return {member.name: archive.extractfile(member).read() for member in archive}


def board(jpeg, viewport):
    with Image.open(BytesIO(jpeg)) as image:
        assert image.size == tuple(viewport)
        rgb = np.asarray(image.convert("RGB"), dtype=np.int16)
    x = (viewport[0] - 400) // 2
    y = (viewport[1] - 400) // 2
    assert (rgb[y - 1, x : x + 400].min(axis=1) > 145).mean() > 0.98
    assert (rgb[y : y + 400, x - 1].min(axis=1) > 145).mean() > 0.98
    centers = rgb[y + 8 : y + 400 : 16, x + 8 : x + 400 : 16]
    red, green, blue = centers.transpose(2, 0, 1)
    body = frozenset(
        (int(c), int(r))
        for r, c in np.argwhere((green > red + 55) & (green > blue + 55))
    )
    food = [
        (int(c), int(r)) for r, c in np.argwhere((red > green + 80) & (red > blue + 80))
    ]
    assert len(food) <= 1 and len(body) <= 625
    return body, food[0] if food else None


def count(timeline, picture, viewport):
    readings = {}
    events, resets = [], []
    previous = pending = None
    maximum = 0
    for tick, key in sorted(timeline.items()):
        if key not in readings:
            jpeg = picture(key)
            assert sha256(jpeg).hexdigest() == key
            readings[key] = board(jpeg, viewport)
        body, food = readings[key]
        maximum = max(maximum, len(body))
        if previous and tick == previous[0] + 1:
            _, old_key, old_body, old_food = previous
            if old_food is not None and body - old_body == {old_food} and old_body:
                pending = dict(
                    frame=tick,
                    old_food=old_food,
                    before_length=len(old_body),
                    before=old_key,
                    contact=key,
                )
            if len(old_body) >= 4 and len(body) == 1:
                resets.append(
                    dict(
                        frame=tick,
                        previous_length=len(old_body),
                        before=old_key,
                        after=key,
                    )
                )
                pending = None
        else:
            pending = None
        if pending and tick - pending["frame"] > 12:
            pending = None
        if (
            pending
            and food is not None
            and food != pending["old_food"]
            and len(body) > pending["before_length"]
        ):
            events.append(
                dict(
                    **pending,
                    confirmed_frame=tick,
                    new_food=food,
                    length=len(body),
                    after=key,
                )
            )
            pending = None
        previous = tick, key, body, food
    return dict(
        pickups=len(events),
        maximum_body=maximum,
        pictured_resets=len(resets),
        events=events,
        resets=resets,
    )


def game(path, protocol, role, layout, identity):
    files = contents(path)

    served = json.loads(files["served.json"])
    if role in ("trial", "early"):
        identity_file = "early-identity.json" if role == "early" else "identity.json"
        frozen = json.loads((HERE / identity_file).read_bytes())
        assert frozen["candidate"] == identity
        assert (
            served["growing_trail"] == frozen["module"]
            and served["agent"] == frozen["agent"]
        )
    else:
        assert "growing_trail" not in served
    field = {"a": "field_a", "steer": "field_a", "b": "field_b", "fresh": "field_c"}[
        layout
    ]
    size = (protocol["viewports"] | protocol["fresh_viewports"])[field]
    controls = protocol[
        "alternate_controls" if layout in ("steer", "fresh") else "controls"
    ]
    return measure_run(
        files,
        identity,
        field,
        size,
        protocol["date"],
        60,
        protocol["description"],
        controls,
        role in ("trial", "early"),
    )


def measure_run(
    files,
    identity,
    field,
    size,
    day,
    seconds,
    description,
    controls,
    arrows_only,
    *,
    picture_counter=count,
):
    def read(name):
        return json.loads(files[name])

    served, run = read("served.json"), read("practice.json")
    assert served["notebook"] == run["notebook_sha256"] == identity
    assert served["agent"] == run["source_sha256"]
    (official,) = read("gga_run_details.json")["per_game_results"]
    assert pl.read_parquet(BytesIO(files["submission.parquet"])).to_dicts() == [
        run["gateway_row"]
    ]
    packets = read("pictures.json")
    replies = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
    info = packets[0]["info"]
    assert official["game_id"] == run["game"] == field and official["status"] == "ok"
    assert (
        official["score"] is None and official["elapsed_s"] == run["game_s"] == seconds
    )
    assert run["wall_capped_s"] is None
    assert run["practice_date"] == day and official["seed"] == run["seed"]
    assert not {"title", "game_id", "genre"}.intersection(info)
    assert [info["width"], info["height"]] == size
    assert info["description"] == description and info["controls"] == controls
    assert len(packets) == len(replies) == official["steps"] == run["steps"]
    assert run["agent_errors"] == run["refused"] == run["dropped"] == 0
    timeline = {}
    for packet, reply in zip(packets, replies, strict=True):
        frame = packet["frame"]
        assert (
            frame == reply["frame"]
            and packet["image"] == reply["image_sha256"] == packet["recent"][-1][1]
        )
        assert [round(t * 20) for t, _ in packet["recent"]] == list(
            range(frame - 3, frame + 1)
        )
        for t, digest in packet["recent"]:
            tick = round(t * 20)
            assert tick not in timeline
            timeline[tick] = digest
        if arrows_only:
            assert reply["tool"] in {"skip", "press_key"}
            if reply["tool"] == "press_key":
                assert reply["params"]["key"] in (
                    "ArrowLeft",
                    "ArrowRight",
                    "ArrowUp",
                    "ArrowDown",
                )
    assert len(timeline) == 4 * len(packets)
    cadence = official["cadence_stats"]
    frames = [row["frame"] for row in replies]
    assert frames == sorted(set(frames)) and set(frames).issubset(
        range(4, seconds * 20, 4)
    )
    times = sorted(row["relay_ms"] for row in replies)
    assert cadence["refused"] == cadence["dropped"] == 0 and cadence["replies"] == len(
        replies
    )
    return dict(
        notebook=identity,
        seed=run["seed"],
        opening=packets[0]["recent"],
        scheduled=len(range(4, seconds * 20, 4)),
        turns=len(packets),
        pictures=len(timeline),
        different_pictures=len(set(timeline.values())),
        actions=dict(sorted(Counter(r["tool"] for r in replies).items())),
        gateway_round_trip_ms={
            "median": median(times),
            "p95": times[(95 * len(times) + 99) // 100 - 1],
        },
        replaced=cadence["replaced"],
        **picture_counter(
            timeline, lambda key: files["pictures/" + key + ".jpg"], size
        ),
    )


def check(early=False):
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    trial = "early" if early else "trial"
    frozen = json.loads(
        (HERE / ("early-identity.json" if early else "identity.json")).read_bytes()
    )
    answer = {}
    for layout in ("a", "b", "steer", "fresh") if early else ("a", "b", "steer"):
        pair = {}
        for role, identity in (
            ("control", protocol["parent"]),
            (trial, frozen["candidate"]),
        ):
            pair[role] = game(
                HERE / "games" / f"{role}-{layout}.tar.xz",
                protocol,
                role,
                layout,
                identity,
            )
        assert pair["control"]["seed"] == pair[trial]["seed"]
        assert pair["control"]["opening"] == pair[trial]["opening"]
        answer[layout] = pair
    assert answer["a"]["control"]["seed"] != answer["b"]["control"]["seed"]
    assert answer["a"]["control"]["seed"] == answer["steer"]["control"]["seed"]
    assert answer["a"]["control"]["opening"] == answer["steer"]["control"]["opening"]
    if early:
        assert len({answer[k]["control"]["seed"] for k in ("a", "b", "fresh")}) == 3
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--early", action="store_true")
    print(json.dumps(check(parser.parse_args().early), indent=2))
