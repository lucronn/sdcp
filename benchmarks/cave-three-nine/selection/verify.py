"""Reconcile the paired public games, digit reads, received controls and cave outcomes."""

import gzip
import json
import re
import runpy
import subprocess
import sys
import tarfile
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
BENCH = STUDY.parent
sys.path[:0] = [str(STUDY), str(BENCH / "submission-output")]
from candidate import CAVE_DIGITS
from optics import baseline, field_mask, read_number
from rpc_trace import reconcile
from submission_output import audit_file

GAMES = {"off_line", "asteroid_capitalist", "cavebots", "blarglike"}


def read(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)


def lines(path):
    return [json.loads(row) for row in gzip.decompress(path.read_bytes()).splitlines()]


def practice_readers(ids):
    name = "cave_practice_digits.py"
    original = BENCH / "cave-practice-readback" / name
    assert sha256(original.read_bytes()).hexdigest() == ids["parent_observer"]
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / name
        path.write_bytes(original.read_bytes())
        subprocess.run(
            ["git", "apply", str(HERE / "practice.patch")], cwd=tmp, check=True
        )
        assert sha256(path.read_bytes()).hexdigest() == ids["candidate_observer"]
        return runpy.run_path(str(original))["cave_number"], runpy.run_path(str(path))[
            "cave_number"
        ]


def missed_digit(mask, printed, reading):
    columns = []
    for run in re.finditer(b"\x01+", bytes(mask.getprojection()[0])):
        if columns and run.start() - columns[-1][1] >= 10:
            break
        columns.append(run.span())
    assert len(str(printed)) == len(str(reading)) == len(columns)
    (index,) = [i for i, (a, b) in enumerate(zip(str(printed), str(reading))) if a != b]
    left, right = columns[index]
    glyph = mask.crop((left, 0, right, mask.height))
    glyph = glyph.crop(glyph.getbbox())
    small = glyph.resize((8, 10), Image.Resampling.BOX).convert(
        "1", dither=Image.Dither.NONE
    )
    bits = int.from_bytes(small.tobytes(), "big")
    return {
        "printed_digit": int(str(printed)[index]),
        "read_digit": int(str(reading)[index]),
        "native_size": list(glyph.size),
        "normalized_bits": small.tobytes().hex(),
        "distance_to_5": (bits ^ CAVE_DIGITS[5]).bit_count(),
        "distance_to_6": (bits ^ CAVE_DIGITS[6]).bit_count(),
    }


def optical(ids):
    parent_reader, trial_reader = practice_readers(ids)
    labels = read(STUDY / "fresh-labels.json")
    before, after = [
        read(HERE / f"optical-{mode}.json.gz") for mode in ("parent", "candidate")
    ]
    for mode, data in (("parent", before), ("candidate", after)):
        assert (
            data["source"] == ids[mode + "_agent"]
            and data["observer"] == ids[mode + "_observer"]
        )
        block = data["reported"]
        assert len({row["source"] for row in block}) == len(block) == 32
        assert all(
            row["agent"] == row["observer"] == (13 if mode == "candidate" else 19)
            for row in block
        )
    assert [(r["frame"], r["source"], r["mask"]) for r in before["reported"]] == [
        (r["frame"], r["source"], r["mask"]) for r in after["reported"]
    ]
    reported = {row["frame"]: row for row in after["reported"]}
    with tarfile.open(BENCH / "cave-counter-reuse/iron-pictures.tar.xz") as archive:
        checked = set()
        for item in archive:
            frame = int(Path(item.name).stem)
            assert frame not in checked
            checked.add(frame)
            jpeg = archive.extractfile(item).read()
            assert sha256(jpeg).hexdigest() == reported[frame]["source"]
            mask = field_mask(BytesIO(jpeg), 416)
            assert sha256(mask.tobytes()).hexdigest() == reported[frame]["mask"]
            assert parent_reader(mask, 0) == baseline(mask, 0) == 19
            assert trial_reader(mask, 0) == read_number(mask, 0) == 13
        assert checked == set(reported)
    correct = {k: [0, 0] for k in ("agent", "observer")}
    remaining = []
    for label, old, new in zip(labels, before["fields"], after["fields"], strict=True):
        path = BENCH.parent / label["path"]
        assert (
            sha256(path.read_bytes()).hexdigest()
            == label["source"]
            == old["source"]
            == new["source"]
        )
        mask = field_mask(path, label["x"])
        assert (
            sha256(mask.tobytes()).hexdigest()
            == label["mask"]
            == old["mask"]
            == new["mask"]
        )
        assert (
            old["label"] == new["label"] == label["printed"]
            and old["id"] == new["id"] == label["id"]
        )
        assert old["observer"] == parent_reader(mask, 0) and new[
            "observer"
        ] == trial_reader(mask, 0)
        for key, counts in correct.items():
            practice = key == "observer"
            assert old[key] == baseline(mask, 0, corrected=practice) and new[
                key
            ] == read_number(mask, 0, practice=practice)
            counts[0] += old[key] == label["printed"]
            counts[1] += new[key] == label["printed"]
            assert old[key] != label["printed"] or new[key] == label["printed"]
        if new["agent"] != label["printed"]:
            remaining.append(
                {
                    "id": label["id"],
                    "printed": label["printed"],
                    "read": new["agent"],
                    **missed_digit(mask, label["printed"], new["agent"]),
                }
            )
    assert len(labels) == 104 and correct == {"agent": [48, 101], "observer": [48, 101]}
    return {
        "fields": len(labels),
        "original_iron_pictures": len(after["reported"]),
        "correct": correct,
        "remaining": remaining,
    }


