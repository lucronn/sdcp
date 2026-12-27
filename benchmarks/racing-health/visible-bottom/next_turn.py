"""Restore the common first 32 commands, then swap one measured input at a time."""
from copy import deepcopy
from functools import partial
from hashlib import sha256
from itertools import islice
import json
from pathlib import Path
import sys
from unittest.mock import patch

from PIL import ImageChops

from film import label, WHITE, MUTED, INK, ORANGE, GREEN
from hosts import HERE, CameraPath, mac_rows, paired_cameras, read
from check_finish import camera_turns
from outline_audit import native_center, native_bottom


def inspect(prefix, request, tools, jpeg, *, row=None, swap_y=False, swap_health=False, other=None,
            outline=None):
    import agent
    from gga.protocol import Observation

    incoming = dict(request, image=jpeg, frames=[*request["frames"][:-1], (request["elapsed_s"], jpeg)])
    colors, locate = agent.race_colors, agent.track_player
    measured = {}
    masks = None

    def substitute(image):
        nonlocal masks
        masks = colors(image)
        if row is not None:
            masks.car.paste(row[1], row[0])
        return masks

    def detect(ink, fill, near=None):
        player = locate(ink, fill, near)
        if outline is not None:
            player = outline(masks, player)
        x, y, health = player
        if swap_y:
            y = other["center"][1]
        if swap_health:
            health = other["filled"] / 143
        measured.update(center=[x, y], filled=round(health * 143))
        return x, y, health

    with patch.object(agent, "race_colors", substitute), patch.object(agent, "track_player", detect):
        reply = deepcopy(prefix).step(Observation(**incoming), tools)
    return dict(**measured, command=[reply.tool, reply.params])


def compare(prefix, request, tools, images, expected):
    import agent
    from seam import outlined_player

    colors = {host: agent.race_colors(agent.track_image(raw)) for host, raw in images.items()}
    a, b = colors["ubuntu"], colors["mac"]
    assert ImageChops.difference(a.hazards, b.hazards).getbbox() is None
    assert ImageChops.difference(a.line, b.line).getbbox() is None
    lower = (0, 128, 256, 256)
    assert ImageChops.difference(a.filled, b.filled).crop(lower).getbbox() is None
    delta = ImageChops.difference(a.car, b.car)
    box = delta.crop(lower).getbbox()
    left, top, right, bottom = box
    box = (left, top + 128, right, bottom + 128)
    assert bottom == top + 1 and delta.crop(box).getextrema() == (255, 255)
    base = {side: inspect(prefix, request, tools, jpeg) for side, jpeg in images.items()}
    outcomes = {}
    for side, other in (("mac", "ubuntu"), ("ubuntu", "mac")):
        jpeg = images[side]
        current, alternate = base[side], base[other]
        assert current["command"] == expected[side]

        def variant(**changes):
            return inspect(prefix, request, tools, jpeg, other=alternate, **changes)

        x, y = current["center"]
        outcomes[side] = dict(image=sha256(jpeg).hexdigest(), observed=current,
                              native_center=native_center(jpeg, (x, y)), first_clear_row=native_bottom(jpeg, x, y),
                              exchange_row=variant(row=(box, colors[other].car.crop(box))),
                              exchange_y=variant(swap_y=True), exchange_health=variant(swap_health=True),
                              outlined=variant(outline=outlined_player))
    return dict(changed_car_mask_box=box, different_car_pixels=right - left, outcomes=outcomes)


