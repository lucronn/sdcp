"""Drive the frozen participant on previously archived pickup and collection pictures."""

import argparse
import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "racing-pickups"
COURSES = HERE.parent / "racing-health/courses"


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def action_of(driver, obs):
    action = driver.step(obs, [])
    return [action.tool, action.params]


def mask_count(agent, obs, box):
    colors = agent.race_colors(agent.track_image(obs.image))
    player = agent.track_player(colors.car, colors.filled)
    candidate = agent.racing_pickup_bodies(colors.pickups, player, colors.hazards)
    assert not ImageChops.subtract(candidate, colors.pickups).getbbox()
    return candidate.crop(box).histogram()[255]


def courses(agent):
    from fast_courses import FastCourse

    results = []
    for entry in read(PRIOR / "course-pictures.json"):
        ledger = read(PRIOR / "course-runs" / f"{entry['index']:02d}-base.json.gz")
        game = FastCourse(ledger["seed"], False)
        game.rates = ledger["rates"]
        driver = agent.Agent()
        for frame, digest, tool, params, _ in ledger["turns"]:
            obs = game.observation()
            assert obs.frame == frame and sha256(obs.image).hexdigest() == digest
            new = action_of(driver, obs)
            assert new == [tool, params]
            if frame == entry["frame"]:
                assert digest == entry["photo"]
                visible = mask_count(agent, obs, entry["pickup_box"])
                assert visible == entry["raw_blue"] and new != entry["candidate"]
                results.append(
                    {
                        "seed": ledger["seed"],
                        "frame": frame,
                        "photo": digest,
                        "visible": visible,
                        "action": new,
                    }
                )
                break
            game.advance(SimpleNamespace(tool=tool, params=params))
        else:
            raise ValueError("missing regression frame")
    assert len(results) == 3
    return results


def cloud(agent):
    packets = read(PRIOR / "matched-inputs/packets.json")
    photos = {}
    for folder in (PRIOR / "races/a/parent/opening", PRIOR / "matched-inputs/strips"):
        for path in folder.glob("*.jpg"):
            data = path.read_bytes()
            photos[sha256(data).hexdigest()] = data
    rows = {
        row["frame"]: row
        for row in map(
            json.loads,
            gzip.decompress(
                (PRIOR / "races/a/candidate/turns.jsonl.gz").read_bytes()
            ).splitlines(),
        )
    }
    driver = agent.Agent()
    for record in packets:
        obs = SimpleNamespace(
            **{
                **record,
                "image": photos[record["image"]],
                "frames": [(t, photos[key]) for t, key in record["frames"]],
            }
        )
        row = rows[obs.frame]
        assert record["image"] == row["image_sha256"]
        action = action_of(driver, obs)
        assert action == [row["tool"], row["params"]]
    box = (105, 123, 149, 171)
    raw = (
        agent.race_colors(agent.track_image(obs.image))
        .pickups.crop(box)
        .histogram()[255]
    )
    kept = mask_count(agent, obs, box)
    assert (len(packets), obs.frame, raw, kept, action) == (24, 96, 70, 0, ["skip", {}])
    return {
        "decisions": len(packets),
        "frame": obs.frame,
        "photo": record["image"],
        "blue": raw,
        "kept": kept,
        "action": action,
    }


def boundaries(agent):
    player = (54, 54, 0.5)

    def check(name, box, obstacle, expect):
        blue = Image.new("L", (64, 64))
        if box:
            blue.paste(255, box)
        orange = Image.new("L", blue.size)
        if obstacle:
            orange.paste(255, obstacle)
        actual = agent.racing_pickup_bodies(blue, player, orange)
        assert not ImageChops.subtract(actual, blue).getbbox()
        assert actual.histogram()[255] == expect, name
        return name

    return [
        check("solid", (30, 28, 38, 36), None, 64),
        check("empty", None, None, 0),
        check("car", (52, 52, 60, 60), None, 0),
        check("clipped at top", (27, 0, 35, 3), None, 24),
        check("clipped at right", (62, 13, 64, 21), None, 16),
        check("two pixel gap beside obstacle", (22, 22, 24, 29), (13, 22, 20, 30), 14),
        check("distant obstacle", (22, 22, 24, 29), (8, 22, 16, 30), 0),
        check("single orange speck", (22, 22, 24, 29), (20, 22, 21, 23), 0),
        check("small fleck beside obstacle", (22, 22, 25, 25), (13, 22, 22, 30), 0),
        check("unsupported blue strip", (22, 22, 24, 29), None, 0),
    ]


def main(runtime, official):
    sys.path[:0] = [str(runtime.resolve()), str(official.resolve()), str(COURSES)]
    import agent

    expected = read(HERE / "identity.json")["candidate_agent"]
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == expected
    return {
        "source": expected,
        "boundaries": boundaries(agent),
        "partials": courses(agent),
        "collection": cloud(agent),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("official", type=Path)
    args = parser.parse_args()
    print(json.dumps(main(args.runtime, args.official), indent=2))
