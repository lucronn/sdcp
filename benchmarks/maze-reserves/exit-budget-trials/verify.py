"""Build the tested notebook cells and check the public maze games against their receipts."""

import argparse
import json
import subprocess
import sys
from hashlib import sha256
from io import BytesIO
from itertools import pairwise
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
PARENT = BENCH / "flight-shield-centers/window-reads/candidate.ipynb"
IDS = json.loads((HERE / "identity.json").read_bytes())
sys.path.insert(0, str(BENCH / "maze-bank-stairs"))
GAME = run_path(str(BENCH / "maze-bank-stairs/verify.py"))
PIXELS = run_path(str(BENCH / "maze-exits/maze_pixels.py"))


def build(role):
    contents = PARENT.read_bytes()
    assert sha256(contents).hexdigest() == IDS["installed"]
    if role == "installed":
        return contents
    book = json.loads(contents)
    (cell,) = [c for c in book["cells"] if c["id"] == "agent"]
    magic, source = "".join(cell["source"]).split("\n", 1)
    assert (
        magic == "%%writefile agent.py"
        and sha256(source.encode()).hexdigest() == IDS["installed_agent"]
    )
    with TemporaryDirectory() as tmp:
        agent = Path(tmp) / "agent.py"
        agent.write_text(source)
        subprocess.run(
            ["patch", "-s", "-p0", "-i", str(HERE / (role + ".patch"))],
            cwd=tmp,
            check=True,
        )
        source = agent.read_text()
    assert sha256(source.encode()).hexdigest() == IDS[role + "_agent"]
    cell["source"] = (magic + "\n" + source).splitlines(keepends=True)
    result = (json.dumps(book, indent=1) + "\n").encode()
    assert sha256(result).hexdigest() == IDS[role]
    return result


def game(role, day, *, overlap=False):
    label = "overlap-" + role if overlap else role
    summary, rows, files = GAME["read_game"](
        HERE / (day + "-" + label + ".tar.xz"), IDS[role], day
    )
    game = json.loads(files["practice.json"])
    assert json.loads(files["served.json"])["agent"] == IDS[role + "_agent"]
    (details,) = json.loads(files["gga_run_details.json"])["per_game_results"]
    opening = files["opening/00072.jpg"]
    assert sha256(opening).hexdigest() == rows[72]["image_sha256"]
    assert PIXELS["printed_date"](BytesIO(opening)) == day
    if day == "2026-04-17" and not overlap:
        for frame in range(2424, 2441, 4):
            raw = files[f"wall-{frame}.jpg"]
            assert sha256(raw).hexdigest() == rows[frame]["image_sha256"]
    invalid = sum(
        right["previous"].get("tool") != left["tool"]
        or right["previous"].get("ok") is not True
        or right["previous"].get("frame") != right["frame"]
        or any(
            right["previous"].get(k) for k in ("error", "replaced", "dropped", "notice")
        )
        for left, right in pairwise(rows.values())
    )
    clean = (
        not summary["errors"]
        and not summary["refused"]
        and not summary["dropped"]
        and not summary["missing_frames"]
        and not summary["wall_capped"]
        and not invalid
        and not details["action_errors"]
        and not details["cadence_stats"].get("replaced", 0)
        and list(rows) == list(range(4, 12000, 4))
    )
    return {
        "seed": summary["seed"],
        "peak": summary["peak"],
        "raw_score": summary["raw_score"],
        "game_seconds": summary["game_seconds"],
        "wall_capped": summary["wall_capped"],
        "turns": len(rows),
        "bad_receipts": invalid,
        "clean": clean,
        "missing_frames": summary["missing_frames"],
        "attempt_peaks": [life["peak"]["score"] for life in game["maze_attempts"]],
    }, rows


def checked_picture(name, row):
    data = (HERE / name).read_bytes()
    assert sha256(data).hexdigest() == row["image_sha256"], name
    board, hud = PIXELS["read_picture"](BytesIO(data))
    assert hud == row["hud"]
    return board


def materialize(book, root):
    for cell in json.loads(book)["cells"]:
        first, _, contents = "".join(cell["source"]).partition("\n")
        if first.startswith("%%writefile "):
            filename = first.split()[1]
            assert Path(filename).name == filename and filename.endswith(".py")
            (root / filename).write_text(contents)


def focused_tests():
    for role, name in [("wall", "entry_wall_cases"), ("detour", "flower_detour_cases")]:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialize(build(role), root)
            case_file = name + ".py"
            (root / case_file).write_bytes((HERE / case_file).read_bytes())
            subprocess.run(
                [sys.executable, "-m", "unittest", name], cwd=root, check=True
            )