def cave_outcomes(ep, rows, images, mode):
    by_frame = {r["frame"]: r for r in rows}
    builds = [r["cave_build_spend"] for r in rows if "cave_build_spend" in r]
    assert builds == ep["cave_builds"]["verified"]
    for purchase in builds:
        start, end = purchase["frame"], purchase["observed_frame"]
        assert by_frame[start]["tool"] == "press_key" and by_frame[start]["params"] == {
            "key": "q"
        }
        assert start < purchase["applied_frame"] <= end
        for frame, key in ((start, "stone"), (end, "stone_after")):
            name = by_frame[frame][
                "cave_build_offer" if frame == start else "cave_build_spend"
            ]["image"]
            file = HERE / "pictures" / images[name]
            assert (
                sha256(file.read_bytes()).hexdigest() == by_frame[frame]["image_sha256"]
            )
            mask = field_mask(file, 749)
            stone = (
                baseline(mask, 0, corrected=True)
                if mode == "parent"
                else read_number(mask, 0, practice=True)
            )
            assert stone == purchase[key]
        assert purchase["stone"] - purchase["stone_after"] == purchase["cost"]
    digs = []
    for row in rows:
        event = row.get("dig_outcome", {})
        if event.get("outcome") != "excavated":
            continue
        first = by_frame[event["click_frame"]]
        assert first["tool"] == "click" and first["cave_scene"] == "battle"
        pictures = event["pictures"]
        assert first["frame"] < event["applied_frame"] <= pictures[-1]["frame"]
        assert first["frame"] == pictures[0]["frame"] and len(pictures) == 3
        assert all(
            p["sha256"] == by_frame[p["frame"]]["image_sha256"] for p in pictures
        )
        assert (
            pictures[1]["stone"] > pictures[0]["stone"]
            and pictures[2]["stone"] >= pictures[1]["stone"]
        )
        file = HERE / "pictures" / images[event["image"]]
        assert sha256(file.read_bytes()).hexdigest() == file.stem
        with Image.open(file) as sheet:
            sheet.verify()
        digs.append(event["click_frame"])
    assert len(digs) == ep["cave_digs"]["excavated"]
    interval = ep["cave_survival"]["best_battle_hud_interval"]
    for when, entry in interval["images"].items():
        file = HERE / "pictures" / images[entry["image"]]
        assert (
            sha256(file.read_bytes()).hexdigest()
            == entry["sha256"]
            == by_frame[interval[when + "_frame"]]["image_sha256"]
        )
    old_cases = read(HERE / "optical-candidate.json.gz")["reported"]
    old_shapes = {case["mask"] for case in old_cases}
    old_photos = {case["source"] for case in old_cases}
    iron = {}
    for name, storage in images.items():
        if not name.endswith(".jpg"):
            continue
        frame = int(Path(name).stem.rsplit("-", 1)[1])
        picture = HERE / "pictures" / storage
        photo_hash = sha256(picture.read_bytes()).hexdigest()
        assert photo_hash == by_frame[frame]["image_sha256"] == picture.stem
        mask = field_mask(picture, 416)
        shape = sha256(mask.tobytes()).hexdigest()
        if shape in old_shapes:
            assert (
                baseline(mask, 0, corrected=False) == 19 and read_number(mask, 0) == 13
            )
            iron[frame] = {
                "frame": frame,
                "picture": storage,
                "same_jpeg_as_original_32": photo_hash in old_photos,
            }
    return {
        "digs": len(digs),
        "builds": len(builds),
        "battle_s": interval["duration_s"],
        "saved_iron_13": [iron[f] for f in sorted(iron)],
    }


