"""Reconcile adjacent-battery decisions against stock organizer receipts and later pictures."""

from argparse import ArgumentParser
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
QUAL = (
    HERE.parents[1]
    / "maze-flower-approach/shared-arrow/pictured-landings/qualification"
)
sys.path.insert(0, str(QUAL))
from measure import compare_day, digest
from native import TEN_MINUTES, read, save

sys.path.insert(0, str(TEN_MINUTES))
from audit import ledger
from camera_stream import frames


def snapshot(row, cells, hud):
    return dict(
        frame=row["frame"],
        seconds=row["seconds"],
        jpeg=row["image_sha256"],
        player=cells.index("@"),
        hud=dict(hud),
    )


def clean_receipt(current, previous):
    ack = current["previous"] or {}
    frame = current["frame"]
    return (
        frame == previous["frame"] + 4
        and ack.get("ok") is True
        and ack.get("tool") == previous["tool"]
        and ack.get("frame") == frame
        and isinstance(ack.get("run_frame"), int)
        and previous["frame"] < ack["run_frame"] <= frame
        and not any(
            ack.get(k) for k in ("error", "notice", "dropped", "refused", "replaced")
        )
    )


def observe(event, row, previous, cells, hud):
    if not clean_receipt(row, previous):
        return "missing or inconsistent next receipt"
    if previous["frame"] == event["picture"]["frame"]:
        event["accepted"] = row["previous"]
    elif previous["tool"] != "skip":
        return "another action intervened"
    else:
        event["waits"].append(row["previous"])
    before = event["picture"]
    if (
        cells.count("@") != 1
        or not hud
        or hud != row.get("hud")
        or any(hud.get(k) != before["hud"][k] for k in ("floor", "nutrients", "score"))
    ):
        return "unsettled board or changed counters"
    player = cells.index("@")
    if player == event["destination"] and hud["battery"] > before["hud"]["battery"]:
        event["landing"] = snapshot(row, cells, hud)
        return "pictured pickup"
    if player != before["player"] or hud["battery"] != before["hud"]["battery"]:
        return "other observed landing"
    if row["tool"] != "skip":
        return "next move issued before a visible pickup"
    return None


def pickups(folder, package, kit, *, manifest_path=HERE / "package.json"):
    sys.path[:0] = [str(package / "installed"), str(kit)]
    import agent

    manifest = read(manifest_path)
    assert digest(Path(agent.__file__)) == manifest["agent"]
    practice = read(folder / "practice.json")
    assert practice["notebook_sha256"] == manifest["notebook"]
    seconds = practice["minutes"] * 60
    game = read(kit / "games.json")["games"]["blarglike"]
    info = {k: game[k] for k in ("description", "controls")}
    info.update(width=1600, height=1000, grid_frames=4, fps=20)
    nav = agent.DungeonNavigator()
    choose = agent.pictured_battery_step
    changed = None

    def watched(obs, cells, hud, player, proposed, failed_route_pickup):
        nonlocal changed
        key = choose(obs, cells, hud, player, proposed, failed_route_pickup)
        if key:
            changed = (key, proposed, failed_route_pickup)
        return key

    events = []
    pending = previous = None
    with patch.object(agent, "pictured_battery_step", watched):
        for row, jpeg in frames(folder / "decisions.zst", ledger(folder)):
            changed = None
            info["remaining_s"] = seconds - row["seconds"]
            obs = SimpleNamespace(
                frame=row["frame"],
                elapsed_s=row["seconds"],
                info=info,
                last_action=row["previous"],
                image=jpeg,
            )
            action = nav.step(obs)
            assert (action.tool, action.params) == (row["tool"], row["params"])
            if pending or changed:
                cells, hud = nav.last_scene
                if pending:
                    status = observe(pending, row, previous, cells, hud)
                    if status is not None:
                        pending["status"] = status
                        pending = None
                if changed:
                    key, proposed, recommendation = changed
                    assert hud == row["hud"] and action.params["key"] == key
                    _, dest, _ = nav.pending_move
                    assert cells[dest] == "b" and nav.corridor is None
                    pending = dict(
                        picture=snapshot(row, cells, hud),
                        original=proposed,
                        revised=key,
                        route_pickup=recommendation,
                        destination=dest,
                        waits=[],
                    )
                    events.append(pending)
            previous = row
    if pending:
        pending["status"] = "clock ended"
    return events


def compare(case, folder, package, kit, study, *, study_dir=HERE):
    pair = compare_day(
        case,
        folder,
        days=study["days"],
        seconds=study["seconds"],
        pins={k: study_dir / v for k, v in study["pins"].items()},
    )
    pair["trial_minus_previous"] = pair.pop("trial_minus_selected")
    if difference := pair["first_different_action"]:
        difference["previous"] = difference.pop("selected")
    arms = {r: {e["frame"]: e for e in ledger(folder / r)} for r in ("parent", "trial")}
    common = arms["parent"].keys() & arms["trial"].keys()
    pairs = [(arms["parent"][f], arms["trial"][f]) for f in common]
    pair["overlap"] = dict(
        frames=len(common),
        identical_pictures=sum(
            a["image_sha256"] == b["image_sha256"] for a, b in pairs
        ),
        identical_actions=sum(
            (a["tool"], a["params"]) == (b["tool"], b["params"]) for a, b in pairs
        ),
    )
    pair["changes"] = pickups(
        folder / "trial", package, kit, manifest_path=study_dir / study["trial_package"]
    )
    pair["verified_pickups"] = sum(
        e["status"] == "pictured pickup" for e in pair["changes"]
    )
    return pair


def results(pairs):
    diagnostic = pairs["diagnostic"]
    first = diagnostic["first_different_action"]
    eligible = all(p["eligible"] for p in pairs.values())
    witnessed = bool(
        first
        and first["same_picture"]
        and any(
            e["status"] == "pictured pickup" and e["picture"]["frame"] == first["frame"]
            for e in diagnostic["changes"]
        )
    )
    holds = {
        k: pairs[k]["trial_minus_previous"] >= 0
        for k in ("fresh14", "fresh15", "october")
    }
    criteria = dict(
        all_four_complete_pairs=eligible,
        accepted_and_pictured_diagnostic_pickup=witnessed,
        higher_diagnostic_peak=diagnostic["trial_minus_previous"] > 0,
        **holds,
    )
    return dict(
        practice_gain_qualified=all(criteria.values()), criteria=criteria, pairs=pairs
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("records", type=Path)
    cli.add_argument("package", type=Path)
    cli.add_argument("kit", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--case")
    cli.add_argument("--study", type=Path, default=HERE / "study.json")
    args = cli.parse_args()
    records, package, kit = (
        v.resolve() for v in (args.records, args.package, args.kit)
    )
    study = read(args.study)
    cases = [args.case] if args.case else study["days"]
    if any(case not in study["days"] for case in cases):
        cli.error("Unknown case for this study")
    pairs = {case: compare(case, records / case, package, kit, study) for case in cases}
    save(args.output, pairs[args.case] if args.case else results(pairs))