def check(mac, trial, kit, crash, output):
    sys.path[:0] = [str(trial), str(kit)]
    import agent
    from gga.protocol import Observation
    from kaggle_evaluation.core.relay import Client

    pins = read(HERE / "package.json")
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == pins["agent"]
    assert read(mac / "practice.json")["notebook_sha256"] == pins["notebook"]
    mac_turns = mac_rows(mac)
    metadata = read(crash / "off_line-archive.json")
    prefix = agent.Agent()
    with paired_cameras(metadata) as archive:
        folder = CameraPath(archive, at="trial/off_line/")
        assert read(folder / "practice.json")["notebook_sha256"] == pins["notebook"]
        stream = camera_turns(folder, 2999, partial(Client.serialize_request, None))
        for linux, ctx, request, tools, _ in islice(stream, 60):
            frame = request["frame"]
            local = mac_turns[frame // 4 - 1]
            assert frame == linux["frame"] == local["frame"]
            expected = {k: [row["tool"], row["params"]] for k, row in (("mac", local), ("ubuntu", linux))}
            if expected["mac"] != expected["ubuntu"]:
                images = dict(mac=(mac / "opening" / f"{frame:05d}.jpg").read_bytes(), ubuntu=request["image"])
                assert linux["race_score"] == local["race_score"]
                result = compare(prefix, request, tools, images, expected)
                output.mkdir(exist_ok=True, parents=True)
                for host, data in images.items():
                    (output / f"{host}-{frame}.jpg").write_bytes(data)
                return dict(frame=frame, seconds=frame / 20, prefix=frame // 4 - 1, score=linux["race_score"],
                            notebook=pins["notebook"], wire=ctx["wire_sha256"], archive=metadata["sha256"], **result)
            reply = prefix.step(Observation(**request), tools)
            assert [reply.tool, reply.params] == expected["ubuntu"]
    raise ValueError("No differing command in the opening")



def figure(directory, result):
    from PIL import Image, ImageDraw

    import agent

    assert result["frame"] == 132 and result["score"] == 30 and result["different_car_pixels"] == 14
    image = Image.new("RGB", (1280, 720), INK)
    draw = ImageDraw.Draw(image)
    label(draw, 42, 34, "Where the cameras disagreed next", 42, WHITE, True)
    label(draw, 44, 103, "6.60 seconds    /    32 matching commands    /    Both scores read 30", 24, MUTED)
    for host, left in (("ubuntu", 44), ("mac", 661)):
        entry = result["outcomes"][host]
        jpeg = (directory / (host + "-132.jpg")).read_bytes()
        assert sha256(jpeg).hexdigest() == entry["image"]
        screen = agent.track_image(jpeg)
        ink = agent.race_colors(screen).car
        box = (118, 150, 138, 170)
        label(draw, left, 171, "Ubuntu" if host == "ubuntu" else "Mac", 30, WHITE, True)
        for x, source_image, caption in ((left, screen, "Picture"), (left + 292, ink, "Detected car")):
            label(draw, x, 228, caption, 21, MUTED)
            crop = source_image.crop(box).resize((280, 280), Image.Resampling.NEAREST)
            image.paste(crop, (x, 266))
        x0, y0, x1, y1 = result["changed_car_mask_box"]
        rect = (left + 292 + 14 * (x0 - box[0]) - 2, 266 + 14 * (y0 - box[1]) - 2,
                left + 292 + 14 * (x1 - box[0]) + 1, 266 + 14 * (y1 - box[1]) + 1)
        draw.rectangle(rect, outline=ORANGE if host == "ubuntu" else GREEN, width=3)
        row = entry["observed"]["center"][1]
        move = "Wait" if entry["observed"]["command"][0] == "skip" else "One tick up"
        label(draw, left, 574, f"Center row {row}    /    {move}", 26, WHITE, True)
    draw.line((44, 632, 1236, 632), fill="#375058", width=2)
    label(draw, 44, 660, "The Ubuntu detector missed 14 pixels inside the car. Both original pictures put its center on row 160.", 23)
    image.save(directory / "new-turn.png")

if __name__ == "__main__":
    mac, trial, kit, crash, output = (Path(arg).resolve() for arg in sys.argv[1:])
    report = check(mac, trial, kit, crash, output)
    figure(output, report)
    (output / "next-turn.json").write_text(json.dumps(report, indent=2) + "\n")
