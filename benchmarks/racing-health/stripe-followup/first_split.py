"""Replay a common steering history, then exchange original colors in one image row."""
from copy import deepcopy
from functools import partial
from hashlib import sha256
from itertools import combinations, islice
import json
from pathlib import Path
import sys
from unittest.mock import patch
from zipfile import Path as CameraPath

from check_finish import HERE, ORIGINAL, camera_turns, paired_cameras, read

SCORES = HERE / "scores"


def common_prefix():
    import agent
    from gga.protocol import Observation
    from kaggle_evaluation.core.relay import Client

    rows = read(SCORES / "mac-first-turns.json")
    agent_hash = read(HERE.parent / "one-step-in-reserve/package.json")["agent"]
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == agent_hash
    prefix = agent.Agent()
    with paired_cameras(read(ORIGINAL / "crash/off_line-archive.json")) as archive:
        folder = CameraPath(archive, at="trial/off_line/")
        turns = camera_turns(folder, 2999, partial(Client.serialize_request, None))
        for mac, (linux, _, raw, tools, _) in zip(rows, islice(turns, len(rows)), strict=True):
            assert linux["frame"] == mac["frame"] and linux["race_score"] == mac["race_score"]
            assert linux["race_line"] == mac["race_line"]
            left = [linux["tool"], linux["params"]]
            right = [mac["tool"], mac["params"]]
            if left != right:
                assert mac["frame"] == rows[-1]["frame"] == 64
                assert raw["image"] == (SCORES / "ubuntu-64.jpg").read_bytes()
                assert sha256((SCORES / "mac-64.jpg").read_bytes()).hexdigest() == mac["image_sha256"]
                return prefix, raw, tools, {"ubuntu": left, "mac": right}
            reply = prefix.step(Observation(**raw), tools)
            assert [reply.tool, reply.params] == left
    raise ValueError("Missing steering difference")


def inspect(prefix, raw, tools, jpeg, replacement, pixels):
    import agent
    from gga.protocol import Observation

    # Keep all previous requests, pending keys and clocks fixed. Replace only
    # the last supplied image and its duplicate in the four-picture packet.
    incoming = dict(raw, image=jpeg, frames=[*raw["frames"][:-1], (raw["elapsed_s"], jpeg)])
    colors, course = agent.race_colors, agent.track_course
    measured = {}

    def change_pixels(image):
        board = image.copy()
        for position in pixels:
            board.putpixel(position, replacement.getpixel(position))
        return colors(board)

    def record(line, hazards, pickups, player, obs, speed, **options):
        measured.update(x=player[0], y=player[1], filled=round(player[2] * 143), speed=speed)
        result = course(line, hazards, pickups, player, obs, speed, **options)
        measured["plan"] = result
        # At the original geometry, vary just the fill count across the
        # two adjacent values that separate these decisions.
        measured["at_boundary"] = {
            count: course(line, hazards, pickups, (*player[:2], count / 143), obs, speed, **options)
            for count in (77, 78)
        }
        return result

    driver = deepcopy(prefix)
    with patch.object(agent, "race_colors", change_pixels), patch.object(agent, "track_course", record):
        reply = driver.step(Observation(**incoming), tools)
    return dict(exchanged=pixels, **measured, command=[reply.tool, reply.params])


def compare():
    import agent

    prefix, raw, tools, actions = common_prefix()
    images = {key: (SCORES / f"{key}-64.jpg").read_bytes() for key in actions}
    boards = {key: agent.track_image(jpeg) for key, jpeg in images.items()}
    masks = {key: agent.race_colors(board).filled for key, board in boards.items()}
    pixels = [(x, 203) for x in range(121, 137)
              if masks["mac"].getpixel((x, 203)) != masks["ubuntu"].getpixel((x, 203))]
    assert len(pixels) == 3
    report = {}
    for key, other in (("ubuntu", "mac"), ("mac", "ubuntu")):
        tests = [inspect(prefix, raw, tools, images[key], boards[other], points)
                 for size in range(4) for points in combinations(pixels, size)]
        assert tests[0]["command"] == actions[key]
        report[key] = dict(jpeg=sha256(images[key]).hexdigest(),
                           rgb=[boards[key].getpixel(point) for point in pixels], tests=tests)
    return dict(frame=raw["frame"], prefix_replies=15, pixels=pixels, outcomes=report)


def figure(report, dest):
    import agent
    from PIL import Image, ImageDraw, ImageFont

    sheet = Image.new("RGB", (1280, 736), "#101b20")
    draw = ImageDraw.Draw(sheet)
    fonts = HERE.parents[2] / "site/fonts"

    def label(x, y, words, size, color="#f7f6ee", *, bold=False):
        face = ImageFont.truetype(str(fonts / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)
        draw.text((x, y), words, fill=color, font=face, anchor="lt")

    label(42, 31, "Two pixels changed the steering", 41, bold=True)
    label(44, 93, "Same notebook and road. The first different command came at 3.20 seconds.", 24, "#b8c6c8")
    for key, x, heading in (("ubuntu", 44, "Ubuntu"), ("mac", 651, "Mac")):
        tests = report["outcomes"][key]["tests"]
        base = tests[0]
        assert all((row["command"] == base["command"]) == (len(row["exchanged"]) < 2)
                   for row in tests)
        image = agent.track_image((SCORES / (key + "-64.jpg")).read_bytes())
        crop = image.crop((111, 191, 146, 215)).resize((560, 384), Image.Resampling.NEAREST)
        sheet.paste(crop, (x, 147))
        for col, row in report["pixels"]:
            left, top = x + (col - 111) * 16, 147 + (row - 191) * 16
            draw.rectangle((left, top, left + 15, top + 15), outline="white", width=2)
        action = "Hold" if base["command"][0] == "skip" else "Move up four ticks"
        label(x, 557, heading + "    /    " + action, 28, "#8ae8bf", bold=True)
        label(x, 603, f'Center row {base["y"]}     ·     {base["filled"]} of 143 pixels filled', 23)
    label(44, 676, "I swapped colors between the two pictures. Any two outlined pixels flipped the command.", 24, "#b8c6c8")
    sheet.save(dest)


if __name__ == "__main__":
    sys.path[:0] = [str(Path(s).resolve()) for s in sys.argv[1:3]]
    result = compare()
    figure(result, Path(sys.argv[3]))
    print(json.dumps(result, indent=2))
