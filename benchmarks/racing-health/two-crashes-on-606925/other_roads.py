"""Replay a camera-only steering rule on the historical roads and on the changed native race."""

from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from original import CATALOG, HERE, digest, read, restore, rows, unpack_archive


def corner(agent, obs, scroll, action):
    """Measure a low-fill car descending beside an orange mark after a lateral tick."""
    cadence = obs.info["grid_frames"]
    if cadence != 4 or action.tool != "sequence" or scroll.pending != scroll.speed:
        return None
    for side in ("ArrowLeft", "ArrowRight"):
        steps = agent.race_key_steps(
            [[side], ["ArrowDown"], ["ArrowDown"], ["ArrowDown"]]
        )
        if action.params == {"steps": steps}:
            break
    else:
        return None
    colors = agent.race_colors(agent.track_image(obs.image))
    car = agent.track_player(colors.car, colors.filled)
    if car is None or not 0 < car[2] <= 0.5:
        return None
    x, y = car[:2]
    for tick in range(obs.frame, obs.frame + cadence):
        x, y = agent.track_position_at_tick(x, y, obs.program, tick)
    displacement = agent.TRACK_SPEED * (1 if side == "ArrowRight" else -1)
    if not 8 <= x + 2 * displacement <= 247 or y + 3 * agent.TRACK_SPEED > 249:
        return None
    x += displacement
    row = y + 3 * agent.TRACK_SPEED - round(2 * cadence * scroll.speed)
    for left, top, right, bottom in agent.road_marks(colors.hazards):
        # The ordinary car overlaps this box. One more outward tick would clear its side.
        overlap = right - (x - 8) if displacement > 0 else (x + 8) - left
        if top < row + 8 and row - 8 < bottom and 0 < overlap <= abs(displacement):
            return {
                "side": side,
                "car": list(car),
                "box": [left, top, right, bottom],
                "projected_center_on_source": [x, row],
                "side_overlap": overlap,
                "scroll_pixels_per_tick": scroll.speed,
            }
    return None


def scan(race, agent):
    player = agent.Agent()
    catalog = None
    matches = []
    differing = []
    rule_differences = []

    @lru_cache(maxsize=32)
    def jpeg(key):
        raw = (race / "pictures" / (key + ".jpg")).read_bytes()
        if sha256(raw).hexdigest() != key:
            raise ValueError("Damaged source picture")
        return raw

    turns = rows(race / "turns.jsonl")
    for recorded, packet in zip(turns, rows(race / "packets.jsonl"), strict=True):
        catalog = packet.get(CATALOG, catalog)
        obs = SimpleNamespace(**restore(packet, catalog, jpeg))
        if (recorded["frame"], recorded["image_sha256"]) != (
            obs.frame,
            packet["image"],
        ):
            raise ValueError("Unmatched picture and move")
        action = player.step(obs, catalog)
        if [recorded["tool"], recorded["params"]] != [action.tool, action.params]:
            differing.append(obs.frame)
        event = corner(agent, obs, player.race_scroll, action)
        if event:
            matches.append(dict(frame=obs.frame, image=packet["image"], **event))
            side = [event["side"]]
            down = ["ArrowDown"]
            reply = [
                "sequence",
                {"steps": agent.race_key_steps([side, side, down, down])},
            ]
        else:
            reply = [action.tool, action.params]
        if [recorded["tool"], recorded["params"]] != reply:
            rule_differences.append(obs.frame)
    return dict(
        turns=len(turns),
        original_move_disagreements=differing,
        matches=matches,
        rule_move_disagreements=rule_differences,
    )


def report(archives, changed_archive, player, kit):
    sys.path[:0] = [str(player), str(kit)]
    import agent

    if digest(Path(agent.__file__)) != read(HERE / "release.json")["agent"]:
        raise ValueError("Different player")
    result = {}
    groups = read(HERE.parent / "before-the-descent/archives.json")["groups"]
    entries = {**groups["roads"], **groups["repeat"]}
    for name, entry in sorted(entries.items()):
        with TemporaryDirectory() as temporary:
            folder = Path(temporary) / name
            unpack_archive(entry, archives / entry["asset"], folder)
            race = folder / (name + "-trial")
            audit = read(folder / "trial-audit.json")
            if not audit["complete"] or audit["turns"] != 599:
                raise ValueError("Incomplete source race")
            result[name] = dict(
                seed=read(race / "practice.json")["practice_racing_layout"]["seed"],
                archive=entry["sha256"],
                **scan(race, agent),
            )
    changed = read(HERE / "archives.json")["first"]["first-life"]
    with TemporaryDirectory() as temporary:
        folder = Path(temporary) / "first-life"
        unpack_archive(changed, changed_archive, folder)
        measured = scan(folder / "width05-player", agent)
    return {
        "historical": result,
        "first_life_test": dict(archive=changed["sha256"], **measured),
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("archives", "changed_archive", "player", "kit"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(
        json.dumps(
            report(
                args.archives.resolve(),
                args.changed_archive.resolve(),
                args.player.resolve(),
                args.kit.resolve(),
            ),
            indent=2,
        )
    )
