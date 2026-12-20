"""Replay the two independent pairs through the installed, earlier and new native notebooks."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from statistics import median
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
EVIDENCE = run_path(str(HERE / "openings.py"))
REPLAY = run_path(str(EVIDENCE["REPLAY"]))
TRANSCRIPT = run_path(str(HERE.parent / "fresh-boards/replay.py"))["transcript"]


def identities():
    ids, _ = run_path(str(HERE / "independent.py"))["registration"]()
    earlier = json.loads((HERE.parent / "identity.json").read_bytes())
    return {**{name: dict(candidate=ids[role], agent_sha256=ids[role + "_agent"])
               for name, role in (("installed", "parent"), ("new", "candidate"))}, "earlier": earlier}


def run(role, book, kit, records):
    ids = identities()
    tested = ids[role]
    out = {}
    with TemporaryDirectory() as folder:
        runtime = Path(folder) / "notebook"
        REPLAY["build_runtime"](book, runtime, expected=tested)
        assert sha256((runtime / "agent.py").read_bytes()).hexdigest() == tested["agent_sha256"]
        for slot in EVIDENCE["SLOTS"]:
            original = ids["installed" if slot.endswith("-parent") else "new"]
            with REPLAY["archived_inputs"](records / (slot + ".tar.xz"), records / "opening-images.tar.zst",
                                          optical_opening=True) as raw:
                served = json.loads((raw / "served.json").read_bytes())
                assert (served["notebook"], served["agent"]) == (original["candidate"], original["agent_sha256"])
                player = REPLAY["LOAD_PLAYER"](book, kit, runtime)
                out[slot] = REPLAY["replay_decisions"](player, tested["candidate"], raw, kit, 11996,
                                                       measure_images=True, optical_opening=True)
    return out


def audit(records):
    ids = identities()
    reports = {role: json.loads((records / f"replay-{role}.json").read_bytes()) for role in ids}
    assert all(set(report) == set(EVIDENCE["SLOTS"]) for report in reports.values())
    timed = json.loads((records / "archive-to-moves.json").read_bytes())
    assert timed["system"] == "Darwin" and timed["arch"] == "arm64"
    assert set(timed["runs"]) == {"december-11-parent", "june-19-candidate"}
    totals = {}
    for slot in EVIDENCE["SLOTS"]:
        with tarfile.open(records / (slot + ".tar.xz")) as archive:
            rows = list(map(json.loads, archive.extractfile("turns.jsonl")))
        assert [r["frame"] for r in rows] == list(range(4, 12000, 4))
        owner = "installed" if slot.endswith("-parent") else "new"
        if slot in timed["runs"]:
            prefix = timed["runs"][slot]
            assert prefix["notebook"] == ids[owner]["candidate"] and prefix["turns"] == 60
            assert prefix["control_digest"] == TRANSCRIPT(rows[:60])
            assert prefix["archive_sha256"] == sha256((records / (slot + ".tar.xz")).read_bytes()).hexdigest()
            assert prefix["jpeg_inputs"] == sum(not REPLAY["has_recorded_scene"](r) for r in rows[:60])
            for key in ("xz", "zstd"):
                samples = prefix["samples_ms"][key]
                assert len(samples) == 6 and min(samples) > 0 and round(median(samples), 3) == prefix["median_ms"][key]
        totals[slot] = {}
        for role in ids:
            report = reports[role][slot]
            count = report["matching_turns"]
            assert report["notebook"] == ids[role]["candidate"] and 0 <= count <= len(rows)
            assert report["controls_sha256"] == TRANSCRIPT(rows[:count])
            choice = dict(status=report["status"], matching_turns=count, jpeg_turns=report["jpeg_input_turns"])
            if report["status"] == "matched":
                assert count == len(rows) and report["requested_frame"] == rows[-1]["frame"]
            else:
                assert report["frame"] == rows[count]["frame"]
                choice["frame"] = report["frame"]
                if report["status"] == "different_action":
                    assert report["recorded"] == [rows[count]["tool"], rows[count]["params"]] != report["replayed"]
                    choice.update(recorded=report["recorded"], replayed=report["replayed"], hud=rows[count].get("hud"))
                else:
                    assert report["status"] in ("missing_delivery", "unavailable_jpeg", "unavailable_scene")
            if role == owner:
                assert count == len(rows) and report["status"] == "matched"
            totals[slot][role] = choice
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    replay = commands.add_parser("run")
    replay.add_argument("role", choices=("installed", "earlier", "new"))
    replay.add_argument("book", type=lambda p: Path(p).resolve())
    replay.add_argument("kit", type=lambda p: Path(p).resolve())
    check = commands.add_parser("audit")
    for command in (check, replay):
        command.add_argument("--records", type=Path, default=HERE)
    args = vars(parser.parse_args())
    print(json.dumps((run if args.pop("mode") == "run" else audit)(**args), indent=2))
