"""Play the policy that stops steering only after a pictured reserve loss."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from analyze import audit
from trial import build, digest, play

SALT = "reserve-count-flight-b"
GAMES = (("stock", "loss"), ("fresh", "released"), ("fresh", "loss"))


def prepare(root, original):
    old = original / "released"
    source, kit = (old / "source").resolve(), (old / "kit").resolve()
    code = (HERE / "read.py").read_text().split("\n", 1)[1].lstrip()
    reset = "        self.seen_shields = set()"
    ship = "            ship = player_ship(red, green, blue, white)"
    keys = "                keys = self.movement(self.last_ship, red, wings, blue, drift, shield=shield)"
    updates = (
        ("def player_ship(", code + "\n\ndef player_ship("),
        (reset, reset + "\n        self.visible_reserves = None"),
        (ship, ship + "\n            reserves = pictured_reserves(image)\n"
               "            lost_ship = (ship is None and reserves is not None and self.visible_reserves is not None\n"
               "                         and reserves < self.visible_reserves)\n"
               "            if ship is not None and reserves is not None:\n"
               "                self.visible_reserves = reserves"),
        (keys, keys + "\n                if lost_ship:\n                    keys = ()"),
    )
    identity = json.loads((original / "identity.json").read_bytes())
    (root / "released").symlink_to(old, target_is_directory=True)
    (root / "stock-released").symlink_to(original / "stock-released", target_is_directory=True)
    assert digest(old / "sdcp-contest.ipynb") == identity["released"]["notebook"]
    frozen = {"released": identity["released"], "loss": build(root / "loss", source, kit, updates)}
    (root / "identity.json").write_text(json.dumps(frozen, indent=2) + "\n")


def score(root):
    source = (root / "released/source").resolve()
    data = audit(root, source, "loss", SALT)
    from agent import game_frame, player_ship, white_pixels
    from analyze import photo, turns
    from read import pictured_reserves

    for course, pair in data["pairs"].items():
        first = pair["first_changed_control"]
        observed = None
        last_count = last_frame = None
        folder = root / (course + "-released")
        for row in turns(folder):
            if first is None or row["frame"] > first:
                break
            if row.get("menu"):
                last_count = last_frame = None
                continue
            raw = photo(folder / "decision-pictures", row["image_sha256"])
            image, _ = game_frame(raw)
            bands = image.split()
            hull = player_ship(*bands, white_pixels(*bands))
            count = pictured_reserves(image)
            if hull is not None and count is not None:
                last_count, last_frame = count, row["frame"]
            if row["frame"] == first:
                observed = {"last_visible_reserves": last_count, "last_visible_frame": last_frame,
                            "reserves": count, "current_native_reserves": row.get("ships"),
                            "hull": list(hull) if hull is not None else None}
        pair["first_loss"] = observed
    best = {name: sum(data["runs"][course+"-"+name]["best_game"] for course in data["pairs"])
            for name in ("released", "loss") if all(data["runs"][c+"-"+name]["best_game"] is not None for c in data["pairs"])}
    data["best_single_balances_combined"] = best
    data["criteria"]["best_single_balances_at_least_even"] = len(best) == 2 and best["loss"] >= best["released"]
    events = [pair["first_loss"] for pair in data["pairs"].values()]
    data["criteria"]["both_first_changes_show_reserve_loss"] = all(
        event is not None and event["hull"] is None and event["reserves"] == event["current_native_reserves"] and
        event["reserves"] is not None and event["last_visible_reserves"] is not None and
        event["reserves"] < event["last_visible_reserves"] for event in events
    )
    data["advance"] = all(data["criteria"].values())
    return data


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--prepare", type=Path, metavar="ORIGINAL_TRIAL")
    mode.add_argument("--audit", action="store_true")
    args = cli.parse_args()
    root = args.root.resolve()
    if args.prepare:
        prepare(root, args.prepare.resolve())
    elif args.audit:
        print(json.dumps(score(root), indent=2))
    else:
        play(root, GAMES, fresh_salt=SALT)
