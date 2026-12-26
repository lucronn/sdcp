"""Recount each first life from the organizer's original camera and control receipts."""
import argparse
import json
from io import BytesIO
from pathlib import Path
import sys
from zlib import crc32

import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from read_game import Game, game_over_reader, outcome, templates

SALTS = {"original": None, "a": "sdcp-runner-approach-a-20261226", "b": "sdcp-runner-approach-b-20261226"}
SALTS.update({"a-long": SALTS["a"], "b-long": SALTS["b"], "c-long": "sdcp-runner-approach-c-20261226"})


def duration(course):
    return 60 if course in ("a", "b") else 120


class Recording(Game):
    def verify(self, case):
        course, role = case
        seconds = duration(course)
        builds = json.loads((HERE / "builds.json").read_bytes())
        served = self.json("served.json")
        run, gateway = self.practice, self.gateway
        assert run["notebook_sha256"] == served["notebook"] == self.json("notebook/listening.json")["notebook_sha256"] == builds[role]["notebook"]
        assert run["source_sha256"] == served["agent"] == builds[role]["agent"]
        assert pl.read_parquet(BytesIO(self.files["submission.parquet"])).to_dicts() == [run["gateway_row"]]
        assert run["gateway_row"]["game_id"] == run["game"] == gateway["game_id"] == "field-a"
        assert run["practice_date"] == "2026-12-26" and run["wall_capped_s"] is None
        assert gateway["status"] == "ok" and run["raw_score"] == gateway["score"]
        salt = SALTS[course]
        assert run.get("practice_seed_salt") == salt
        assert run["seed"] == gateway["seed"] == (crc32((salt + ":field-a").encode()) if salt else 3510301554)
        assert gateway["picture_stats"]["drawn"] == 20 * seconds
        info = self.stream[0]["info"]
        protocol = json.loads((HERE.parent / "protocol.json").read_bytes())
        assert [info[k] for k in ("width", "height", "fps", "grid_frames")] == [800, 600, 20, 4]
        assert all(info[k] == protocol[k] for k in ("description", "controls"))
        assert not {"game_id", "title", "genre"}.intersection(info)
        assert all(s["info"] is None for s in self.stream[1:])
        assert list(self.controls) == list(range(4, 20 * seconds, 4))
        assert sorted(self.images) == list(range(1, 20 * seconds - 3))
        assert {Path(k).stem for k in self.files if k.startswith("pictures/")} == set(self.images.values())
        cadence = gateway["cadence_stats"]
        assert run["steps"] == gateway["steps"] == cadence["replies"] == len(self.controls)
        assert not (cadence["dropped"] or cadence["refused"] or cadence["replaced"] or gateway["action_errors"])
        clock_adjustments = []
        for prev, cur in zip(self.turns, self.turns[1:]):
            receipt = cur["previous"]
            assert receipt["ok"] and not receipt["error"] and receipt["tool"] == prev["tool"]
            assert prev["frame"] <= receipt["run_frame"] <= receipt["received_frame"] <= receipt["frame"] == cur["frame"]
            if receipt["received_frame"] != receipt["run_frame"]:
                clock_adjustments.append({"reply_to":prev["frame"], "ran":receipt["run_frame"],
                                          "counted":receipt["received_frame"], "effect":receipt["frame"]})
        result = dict(seed=run["seed"], replies=len(self.controls), delivered_frames=len(self.images),
                      due_receipts=len(self.turns)-1, max_reply_ms=max(t["relay_ms"] for t in self.turns))
        if clock_adjustments:
            result["clock_adjustments"] = clock_adjustments
        return result


def recount(root, course):
    fonts, terminal = templates(), game_over_reader()
    rows, records = {}, []
    for role in ("release", "trial"):
        game = Recording(root / f"{course}-{role}.tar.xz")
        records.append(game)
        report, _ = outcome(game, (course, role), fonts, terminal)
        over = report["first_game_over"]
        rows[role] = {k:report[k] for k in ("seed", "replies", "delivered_frames", "due_receipts", "max_reply_ms",
                                            "first_game_over", "moving_at_limit", "last_reading", "peak_readable_distance")}
        rows[role].update(groups=len(report["clearances"]), collision_sha256=game.images[over] if over else None)
        if "clock_adjustments" in report:
            rows[role]["clock_adjustments"] = report["clock_adjustments"]
    before, after = records
    different = next((f for f in before.controls if before.controls[f] != after.controls[f]), None)
    common = next((f for f in before.images if before.images[f] != after.images[f]), None)
    return {"runs": rows, "first_changed_input": different, "first_changed_picture": common,
            "common_picture_at_changed_input": (before.images[different] == after.images[different]) if different else None,
            "first_changed_controls": [g.controls[different] for g in records] if different else None}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive_directory", type=Path)
    parser.add_argument("course", choices=SALTS)
    args = parser.parse_args()
    print(json.dumps(recount(args.archive_directory, args.course), indent=2))
