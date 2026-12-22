"""Check the native camera pairs against their prospective geometry and gameplay criteria."""

from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tarfile

import numpy as np
from PIL import Image

from geometry import compare as compare_geometry, load_reader
from referee import read, rgb

HERE = Path(__file__).resolve().parent
REFS = {
    "win": HERE.parent / "pennant-portability/linux/f/trial/finish.jpg",
    "loss": HERE.parent / "pennant/linux/i/release/finish.jpg",
}


def letters(pixels, top):
    band = pixels[max(0, top - 80) : max(0, top - 3)]
    red = (band[:, :, 0] - band[:, :, 1] > 44) & (band[:, :, 0] - band[:, :, 2] > 44)
    ys, xs = np.nonzero(red)
    if len(xs) < 12:
        return None
    ink = red[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    hh, ww = ink.shape
    normalized = Image.fromarray(ink.astype(np.uint8) * 255).resize(
        (160, 28), Image.Resampling.BILINEAR
    )
    return ww / hh, np.asarray(normalized) > 127


def label(mark, references):
    if mark is None:
        return None
    aspect, mask = mark
    for name, (ratio, target) in references:
        if abs(aspect / ratio - 1) > 0.15:
            continue
        intersection = np.count_nonzero(mask & target)
        union = np.count_nonzero(mask | target)
        if intersection / union >= 0.72:
            return name
    return "unrecognized"


def check(folder, expected, readers):
    score = read(folder)
    opening = (folder / "opening.jpg").read_bytes()
    with Image.open(BytesIO(opening)) as im:
        geometry = compare_geometry(im.convert("RGB"), score["bounds"], readers)
    host = json.loads((folder / "host.json").read_bytes())
    assert (
        host["notebook"] == expected
        and host["arch"] == "x86_64"
        and host["system"] == "Linux"
    )
    references = [(name, letters(rgb(path.read_bytes()), 140)) for name, path in REFS.items()]
    witness = json.loads((HERE / "calibration/heading-witness.json").read_bytes())
    photo = (HERE / "calibration" / witness["image"]).read_bytes()
    assert witness["transcription"] == "YOU WIN!" and sha256(photo).hexdigest() == witness["sha256"]
    references.append(("win", letters(rgb(photo), witness["board_top"])))
    with tarfile.open(folder / "game.tar.gz") as arc:
        practice = json.load(arc.extractfile("practice.json"))
        assert (
            practice["notebook_sha256"] == expected
            and practice["practice_date"] == host["date"]
        )
        (game,) = json.load(arc.extractfile("gga_run_details.json"))["per_game_results"]
        turns = [json.loads(l) for l in arc.extractfile("turns.jsonl")]
        packets = json.load(arc.extractfile("pictures.json"))
        clock = {round(t * 20): key for p in packets for t, key in p["recent"]}

        @lru_cache(maxsize=None)
        def ending(key):
            return label(
                letters(
                    rgb(arc.extractfile("pictures/" + key + ".jpg").read()),
                    score["bounds"][1][0],
                ),
                references,
            )

        endings = {}
        for tick, key in sorted(clock.items()):
            result = ending(key)
            if result:
                endings.setdefault(result, tick / 20)
        assert not ("win" in endings and "loss" in endings)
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
        decisions=len(evidence),
        frames=score["drawn"],
        clean=clean,
        all_clicks_acknowledged=accepted,
        board_clicks=len(board_clicks),
        pictured_board_changes=sum("after" in c for c in board_clicks),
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