def game_run(ids, host, arm, minutes):
    mode = "parent" if arm == "parent" else "candidate"
    folder = HERE / "games" / (host + "-" + arm)
    info = read(folder / "source.json")
    assert (info["ready_notebook"], info["served_agent"], info["observer"]) == (
        ids[mode],
        ids[mode + "_agent"],
        ids[mode + "_observer"],
    )
    raw = read(folder / "practice.json")
    episodes = raw.get("episodes", [raw])
    gateway = {
        g["game_id"]: g
        for g in read(folder / "gga_run_details.json")["per_game_results"]
    }
    parquet = {
        g["game_id"]: g for g in audit_file(folder / "submission.parquet")["rows"]
    }
    assert (
        set(gateway)
        == set(parquet)
        == {ep["game"] for ep in episodes}
        == (GAMES if arm in ("circuit", "repeat") else {"cavebots"})
    )
    outcomes = {}
    ledgers = {}
    for ep in episodes:
        name = ep["game"]
        assert (
            ep["notebook_sha256"] == ids[mode]
            and ep["source_sha256"] == ids[mode + "_agent"]
        )
        assert (
            ep["game_s"] == minutes * 60
            and ep["wall_capped_s"] is None
            and ep["practice_date"] == "2026-03-11"
        )
        assert ep["practice_request_builder"] == "reuse-tool-catalog"
        rows = lines(folder / name / "turns.jsonl.gz")
        ticks = lines(folder / name / "decision-timings.jsonl.gz")
        frames = [r["frame"] for r in rows]
        assert frames == sorted(set(frames)) and set(frames) <= set(
            range(4, round(minutes * 1200), 4)
        )
        assert (
            len(frames)
            == ep["steps"]
            == ep["decision_grid"]["observed_points"]
            == gateway[name]["steps"]
        )
        assert gateway[name]["status"] == parquet[name]["episode_status"] == "ok"
        errors = ep["agent_errors"] + ep["refused"] + ep["dropped"]
        assert (
            errors
            == gateway[name]["action_errors"]
            + gateway[name]["cadence_stats"]["refused"]
            + gateway[name]["dropped"]
        )
        for i, (r, t) in enumerate(zip(rows, ticks, strict=True)):
            assert (
                r["frame"] == t["frame"]
                and r["seconds"] == t["seconds"] == r["frame"] / 20
            )
            assert r["relay_ms"] == t["relay_ms"] and t["ok"]
            if i and r["frame"] == frames[i - 1] + 4:
                assert (
                    r["previous"]["ok"] and r["previous"]["tool"] == rows[i - 1]["tool"]
                )
        expected = range(4, round(minutes * 1200), 4)
        outcomes[name] = {
            "seed": ep["seed"],
            "game_s": ep["game_s"],
            "episode_wall_s": ep["rendering"]["episode_wall_s"],
            "turns": len(rows),
            "missing": sorted(set(expected) - set(frames)),
            "errors": errors,
        }
        if name == "cavebots":
            outcomes[name].update(cave_outcomes(ep, rows, info["pictures"], mode))
        ledgers[name] = {r["frame"]: r for r in rows}
    return outcomes, ledgers


