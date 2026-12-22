"""Check the native camera pairs against their prospective geometry and gameplay criteria."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tarfile

from PIL import Image

from geometry import compare as compare_geometry, load_reader
from referee import read

HERE = Path(__file__).resolve().parent


def check(folder, expected, readers, *, extra_headings=()):
    score = read(folder, extra_headings=extra_headings)
    opening = (folder / "opening.jpg").read_bytes()
    with Image.open(BytesIO(opening)) as im:
        geometry = compare_geometry(im.convert("RGB"), score["bounds"], readers)
    host = json.loads((folder / "host.json").read_bytes())
    assert (
        host["notebook"] == expected
        and host["arch"] == "x86_64"
        and host["system"] == "Linux"
    )
    with tarfile.open(folder / "game.tar.gz") as arc:
        practice = json.load(arc.extractfile("practice.json"))
        assert (
            practice["notebook_sha256"] == expected
            and practice["practice_date"] == host["date"]
        )
        (game,) = json.load(arc.extractfile("gga_run_details.json"))["per_game_results"]
        turns = [json.loads(l) for l in arc.extractfile("turns.jsonl")]
        packets = json.load(arc.extractfile("pictures.json"))
        endings = score["headings"]
        saved = practice["gateway_row"]
        assert saved == {"game_id": "board-1", "score": 0.0} and game["score"] is None
        cadence = game["cadence_stats"]
        clean = (
            score["decisions"] == cadence["replies"] == 299
            and score["drawn"] == 1200
            and score["seconds"] == 60
            and not score["capped"]
            and all(
                cadence[k] == 0 for k in ("refused", "dropped", "reloads", "relaunches")
            )
            and score["errors"]
            == game["dropped"]
            == game["render_stats"]["input_timeouts"]
            == 0
        )
        evidence = [
            (t["tool"], t["params"], p["image"], p["recent"], p["held"])
            for t, p in zip(turns, packets, strict=True)
        ]
    clicks = score["clicks"]
    board_clicks = [c for c in clicks if "square" in c]
    accepted = all(c["acknowledged"] for c in clicks)
    win = (
        endings.get("win") is not None
        and score["final_open"] == 80
        and score["final_flags"] == 20
        and accepted
        and all(c.get("after") in ("open", "flag") for c in board_clicks)
    )
    return dict(
        notebook=expected,
        seed=score["seed"],
        viewport=score["viewport"],
        opening=score["opening"],
        geometry=geometry,
        final_open=score["final_open"],
        flags=score["final_flags"],
        last_scored_frame=score["scored_at_frame"],
        final_camera_open_faces=score["final_open_faces"],
        decisions=len(evidence),
        frames=score["drawn"],
        clean=clean,
        all_clicks_acknowledged=accepted,
        board_clicks=len(board_clicks),
        pictured_board_changes=sum("after" in c for c in board_clicks),
        terminal_clicks=[c for c in board_clicks if "terminal" in c],
        unknown_pictures=score["unknown_pictures"],
        headings=endings,
        win=win,
    ), evidence


def report(captures, release_module, trial_module):
    ids = json.loads((HERE / "builds.json").read_bytes())
    readers = {}
    for role, path in [("release", release_module), ("trial", trial_module)]:
        assert sha256(path.read_bytes()).hexdigest() == ids[role]["module"]
        readers[role] = load_reader(path, "responsive_comparison_" + role)
    rows = {}
    passes = []
    for case in "abc":
        pair = {}
        streams = {}
        for role in ("release", "trial"):
            pair[role], streams[role] = check(
                captures / case / role, ids[role]["notebook"], readers
            )
        old, new = pair["release"], pair["trial"]
        assert old["seed"] == new["seed"] and old["opening"] == new["opening"]
        assert (
            old["viewport"]
            == new["viewport"]
            == {"a": [375, 740], "b": [413, 735], "c": [900, 760]}[case]
        )
        controls = sum(
            a[:2] == b[:2]
            for a, b in zip(streams["release"], streams["trial"], strict=True)
        )
        pictures = sum(
            a[2:] == b[2:]
            for a, b in zip(streams["release"], streams["trial"], strict=True)
        )
        rows[case] = dict(
            players=pair,
            matching_controls=controls,
            matching_decision_pictures_strips_and_held=pictures,
        )
        for row in pair.values():
            passes.append(
                row["clean"]
                and row["all_clicks_acknowledged"]
                and row["unknown_pictures"] == 0
                and "unrecognized" not in row["headings"]
            )
        geometry = new["geometry"]["trial"]
        passes.append(
            geometry["shape"] == [10, 10] and geometry["largest_center_error_px"] <= 2
        )
        if case == "c":
            passes.append(controls == pictures == 299)
        else:
            passes.append(
                new["final_open"] >= old["final_open"]
                and new["pictured_board_changes"] > 0
            )
    assert (
        rows["a"]["players"]["trial"]["seed"] == rows["c"]["players"]["trial"]["seed"]
    )
    assert (
        rows["a"]["players"]["trial"]["seed"] != rows["b"]["players"]["trial"]["seed"]
    )
    improves = any(
        rows[case]["players"]["trial"]["final_open"]
        > rows[case]["players"]["release"]["final_open"]
        for case in "ab"
    )
    return dict(boards=rows, gameplay_thresholds_met=all(passes) and improves)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("captures", "release_module", "trial_module"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(
        json.dumps(
            report(args.captures, args.release_module, args.trial_module), indent=2
        )
    )
