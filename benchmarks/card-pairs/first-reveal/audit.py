"""Score the photographed matches, verify the controls and compare the two fresh shuffles."""

import argparse
from hashlib import sha256
from io import BytesIO
from itertools import pairwise
import json
from pathlib import Path
import runpy
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image
import polars as pl

HERE = Path(__file__).resolve().parent
CARDS = HERE.parent
SHUFFLES = {
    "a": ("2026-12-23", "first-card-dec23-a"),
    "b": ("2026-12-26", "first-card-dec26-b"),
}
ORDER = ("parent-a", "trial-a", "trial-b", "parent-b")
assemble = runpy.run_path(str(CARDS / "brief-faces/verify.py"))["reassemble"]
scorer = runpy.run_path(str(CARDS / "picture-reuse/align_faces.py"))


def read(path):
    return json.loads(path.read_bytes())


def base_for(name):
    return (
        HERE / ("parent-" + name[-1]) / "capture.tar.gz"
        if name.startswith("trial")
        else None
    )


def return_to_chooser(bundle, clock, first_board):
    # The six opening choices occupy the middle of the picture. Exclude the margin
    # where the game parks its pointer, then compare every remaining RGB pixel.
    def panel(key):
        with Image.open(bundle.extractfile("pictures/" + key + ".jpg")) as picture:
            w, h = picture.size
            return (
                picture.convert("RGB")
                .crop((w // 8, h // 8, w - w // 8, h - h // 8))
                .tobytes()
            )

    opening = panel(clock[min(clock)])
    agrees = {}
    previous = None
    for tick in sorted(clock):
        if tick < round(first_board * 20):
            continue
        key = clock[tick]
        if key not in agrees:
            agrees[key] = panel(key) == opening
        if tick == round(first_board * 20):
            assert not agrees[key]
        if agrees[key]:
            if previous == tick - 1:
                return dict(
                    seconds=previous / 20,
                    pictures=[clock[previous], key],
                    opening=clock[min(clock)],
                )
            previous = tick
    return None


def measured_game(
    name, identity, archive, *, folder=None, base=None, shuffles=SHUFFLES
):
    if folder is None:
        folder, base = HERE / name, base_for(name)
    files, packets = assemble(folder, base, archive)
    receipt = json.loads(files["practice.json"])
    (detail,) = json.loads(files["gga_run_details.json"])["per_game_results"]
    (saved,) = pl.read_parquet(BytesIO(files["submission.parquet"])).to_dicts()
    turns = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
    date, salt = shuffles[name[-1]]
    assert (receipt["practice_date"], receipt["practice_seed_salt"]) == (date, salt)
    assert receipt["seed"] == detail["seed"] and receipt["notebook_sha256"] == identity
    info = packets[0]["info"]
    assert (info["width"], info["height"]) == (840, 700) and not {
        "game_id",
        "title",
        "genre",
    }.intersection(info)
    assert receipt["game"] == detail["game_id"] == "board-1"
    assert (
        saved == receipt["gateway_row"] and saved["score"] == detail["normalized_score"]
    )
    assert all(
        (p["image"], p["frame"]) == (t["image_sha256"], t["frame"])
        for p, t in zip(packets, turns, strict=True)
    )
    cadence = detail["cadence_stats"]
    assert len(turns) == receipt["steps"] == detail["steps"] == cadence["replies"]
    clean = (
        detail["status"] == "ok"
        and detail["elapsed_s"] == receipt["game_s"] == 60
        and [p["frame"] for p in packets] == list(range(4, 1200, 4))
        and not any(
            (
                receipt["agent_errors"],
                receipt["wall_capped_s"],
                receipt["refused"],
                receipt["dropped"],
                detail["action_errors"],
                detail["dropped"],
                cadence["dropped"],
                cadence["refused"],
            )
        )
    )
    pairs = scorer["score"](
        archive, native_faces=True, center_native=True, icons=scorer["aligned_icons"]
    )
    clock = {round(20 * t): key for p in packets for t, key in p["recent"]}
    with tarfile.open(archive) as bundle:
        chooser = return_to_chooser(bundle, clock, pairs["first_board_s"])
        for filename, tick in [
            ("opening.jpg", packets[0]["frame"]),
            ("finish.jpg", packets[-1]["frame"]),
        ]:
            assert (folder / filename).read_bytes() == bundle.extractfile(
                "pictures/" + clock[tick] + ".jpg"
            ).read()
    assert all(clock[int(t)] == k for t, k in pairs["originals"].items())
    row = dict(
        notebook=identity,
        seed=receipt["seed"],
        scheduled=299,
        replies=len(turns),
        full_clock=clean,
        clicks=pairs["board_clicks"],
        pairs=pairs["pictured_pairs"],
        matches=pairs["matches"],
        photographs=pairs["originals"],
        chooser_return=chooser,
        raw_score=detail["score"],
        parquet=saved,
    )
    return row, turns, clock


def measure():
    frozen = read(HERE / "frozen.json")
    launches = read(HERE / "launches.json")
    assert [r["game"] for r in launches] == list(ORDER)
    assert all(a["finished"] <= b["started"] for a, b in pairwise(launches))
    games, turns, boards, camera = {}, {}, {}, {}
    with TemporaryDirectory() as temp:
        for entry in launches:
            name = entry["game"]
            identity = frozen[name.split("-")[0]]
            assert entry["notebook"] == identity and entry["exit_code"] == 0
            games[name], turns[name], camera[name] = measured_game(
                name, identity, Path(temp) / (name + ".tar")
            )
    for label in SHUFFLES:
        parent, trial = ["%s-%s" % (role, label) for role in ("parent", "trial")]
        a, b = games[parent], games[trial]
        assert a["seed"] == b["seed"]
        difference = next(
            (
                {
                    "seconds": x["seconds"],
                    "frame": x["frame"],
                    "same_jpeg": x["image_sha256"] == y["image_sha256"],
                    "parent": [x["tool"], x["params"]],
                    "trial": [y["tool"], y["params"]],
                }
                for x, y in zip(turns[parent], turns[trial])
                if x["frame"] == y["frame"]
                and (x["tool"], x["params"]) != (y["tool"], y["params"])
            ),
            None,
        )
        saving = (
            round(a["matches"][-1]["seconds"] - b["matches"][-1]["seconds"], 2)
            if a["pairs"] == b["pairs"] == 5
            else None
        )
        columns = [
            [(r["seconds"], r["params"]) for r in turns[role] if r["tool"] == "click"][
                1:
            ]
            for role in (parent, trial)
        ]
        location = next(
            (
                dict(
                    board_click=index,
                    parent_s=x[0],
                    trial_s=y[0],
                    parent_xy=x[1],
                    trial_xy=y[1],
                )
                for index, (x, y) in enumerate(zip(*columns), 1)
                if x[1] != y[1]
            ),
            None,
        )
        boards[label] = dict(
            first_different_control=difference,
            first_different_card=location,
            finish_seconds_saved=saving,
            qualifies=saving is not None and saving > 0 and b["clicks"] <= a["clicks"],
        )
    replays = read(HERE / "replays.json")
    assert set(replays) == set(ORDER)
    for name, reports in replays.items():
        for kind, report in reports.items():
            assert report["game"] == name
            role = name.split("-")[0]
            if kind == "own":
                assert (
                    report["notebook_role"] == role
                    and report["matching_prefix"] == len(turns[name])
                    and report["first_change"] is None
                )
            else:
                assert kind == "other" and report["notebook_role"] != role
            rows = {r["frame"]: r for r in turns[name]}
            if report["first_change"]:
                change = report["first_change"]
                row = rows[change["frame"]]
                assert (
                    change["recorded"] == [row["tool"], row["params"]]
                    and row["image_sha256"] == change["picture"]
                )
            for event in report["within_packet_events"]:
                assert report["notebook_role"] == "trial"
                click = rows[round(event["clicked_s"] * 20)]
                assert (
                    click["tool"] == "click"
                    and rows[click["frame"] + 4]["previous"]["ok"]
                )
                earlier, now = event["photographs"]
                assert (
                    event["clicked_s"] < earlier["time"] < now["time"]
                    and abs(now["time"] - earlier["time"] - 0.05) < 1e-6
                )
                assert (
                    rows[event["frame"]]["image_sha256"] == now["jpeg"]
                    and rows[event["frame"]]["seconds"] == now["time"]
                )
                assert camera[name][round(earlier["time"] * 20)] == earlier["jpeg"]
    qualifies = (
        all(row["full_clock"] for row in games.values())
        and all(b["qualifies"] for b in boards.values())
        and sum(b["finish_seconds_saved"] for b in boards.values()) >= 2
    )
    return dict(games=games, boards=boards, qualifies_for_stock_regression=qualifies)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    result = measure()
    if args.record:
        (HERE / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == read(HERE / "results.json")
    for key, row in result["games"].items():
        print(
            key,
            row["replies"],
            row["clicks"],
            row["pairs"],
            [m["seconds"] for m in row["matches"]],
        )
    print(result["boards"], result["qualifies_for_stock_regression"])
