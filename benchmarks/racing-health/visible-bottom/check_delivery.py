"""Compare both Mac notebooks and measure the public Ubuntu download on identical seeds."""
from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
SUBMISSION = HERE.parents[1] / "submission-output"
sys.path[:0] = [
    str(SUBMISSION / "selected-notebook"),
    str(SUBMISSION / "kaggle-save"),
    str(HERE.parent / "queued-refill"),
]
from audit_game import check_receipt
from report import summarize
from recheck_circuit import acknowledgments, compare
from roster import GAMES, read, read_circuit
from submission_output import audit_file, episode_coverage


def timings(rows):
    values = sorted(row["relay_ms"] for row in rows.values())
    assert len(values) == 149 and values[0] >= 0
    return dict(
        median=values[len(values) // 2],
        p95=values[ceil(len(values) * .95) - 1],
        maximum=values[-1],
    )


def differences(left, right, fields):
    assert list(left) == list(right) == list(range(4, 600, 4))
    changed = [frame for frame in left if any(left[frame][key] != right[frame][key] for key in fields)]
    return dict(matched=len(left) - len(changed), first_difference=changed[0] if changed else None)


def first_reply(rows):
    turns = iter(rows.values())
    first = next(turns)
    receipt = next(turns)["previous"]
    return dict(
        first_relay_ms=first["relay_ms"],
        first_run_frame=receipt["run_frame"],
        first_received_frame=receipt["received_frame"],
        first_execution=receipt["frame"],
    )


def receipt_offsets(rows):
    """Count frames from the issuing observation to arrival and to input effect."""
    turns = list(rows.values())
    assert turns[0]["frame"] == 4 and not turns[0]["previous"]
    assert all(turn["grid_frames"] == 4 and turn["fps"] == 20 for turn in turns)
    arrivals, effects = Counter(), Counter()
    for before, after in zip(turns, turns[1:]):
        assert check_receipt(before, after)
        receipt = after["previous"]
        assert all(type(receipt[k]) is int for k in ("run_frame", "received_frame", "frame"))
        # The first grid point strictly after the counted receipt can skip turns.
        assert receipt["frame"] == (receipt["received_frame"] // 4 + 1) * 4
        arrivals[receipt["run_frame"] - before["frame"]] += 1
        effects[receipt["frame"] - before["frame"]] += 1
    return dict(
        arrival_frames=dict(sorted(arrivals.items())),
        execution_frames=dict(sorted(effects.items())),
    )


def compare_receipts(download, returned):
    left, right = acknowledgments(download), acknowledgments(returned)
    assert list(left) == list(right) == list(range(8, 600, 4))
    changes = []
    matched = 0
    for frame in left:
        same_effect = download[frame]["previous"]["frame"] == returned[frame]["previous"]["frame"]
        matched += same_effect
        if same_effect and left[frame] == right[frame]:
            continue
        # Each receipt first appears in the observation following the command.
        command = frame - 4
        row = dict(command_frame=command, observation_frame=frame)
        for name, turns in (("download", download), ("returned", returned)):
            receipt = turns[frame]["previous"]
            row[name] = dict(
                tool=receipt["tool"],
                params=turns[command]["params"],
                run_frame=receipt["run_frame"],
                received_frame=receipt["received_frame"],
                effect_frame=receipt["frame"],
                relay_ms=turns[command]["relay_ms"],
            )
        changes.append(row)
    return dict(matching_effect_frames=matched, receipt_differences=changes)


def single_game(folder, identity, source, reference):
    episode = read(folder / "practice.json")
    native, = read(folder / "gga_run_details.json")["per_game_results"]
    score, = audit_file(folder / "submission.parquet")["rows"]
    assert episode["notebook_sha256"] == identity and episode["source_sha256"] == source
    assert episode["practice_date"] == "2026-12-23"
    assert episode["seed"] == native["seed"] == reference[1]["seed"]
    assert episode["game"] == native["game_id"] == score["game_id"] == "blarglike"
    assert episode["gateway_row"] == {key: score[key] for key in ("game_id", "score")}
    assert episode["gateway_reading"] == score["reading"]
    assert score["episode_status"] == native["status"] == "ok"
    coverage = episode_coverage("blarglike", 30, score, native)
    assert not coverage["problems"] and not native["render_stats"]["input_timeouts"]
    assert native["picture_stats"]["drawn"] == 600
    photo = episode["practice_score"]["picture"]
    assert sha256((folder / photo["image"]).read_bytes()).hexdigest() == photo["sha256"]
    data = gzip.decompress((folder / "turns.jsonl.gz").read_bytes())
    turns = [json.loads(line) for line in data.splitlines()]
    assert len(turns) == episode["steps"] == coverage["replies"] == 149
    rows = {turn["frame"]: turn for turn in turns}
    return rows, dict(
        practice_points=episode["practice_score"]["value"],
        **receipt_offsets(rows),
        relay_ms=timings(rows),
        commands_vs_original=differences(reference[0], rows, ("tool", "params")),
        images_vs_original=differences(reference[0], rows, ("image_sha256",)),
    )


def complete_photo_set(ubuntu, repeat):
    """In the temporary extraction, supply the maze image pinned by the first run."""
    def maze_image(root):
        circuit = root / "circuit"
        episodes = read(circuit / "practice.json")["episodes"]
        maze, = (row for row in episodes if row["game"] == "blarglike")
        photo = maze["practice_score"]["picture"]
        assert photo["image"] == "maze-001-peak.jpg"
        return circuit / "games/blarglike" / photo["image"], photo["sha256"]

    path, expected = maze_image(ubuntu)
    source, actual = maze_image(repeat)
    data = source.read_bytes()
    assert expected == actual == sha256(data).hexdigest()
    with path.open("xb") as output:
        output.write(data)
    return expected


def check_repeat(repeat, package, original, baseline):
    linux = repeat / "circuit"
    book = package["notebook"]
    report = summarize(linux, book, repeat / "saves", package["native_helpers"])
    assert report == read(repeat / "report.json")
    assert report["saves"] == original["saves"]
    assert read(linux / "practice.json")["source_sha256"] == package["agent"]
    records = read_circuit(linux, book, raw=True, practice_date="2026-12-23")
    for native in read(linux / "gga_run_details.json")["per_game_results"]:
        game = native["game_id"]
        rows, stats = records[game]
        before, prior = baseline[game]
        result = report["games"][game]
        assert stats["seed"] == prior["seed"]
        assert not native["render_stats"]["input_timeouts"]
        assert not result["problems"] and not any(result["errors"].values())
        assert result["pictures"] == 600 and result["scheduled"] == 149
        assert result["replies"] + len(result["missing_frames"]) == result["scheduled"]
        assert len(rows) == result["replies"]
        result.update(
            practice_value=stats["value"],
            confirmed_replies=len(rows) - 1,
            **first_reply(rows),
            **receipt_offsets(rows),
            original_images_matched=sum(
                row["image_sha256"] == before[frame]["image_sha256"] for frame, row in rows.items()
            ),
            original_commands_matched=sum(
                row["tool"] == before[frame]["tool"] and row["params"] == before[frame]["params"]
                for frame, row in rows.items()
            ),
        )
    return report


def inspect(mac, ubuntu, repeat, summary=None):
    package, host = read(HERE / "package.json"), read(HERE / "hosted.json")
    released = package["notebook"]
    comparison = compare(package, host, mac / "download", mac / "returned")
    linux = ubuntu / "circuit"
    pin = read(ubuntu / "release.json")
    assert all(pin[key] == package[key] for key in ("notebook", "source", "native_helpers"))
    assert pin == read(repeat / "release.json")
    stage = read(ubuntu / "stage/stage.json")
    assert stage == read(repeat / "stage/stage.json")
    kit = read(SUBMISSION / "public-roster/hosted-linux/inputs.json")
    assert all(stage[key] == package[key] for key in ("agent", "notebook", "source"))
    assert stage["sdk_commit"] == kit["commit"]
    assert stage["verified_files"] == len(kit["files"])
    assert stage["game_assets"] == sum(name.startswith("assets/") for name in kit["files"])
    report = summarize(linux, released, ubuntu / "saves", package["native_helpers"])
    assert report == read(ubuntu / "report.json")
    for result in report["games"].values():
        assert not result["problems"] and not any(result["errors"].values())
        assert result["steps"] == result["replies"] == result["scheduled"] == 149
    for evidence in report["saves"].values():
        assert evidence["cells"] == host["source_cells"]
        assert evidence["rows"] == host["output"]["rows"]
    runs = {"mac_download": mac / "download", "mac_returned": mac / "returned", "ubuntu": linux}
    circuits = {}
    for label, folder in runs.items():
        identity = host["returned_sha256"] if label == "mac_returned" else released
        practice = read(folder / "practice.json")
        assert practice["practice_date"] == "2026-12-23"
        assert practice["source_sha256"] == package["agent"]
        circuits[label] = read_circuit(
            folder, identity, raw=label == "ubuntu", practice_date=practice["practice_date"]
        )
        for game in read(folder / "gga_run_details.json")["per_game_results"]:
            assert game["render_stats"]["input_timeouts"] == 0
            assert game["picture_stats"]["drawn"] == 600
    observations = {}
    for game in GAMES:
        readings = {label: data[game] for label, data in circuits.items()}
        assert len({stats["seed"] for _, stats in readings.values()}) == 1
        if not all(stats["clean"] for _, stats in readings.values()):
            raise ValueError(f"Incomplete observation clock or delivery receipt in {game}")
        mac_rows = readings["mac_download"][0]
        linux_rows = readings["ubuntu"][0]
        offsets = {label: receipt_offsets(rows) for label, (rows, _) in readings.items()}
        receipts = compare_receipts(mac_rows, readings["mac_returned"][0])
        differences_count = len(receipts["receipt_differences"])
        assert differences_count + comparison[game]["matching_acknowledgments"] == 148
        comparison[game].update(receipts)
        cross_host = dict(
            commands=differences(mac_rows, linux_rows, ("tool", "params")),
            decision_images=differences(mac_rows, linux_rows, ("image_sha256",)),
            **first_reply(linux_rows),
            practice_scores={label: data[1]["value"] for label, data in readings.items()},
            arrival_frames={label: data["arrival_frames"] for label, data in offsets.items()},
            execution_frames={label: data["execution_frames"] for label, data in offsets.items()},
            relay_ms={label: timings(rows) for label, (rows, _) in readings.items()},
        )
        first = cross_host["commands"]["first_difference"]
        if first is not None:
            cross_host["first_commands"] = {
                label: {key: rows[first][key] for key in ("frame", "tool", "params", "image_sha256")}
                for label, rows in (("mac_download", mac_rows), ("ubuntu", linux_rows))
            }
        observations[game] = cross_host
    repeats = {}
    rows = {}
    for label, identity in (("download", released), ("returned", host["returned_sha256"])):
        original = circuits["mac_" + label]["blarglike"]
        rows[label], repeats[label] = single_game(
            mac / "single" / label, identity, package["agent"], original
        )
    repeats.update(compare_receipts(rows["download"], rows["returned"]))
    results = dict(
        stage=stage,
        ubuntu=report,
        ubuntu_repeat=check_repeat(repeat, package, report, circuits["ubuntu"]),
        mac_all_receipts_and_decisions_match=all(row["qualifies"] for row in comparison.values()),
        mac_pair=comparison,
        public_download_across_hosts=observations,
        single_game_mac=repeats,
    )
    if summary is not None:
        assert read(summary / "release.json") == pin
        assert read(summary / "stage/stage.json") == stage
        results["ubuntu_summary_run"] = check_repeat(summary, package, report, circuits["ubuntu"])
    return results


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mac", type=Path)
    cli.add_argument("ubuntu", type=Path)
    cli.add_argument("repeat", type=Path)
    cli.add_argument("summary", type=Path, nargs="?", help="Ubuntu run with workflow gap reporting")
    args = cli.parse_args()
    pins = read(HERE / "entry-archives.json")
    with TemporaryDirectory() as scratch:
        root = Path(scratch)
        for name, path in vars(args).items():
            if path is None:
                continue
            assert path.stat().st_size == pins[name]["bytes"]
            assert sha256(path.read_bytes()).hexdigest() == pins[name]["sha256"]
            with ZipFile(path) as linked:
                linked.extractall(root / name)
        photo = complete_photo_set(root / "ubuntu", root / "repeat")
        summary = root / "summary" if args.summary else None
        results = inspect(root / "mac", root / "ubuntu", root / "repeat", summary)
        results["maze_picture_from_repeat_sha256"] = photo
    print(json.dumps(results, indent=2, allow_nan=False))
