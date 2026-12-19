"""Replay one frozen notebook on the actual inputs delivered to the trial."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace


def replay(runtime, official, folder, identity):
    ids = json.loads(Path(__file__).with_name("identity.json").read_bytes())
    assert (
        sha256((runtime / "agent.py").read_bytes()).hexdigest()
        == ids[identity + "_agent"]
    )
    sys.path[:0] = [str(runtime), str(official)]
    from agent import DungeonNavigator

    nav = DungeonNavigator()
    exported = (folder / "run.json.gz").exists()
    if exported:
        with gzip.open(folder / "run.json.gz") as stream:
            game = json.load(stream)
        assert game["served"] == ids["candidate"]
        raw = game["turns"]
        with gzip.open(folder / "navigator.jsonl.gz") as stream:
            inputs = list(map(json.loads, stream))
        offers = json.loads((folder / "batteries.json").read_bytes())
    else:
        assert (
            json.loads((folder / "notebook/listening.json").read_bytes())[
                "notebook_sha256"
            ]
            == ids["candidate"]
        )
        raw = list(map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines()))
        inputs = list(
            map(json.loads, (folder / "navigator.jsonl").read_bytes().splitlines())
        )
        offers = (
            list(
                map(json.loads, (folder / "batteries.jsonl").read_bytes().splitlines())
            )
            if (folder / "batteries.jsonl").exists()
            else []
        )
    changed = {e["frame"]: e for e in offers}
    examined = []
    for n, (row, trace) in enumerate(zip(raw, inputs, strict=True)):
        frame = row["frame"]
        digest = row["image_sha256"]
        assert (
            trace["frame"] == frame
            and trace["tool"] == row["tool"]
            and trace["params"] == row["params"]
        )
        read = trace["resolved"]
        if read is None:
            file = (
                folder / "pictures" / (digest + ".jpg")
                if exported
                else folder / "opening" / f"{frame:05}.jpg"
            )
            image = file.read_bytes()
            assert sha256(image).hexdigest() == digest
        else:
            nav.last_image = image = digest.encode()
            nav.last_scene = list(read["cells"]), read["hud"]
        obs = SimpleNamespace(
            frame=frame,
            info=trace["info"],
            image=image,
            elapsed_s=trace["elapsed_s"],
            last_action=row.get("previous") or {},
        )
        actual = nav.step(obs, require_match=trace["require_match"])
        if frame in changed:
            assert (changed[frame]["tool"], changed[frame]["issued"]) == (
                row["tool"],
                row["params"],
            )
            examined.append(
                dict(
                    frame=frame,
                    ordinary_fallback=changed[frame]["ordinary"],
                    trial_fallback=changed[frame]["proposed"],
                    recorded=row["params"],
                    replayed=actual.params,
                )
            )
        if (actual.tool, actual.params) != (row["tool"], row["params"]):
            return dict(
                notebook=ids[identity],
                earlier_matching=n,
                first_difference=frame,
                recorded=[row["tool"], row["params"]],
                replayed=[actual.tool, actual.params],
                offers_examined=examined,
            )
    return dict(
        notebook=ids[identity],
        matched=len(raw),
        first_difference=None,
        offers_examined=examined,
    )


if __name__ == "__main__":
    print(
        json.dumps(
            replay(*(Path(p).resolve() for p in sys.argv[1:4]), sys.argv[4]), indent=2
        )
    )
