"""Exchange only observed camera bytes at the first differing move of the selected notebook."""

from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from PIL import ImageChops
from observe import CATALOG, restore
from score import parsed


def camera(race):
    @lru_cache(maxsize=32)
    def jpeg(key):
        raw = (race / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        return raw

    catalog = None
    out = {}
    for packet in parsed(race, "packets.jsonl"):
        catalog = packet.get(CATALOG, catalog)
        out[packet["frame"]] = (packet, catalog)

    def get(t):
        record, tools = out[t]
        return restore(record, tools, jpeg), tools

    return get


def action(player, obs, tools):
    result = player.step(SimpleNamespace(**obs), tools)
    return [result.tool, result.params]


def localize(agent, sources, moves, first, packets, images, features):
    centers = [row["car"] for row in features.values()]
    if any(c is None for c in centers) or centers[0][:2] != centers[1][:2]:
        return {"eligible": False}
    x, y = centers[0][:2]
    box = (x - 5, y - 6, x + 6, y + 7)
    masks = [agent.race_colors(img).filled.crop(box) for img in images.values()]
    diff = ImageChops.difference(*masks)
    coordinates = [
        [px + box[0], py + box[1]]
        for py in range(diff.height)
        for px in range(diff.width)
        if diff.getpixel((px, py))
    ]
    output = {}
    for home, away in (("ubuntu", "mac"), ("mac", "ubuntu")):
        results = {}
        original = agent.track_image
        old_car = agent.track_player
        for mode in (
            "keep_own_crop",
            "swap_changed_pixels",
            "swap_outside_changed_pixels",
            "swap_fill_value",
        ):
            player = agent.Agent()
            for t in range(4, first, 4):
                obs, tools = sources[home](t)
                assert action(player, obs, tools) == moves[home][t]
            obs, tools = sources[home](first)
            own, other = images[home], images[away]
            changed = (
                other.copy() if mode == "swap_outside_changed_pixels" else own.copy()
            )
            donor = own if mode == "swap_outside_changed_pixels" else other
            if mode in ("swap_outside_changed_pixels", "swap_changed_pixels"):
                for point in coordinates:
                    changed.putpixel(tuple(point), donor.getpixel(tuple(point)))

            def decode(raw):
                return (
                    changed.copy() if raw == packets[home]["image"] else original(raw)
                )

            def read_car(*args):
                measured = old_car(*args)
                if (
                    mode == "swap_fill_value"
                    and measured is not None
                    and list(measured) == features[home]["car"]
                ):
                    return (*measured[:2], features[away]["car"][2])
                return measured

            with (
                patch.object(agent, "track_image", decode),
                patch.object(agent, "track_player", read_car),
            ):
                results[mode] = action(player, obs, tools)
        assert results["keep_own_crop"] == moves[home][first]
        output[home] = results
    return dict(
        eligible=True,
        health_rectangle_xyxy=list(box),
        area_pixels=diff.width * diff.height,
        classified_fill_pixels={
            h: m.histogram()[255] for h, m in zip(images, masks, strict=True)
        },
        lit_pixels_per_row={
            h: [
                m.crop((0, r, m.width, r + 1)).histogram()[255] for r in range(m.height)
            ]
            for h, m in zip(images, masks, strict=True)
        },
        changed_health_pixels=coordinates,
        actions=output,
    )


def exchange(ubuntu, mac, source):
    import agent

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == sha256((source / "agent.py").read_bytes()).hexdigest()
    )
    paths = {"ubuntu": ubuntu, "mac": mac}
    moves = {
        host: {r["frame"]: [r["tool"], r["params"]] for r in parsed(p, "turns.jsonl")}
        for host, p in paths.items()
    }
    if set(moves["ubuntu"]) != set(moves["mac"]) or len(moves["mac"]) != 599:
        return dict(eligible=False, reason="Incomplete or different decision clocks")
    first = next(
        (t for t in sorted(moves["ubuntu"]) if moves["ubuntu"][t] != moves["mac"][t]),
        None,
    )
    if first is None:
        return dict(eligible=False, reason="All steering matched")
    sources = {h: camera(p) for h, p in paths.items()}
    packets = {h: s(first)[0] for h, s in sources.items()}
    records = {}
    for home, away in (("ubuntu", "mac"), ("mac", "ubuntu")):
        result = {}
        for mode in ("own", "swap_last", "swap_four"):
            player = agent.Agent()
            for t in range(4, first, 4):
                obs, tools = sources[home](t)
                assert action(player, obs, tools) == moves[home][t]
            obs, tools = sources[home](first)
            other = packets[away]
            times = [t for t, _ in obs["frames"]]
            assert times == [t for t, _ in other["frames"]] and len(times) == 4
            assert (
                obs["frames"][-1][1] == obs["image"]
                and other["frames"][-1][1] == other["image"]
            )
            if mode != "own":
                obs["image"] = other["image"]
                obs["frames"] = (
                    list(other["frames"])
                    if mode == "swap_four"
                    else [*obs["frames"][:-1], other["frames"][-1]]
                )
                obs["history"] = [
                    (t, other["image"] if t == times[-1] else pic)
                    for t, pic in obs["history"]
                ]
            result[mode] = action(player, obs, tools)
        assert result["own"] == moves[home][first]
        records[home] = result
    images = {h: agent.track_image(p["image"]) for h, p in packets.items()}
    features = {}
    for host, img in images.items():
        colors = agent.race_colors(img)
        car = agent.track_player(colors.car, colors.filled)
        features[host] = dict(
            image=sha256(packets[host]["image"]).hexdigest(),
            car=list(car) if car else None,
            orange=[list(b) for b in agent.road_marks(colors.hazards)],
        )
    clip = (0, 26, 256, 256)
    rgb = [img.convert("RGB").crop(clip) for img in images.values()]
    red, green, blue = ImageChops.difference(*rgb).split()
    diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    return dict(
        eligible=True,
        first_different_request=first,
        prior_matching_decisions=first // 4 - 1,
        same_queued_program=packets["ubuntu"]["program"] == packets["mac"]["program"],
        same_held_keys=packets["ubuntu"]["held"] == packets["mac"]["held"],
        measured_region_xyxy=list(clip),
        region_pixels=diff.width * diff.height,
        unequal_rgb_pixels=diff.width * diff.height - diff.histogram()[0],
        pictures=features,
        actions=records,
        car_fill_test=localize(agent, sources, moves, first, packets, images, features),
    )
