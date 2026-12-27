"""Change only the remaining time on one late, byte-identical picture in each history."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from series import HERE, CONTROLS, game, load_game, read, restore_member
from earlier import frames


def probe(scores, case, side, installed, kit, cache):
    comparison = read(scores)["boards"][case]
    match = comparison["same_picture_choice"]
    if not match:
        raise ValueError("No shared picture with two distinct, unique arrow choices")
    selected = side == "selected"
    role = "parent" if selected else "trial"
    plan = read(HERE / "series.json")
    package = read(HERE / plan[role + "_package"])
    assert sha256((installed / "agent.py").read_bytes()).hexdigest() == package["agent"]
    assert package["notebook"] == comparison[side]["notebook"]
    sys.path[:0] = [str(installed), str(kit)]
    import agent

    cache.mkdir(exist_ok=True, parents=True)
    label = "ubuntu-" + case
    if case == "nov26":
        study = CONTROLS if selected else HERE
        rows, _, card = load_game(study, "ubuntu", cache, role)
        index = read(study / "archives.json")
    else:
        index = read(HERE / "series-archives.json")
        rows, _, card = game(case, role, cache, plan, index)
        if role in plan["days"][case][1]:
            label += "-" + role
        else:
            index = read(CONTROLS / "archives.json")
    assert card == comparison[side]
    stream = restore_member(index["pairs"][label][role + "-decisions.zst"], index, cache)
    return replay_choice(agent, kit, plan["seconds"], match, side, frames(stream, rows))


def replay_choice(agent, kit, seconds, match, side, pictures):
    """Replay the original history and change only the remaining time on the given picture."""
    other = "trial" if side == "selected" else "selected"
    public = read(kit / "games.json")["games"]["blarglike"]
    info = {key: public[key] for key in ("description", "controls")}
    info.update(fps=20, grid_frames=4, width=1600, height=1000)
    player = agent.Agent()
    target = match[side]
    swapped = match[other]["remaining_s"]
    for number, (row, jpeg) in enumerate(pictures):
        remaining = round(seconds - row["seconds"], 2)
        at_choice = row["frame"] == target["frame"]
        info["remaining_s"] = swapped if at_choice else remaining
        obs = SimpleNamespace(frame=row["frame"], elapsed_s=row["seconds"], info=info, image=jpeg,
                              last_action=row["previous"], held={"keys": [], "buttons": []})
        action = player.step(obs, [])
        if at_choice:
            assert row["key"] == target["key"] and remaining == target["remaining_s"]
            assert row["hud"] == match["hud"] and sha256(jpeg).hexdigest() == match["jpeg"]
            return dict(matched_prefix=number, jpeg=match["jpeg"], original=target,
                        swapped_remaining_s=swapped, reply=[action.tool, action.params])
        assert (action.tool, action.params) == (row["tool"], row["params"]), row["frame"]
    raise ValueError("Shared picture missing from the original recording")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("scores", type=Path)
    cli.add_argument("case")
    cli.add_argument("side", choices=("selected", "trial"))
    for name in ("installed", "kit", "cache"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    if not __debug__:
        cli.error("Run with assertions enabled")
    print(json.dumps(probe(**vars(cli.parse_args())), indent=2))