def pricing(book, row):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        materialize(book, root)
        proc = subprocess.run(
            [sys.executable, str(HERE / "price.py"), tmp],
            input=json.dumps(row),
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(proc.stdout)


def compare(day):
    roles = ("installed", "detour")
    runs, streams = {}, {}
    for role in roles:
        build(role)
        runs[role], streams[role] = game(role, day)
    assert len({r["seed"] for r in runs.values()}) == 1
    control = streams["installed"]
    comparisons = {
        role: GAME["forks"](control, streams[role])
        for role in roles
        if role != "installed"
    }
    result = {"day": day, "games": runs, "comparisons": comparisons}
    if day == "2026-04-17":
        build("wall")
        reports = {
            role: json.loads((HERE / (role + "-replay.json")).read_bytes())
            for role in ("installed", "wall", "detour")
        }
        archive = HERE.parent / "april-17-installed/installed-april-17.tar.xz"
        _, previous, _ = GAME["read_game"](
            archive,
            "0b28ab9769e38b9d430ab9095903fd70999251561d921e195ac33006819d7f97",
            day,
        )
        for role, report in reports.items():
            assert report["notebook"] == IDS[role]
            digest = sha256()
            for r in list(previous.values())[: report["matching_turns"]]:
                packet = [r["frame"], r["image_sha256"], r["tool"], r["params"]]
                digest.update(
                    json.dumps(packet, sort_keys=True, separators=(",", ":")).encode()
                    + b"\n"
                )
            assert digest.hexdigest() == report["controls_sha256"]
        result["overlapping_first_runs"] = {
            role: game(role, day, overlap=True)[0] for role in reports
        }
        assert (
            reports["installed"]["matching_turns"]
            == reports["wall"]["matching_turns"]
            == 2999
        )
        result["wall_confirmations"] = [
            e for e in reports["wall"]["confirmed_transitions"] if e["confirmed"]
        ]
        # The first two visits show one apparent change in the wall layout at entry.
        before, obscured, clear, later = [
            checked_picture(f"wall-{f}.jpg", previous[f])
            for f in (1396, 3824, 3836, 3840)
        ]
        conflicts = [
            i
            for i, (a, b) in enumerate(zip(before, obscured, strict=True))
            if (a == "#") != (b == "#")
        ]
        (cell,) = conflicts
        assert (
            before[cell] == clear[cell] == later[cell] == "#" and obscured[cell] == "."
        )
        assert clear.index("@") != later.index("@")
        result["wall_cell"] = cell
        changed = comparisons["detour"]["first_changed_reply_on_shared_picture"]
        if changed is not None:
            f = changed["frame"]
            assert reports["detour"]["frame"] == f
            assert (
                reports["detour"]["matching_turns"]
                == comparisons["detour"]["identical_prefix"]
            )
            assert changed["parent_key"] == reports["detour"]["recorded"][1]["key"]
            assert changed["trial_key"] == reports["detour"]["replayed"][1]["key"]
            b = checked_picture("first-choice.jpg", streams["detour"][f])
            assert b == streams["detour"][f]["maze_tiles"]
            result["junction_prices"] = pricing(build("installed"), control[f])
            ack = streams["detour"][f + 4]["previous"]
            assert ack["ok"] is True and ack["tool"] == "press_key"
            result["choice_receipt"] = ack
            separated = comparisons["detour"]["first_picture_difference"]["frame"]
            for frame in sorted(control.keys() & streams["detour"].keys()):
                if frame <= separated:
                    continue
                left, right = control[frame], streams["detour"][frame]
                if left["image_sha256"] == right["image_sha256"] and GAME["same_reply"](
                    left, right
                ):
                    result["first_rejoined"] = {
                        "frame": frame,
                        "seconds_after": round(
                            left["seconds"] - control[f]["seconds"], 1
                        ),
                        "player": left["maze_tiles"].index("@"),
                        "image_sha256": left["image_sha256"],
                    }
                    break
            result["after_the_fork"] = {}
            starting = control[f]["hud"]
            for role, rows in streams.items():
                for frame, row in rows.items():
                    hud = row.get("hud") or {}
                    if (
                        frame <= f
                        or not hud
                        or hud["score"] != hud["floor"] * hud["nutrients"]
                    ):
                        continue
                    if hud["battery"] == 0 or hud["floor"] != starting["floor"]:
                        result["after_the_fork"][role] = {
                            "frame": frame,
                            "seconds_after": round(
                                row["seconds"] - control[f]["seconds"], 1
                            ),
                            "hud": hud,
                            "food_gained": hud["nutrients"] - starting["nutrients"],
                        }
                        break
            for frame in sorted(control.keys() & streams["detour"].keys()):
                left = control[frame].get("hud") or {}
                right = streams["detour"][frame].get("hud") or {}
                if (
                    "nutrients" in left
                    and "nutrients" in right
                    and left["nutrients"] != right["nutrients"]
                ):
                    result["first_food_difference"] = {
                        "frame": frame,
                        "seconds": control[frame]["seconds"],
                        "installed": left,
                        "detour": right,
                    }
                    break
        result["advances_to_june"] = (
            all(run["clean"] for run in runs.values())
            and changed is not None
            and runs["detour"]["peak"]["score"] > runs["installed"]["peak"]["score"]
        )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", choices=IDS.keys() & {"installed", "wall", "detour"})
    parser.add_argument("--output", type=Path)
    parser.add_argument("--day", default="2026-04-17")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.build:
        if not args.output:
            parser.error("--build requires --output")
        args.output.write_bytes(build(args.build))
    else:
        result = compare(args.day)
        if args.check:
            assert result == json.loads((HERE / (args.day + ".json")).read_bytes())
            focused_tests()
        else:
            print(json.dumps(result, indent=2))
