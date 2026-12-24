"""Try a fractional health reading on the two recorded camera packets that disagreed."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from measure import read, save
from swap_race_cameras import action, camera


def projected_fill(image, car):
    """Use each column's observed dark and blue endpoints as zero and full coverage."""
    x, y = car[:2]
    patch = image.crop((x - 5, y - 6, x + 6, y + 7)).convert("RGB")
    weights = []
    for col in range(patch.width):
        dark = patch.getpixel((col, 0))
        blue = patch.getpixel((col, patch.height - 1))
        if max(dark) >= 65 or blue[2] - blue[0] <= 80:
            return None
        direction = [b - a for a, b in zip(dark, blue, strict=True)]
        length = sum(c * c for c in direction)
        for row in range(patch.height):
            pixel = patch.getpixel((col, row))
            position = (
                sum((v - a) * c for v, a, c in zip(pixel, dark, direction, strict=True))
                / length
            )
            weights.append(min(1.0, max(0.0, position)))
    return sum(weights) / len(weights)


def evaluate(root, mac, source, kit):
    sys.path[:0] = [str(source), str(kit)]
    import agent

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(HERE.parent / "release.json")["agent"]
    )
    exchange = read(HERE / "camera-exchange.json")
    tick = exchange["first_different_request"]
    result = {}
    for host, folder in (("ubuntu", root), ("mac", mac)):
        recorded = camera(folder)
        player = agent.Agent()
        for t in range(4, tick, 4):
            obs, tools = recorded(t)
            action(player, obs, tools)
        obs, tools = recorded(tick)
        features = exchange["pictures"][host]
        assert sha256(obs["image"]).hexdigest() == features["image"]
        car = features["car"]
        image = agent.track_image(obs["image"])
        value = projected_fill(image, car)
        assert value is not None
        coords = exchange["car_fill_test"]["changed_health_pixels"]
        palette = sorted({image.getpixel(tuple(p)) for p in coords})
        original = agent.track_player
        applied = []

        def measured(*args):
            found = original(*args)
            if found is not None and list(found) == car:
                applied.append(found)
                return (*found[:2], value)
            return found

        with patch.object(agent, "track_player", measured):
            reply = action(player, obs, tools)
        assert applied
        result[host] = dict(
            binary_fill=car[2],
            fractional_fill=value,
            changed_row_rgb=[list(p) for p in palette],
            original_reply=exchange["actions"][host]["own"],
            fractional_reply=reply,
        )
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("ubuntu", "mac", "source", "kit"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    result = evaluate(args.ubuntu, args.mac, args.source.resolve(), args.kit.resolve())
    if args.write:
        save(HERE / "fractional-fill.json", result)
    elif read(HERE / "fractional-fill.json") != result:
        raise ValueError("Recorded fractional readings or steering differ")
    print(result)