def report():
    ids = read(HERE / "identity.json")
    assert sha256((HERE / "digits.patch").read_bytes()).hexdigest() == ids["patch"]
    vision = optical(ids)
    hosts = {}
    for host in ("mac", "linux"):
        suite = (HERE / (host + "-suite.log")).read_text()
        assert suite.rstrip().endswith("OK")
        tests = int(re.search(r"^Ran (\d+) tests ", suite, re.MULTILINE).group(1))
        parent, a = game_run(ids, host, "parent", 1)
        candidate, b = game_run(ids, host, "candidate", 1)
        circuit, first_turns = game_run(ids, host, "circuit", 0.5)
        latest = "circuit"
        diagnosis = {}
        if host == "linux":
            first = circuit
            circuit, repeated = game_run(ids, host, "repeat", 0.5)
            latest = "repeat"
            compared = {}
            for game in GAMES:
                l, r = first_turns[game], repeated[game]
                shared = l.keys() & r.keys()
                compared[game] = {
                    "shared": len(shared),
                    "identical_pictures": sum(
                        l[f]["image_sha256"] == r[f]["image_sha256"] for f in shared
                    ),
                    "identical_moves": sum(
                        (l[f]["tool"], l[f]["params"]) == (r[f]["tool"], r[f]["params"])
                        for f in shared
                    ),
                }
            exchanges = reconcile(
                HERE / "games/linux-repeat", HERE / "linux-repeat-trace.json.gz"
            )
            original_gap = {}
            for name, ledger in (
                ("parent", a),
                ("candidate", b),
                ("circuit", first_turns),
                ("repeat", repeated),
            ):
                if 308 not in ledger["cavebots"]:
                    continue
                row = ledger["cavebots"][308]
                times = lines(
                    HERE
                    / "games"
                    / ("linux-" + name)
                    / "cavebots/decision-timings.jsonl.gz"
                )
                clock = next(t for t in times if t["frame"] == 308)
                callback_ms = clock["agent_wall_ns"] / 1e6
                original_gap[name] = {
                    "picture": row["image_sha256"],
                    "tool": row["tool"],
                    "params": row["params"],
                    "relay_ms": row["relay_ms"],
                    "callback_ms": round(callback_ms, 3),
                    "outside_callback_ms": round(row["relay_ms"] - callback_ms, 3),
                }
            assert (
                len(
                    {
                        (x["picture"], x["tool"], tuple(sorted(x["params"].items())))
                        for k, x in original_gap.items()
                        if k != "repeat"
                    }
                )
                == 1
            )
            assert 312 in first["cavebots"]["missing"]
            diagnosis = {
                "first_circuit": first,
                "repeat_shared_turns": dict(sorted(compared.items())),
                "frame_308": original_gap,
                "repeat_clocks": exchanges,
            }
        left, right = a["cavebots"], b["cavebots"]
        common = left.keys() & right.keys()
        p, c = parent["cavebots"], candidate["cavebots"]
        assert p["seed"] == c["seed"]
        complete = all(
            not q["missing"] and not q["errors"] for q in [p, c, *circuit.values()]
        )
        hosts[host] = {
            "parent": p,
            "candidate": c,
            "circuit": circuit,
            "circuit_run": host + "-" + latest,
            **diagnosis,
            "tests": tests,
            "common_turns": len(common),
            "same_pictures": sum(
                left[f]["image_sha256"] == right[f]["image_sha256"] for f in common
            ),
            "same_moves": sum(
                (left[f]["tool"], left[f]["params"])
                == (right[f]["tool"], right[f]["params"])
                for f in common
            ),
            "complete_clean_games": complete,
            "maintained_outcomes": c["digs"] >= p["digs"]
            and c["builds"] >= p["builds"],
        }
    qualified = all(
        h["complete_clean_games"] and h["maintained_outcomes"] for h in hosts.values()
    )
    return {"identity": ids, "optics": vision, "hosts": hosts, "qualified": qualified}


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
