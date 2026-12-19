"""Recheck an accepted fallback using the actual pictures, turns and player logs from two mazes."""

from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / "maze-exits"))
from maze_pixels import counters
from submission_output import audit_file


def check():
    folder = HERE / "callback"
    result = {}
    for label in ("selected", "one-error"):
        with tarfile.open(folder / (label + ".tar.xz")) as tape:

            def get(name):
                return tape.extractfile(name).read()

            served = json.loads(get("served.json"))
            practice = json.loads(get("practice.json"))
            turns = [json.loads(line) for line in get("turns.jsonl").splitlines()]
            assert [t["frame"] for t in turns] == list(range(4, 120, 4))
            assert served["notebook"] == practice["notebook_sha256"]
            assert served["agent"] == practice["source_sha256"]
            assert practice["practice_date"] == "2026-07-23"
            with TemporaryDirectory() as temp:
                output = Path(temp) / "submission.parquet"
                output.write_bytes(get(output.name))
                output.with_name("gga_run_details.json").write_bytes(
                    get("gga_run_details.json")
                )
                args = dict(registry=folder / "six-seconds.json")
                assert audit_file(output, **args)["complete"]
                audit = audit_file(
                    output, **args, participant_log=folder / (label + ".log")
                )
            (game,) = audit["games"]
            first = turns[0]
            assert (
                first["image_sha256"]
                == sha256((folder / "opening.jpg").read_bytes()).hexdigest()
            )
            at = next(t for t in turns if t["seconds"] == 3.6)
            assert (
                at["image_sha256"]
                == sha256((folder / (label + "-3.6.jpg")).read_bytes()).hexdigest()
            )
            with Image.open(folder / (label + "-3.6.jpg")) as picture:
                score_at_frame = counters(picture)["score"]
            best = json.loads(get("best.json"))
            peak = next(t for t in turns if t["frame"] == best["frame"])
            assert peak["image_sha256"] == sha256(get("best.jpg")).hexdigest()
            assert best["score"] == peak["hud"]["score"] == 1
            errors = [t["frame"] for t in turns if t.get("agent_error")]
            assert (
                len(errors)
                == practice["agent_errors"]
                == audit["participant"]["callback_errors"]
            )
            assert audit["participant"]["loaded_agents"] == 1 and game["replies"] == 29
            assert game["action_errors"] == game["refused"] == game["dropped"] == 0
            result[label] = dict(
                notebook=served["notebook"],
                opening=first["image_sha256"],
                first_action=[first["tool"], first["params"]],
                replies=game["replies"],
                gateway_action_errors=game["action_errors"],
                refused=game["refused"],
                dropped=game["dropped"],
                callback_error_frames=errors,
                clean=audit["complete"],
                score_at_3_6=score_at_frame,
                first_point_s=peak["seconds"],
            )
    good, bad = result["selected"], result["one-error"]
    assert good["clean"] and not bad["clean"] and bad["callback_error_frames"] == [4]
    assert good["first_action"] == ["press_key", {"key": "Space"}] and bad[
        "first_action"
    ] == ["skip", {}]
    assert good["score_at_3_6"] == 1 and bad["score_at_3_6"] == 0
    identity = json.loads(
        (HERE.parents[1] / "growing-trail/vacated/identity.json").read_bytes()
    )
    assert (
        good["notebook"] == identity["candidate"]
        and bad["notebook"] != good["notebook"]
    )
    return result


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
