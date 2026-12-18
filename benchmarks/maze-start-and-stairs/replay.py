"""Feed the combined participant the original public JPEGs and receipts from three complete games."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from PIL import Image
from io import BytesIO


def replay(project, official, history, photos, output):
    sys.path[:0] = [str(project), str(official)]
    import agent

    schema = json.loads((official / "games.json").read_bytes())["games"]["blarglike"]
    ids = json.loads((project / "identity.json").read_bytes())
    assert (
        sha256((project / "agent.py").read_bytes()).hexdigest()
        == ids["candidate_agent"]
    )
    evidence = {"source": ids["candidate_agent"], "months": {}}
    for month, folder in [
        ("march", "march"),
        ("june", "june"),
        ("august", "august-trial"),
    ]:
        raw = (history / (month + "-trial.json.gz")).read_bytes()
        past = json.loads(gzip.decompress(raw))
        policy = agent.Agent()
        records = []
        for turn in past["turns"]:
            frame = turn["frame"]
            assert frame == 4 * (len(records) + 1)
            jpeg = (
                photos / folder / "pictures" / (turn["image_sha256"] + ".jpg")
            ).read_bytes()
            assert sha256(jpeg).hexdigest() == turn["image_sha256"]
            with Image.open(BytesIO(jpeg)) as im:
                width, height = im.size
            info = {name: schema[name] for name in ("description", "controls")}
            info.update(
                width=width,
                height=height,
                fps=20,
                grid_frames=turn["grid_frames"],
                remaining_s=past["receipt"]["game_s"] - turn["seconds"],
            )
            obs = SimpleNamespace(
                image=jpeg,
                elapsed_s=turn["seconds"],
                info=info,
                frame=frame,
                last_action=turn["previous"],
            )
            prior = policy.dungeon.corridor
            was_sent = bool(prior and prior.sent)
            move = policy.step(obs, ())
            record = {
                "frame": frame,
                "image": turn["image_sha256"],
                "action": [move.tool, move.params],
            }
            if frame == 4:
                record["recognized_title"] = (
                    policy.dungeon.last_scene is None
                    and policy.dungeon.last_menu_key == turn["seconds"]
                )
            if prior and prior.board[prior.end] == ">" and not was_sent and prior.sent:
                record["issued_stair_from"] = prior.frame
            records.append(record)
        assert len(records) == 599
        mismatches = sum(
            r["action"] != [old["tool"], old["params"]]
            for r, old in zip(records, past["turns"], strict=True)
        )
        print(month, len(records), "decisions,", mismatches, "differences", flush=True)
        evidence["months"][month] = {
            "archived_journal": sha256(raw).hexdigest(),
            "turns": records,
        }
    output.write_bytes(
        gzip.compress(json.dumps(evidence, separators=(",", ":")).encode(), mtime=0)
    )


if __name__ == "__main__":
    replay(*map(Path, sys.argv[1:]))
