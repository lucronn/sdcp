"""Replay the exact delayed turn, then withhold only the history on that turn."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

from common import PAIRED, read


def replay(work, kit, package, out):
    sys.path[:0] = [
        str(kit),
        str(package / ("installed" if (package / "installed").is_dir() else "source")),
    ]
    from camera_replay import camera_turns, participant, verified_pictures
    from kaggle_evaluation.gga_gateway import _parse_action
    from kaggle_evaluation.core.relay import Client

    folder = work / "games/serif/trial"
    ledger = [
        json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()
    ]
    pause = next(i for i, t in enumerate(ledger) if t["frame"] >= 12)
    after = ledger[pause + 1]["frame"]
    source = package / ("installed" if (package / "installed").is_dir() else "source")
    book = package / "sdcp-contest.ipynb"
    assert (
        sha256(book.read_bytes()).hexdigest()
        == read(PAIRED / "candidate.json")["notebook"]
    )
    restored = verified_pictures(folder, 20, Client().serialize_request)
    recent = {
        round(s * 20) for p in read(folder / "pictures.json") for s, _ in p["recent"]
    }
    carried = [
        dict(frame=t, jpeg=v["jpeg"])
        for t, v in restored.items()
        if v["received"] == after and t not in recent
    ]
    case = read(work / "games.json")["serif"]["trial"]
    overlap = []
    for rnd in case["camera"]["rounds"]:
        for cue in rnd["cues"]:
            covered = [
                p["frame"] for p in carried if cue["first"] <= p["frame"] <= cue["last"]
            ]
            if covered:
                overlap.append(
                    dict(level=rnd["level"], cue=cue, history_frames=covered)
                )
    paths = {}
    out.mkdir(exist_ok=True)
    for condition in ("as_delivered", "omit_one_history"):
        answers = []
        with participant(source, kit, book, out / condition) as (client, identity):
            assert identity == read(PAIRED / "candidate.json")["notebook"]
            assert client.send("predict", {"ping": True}) == {"ready": True}
            for turn, ctx, obs, tools, msg in camera_turns(
                folder, len(ledger), client.serialize_request
            ):
                if turn["frame"] == after and condition == "omit_one_history":
                    msg = client.serialize_request(
                        "predict",
                        {"observation": obs | {"history": []}, "tools": tools},
                    )
                result = client.send("predict", msg)
                if result.get("meta", {}).get("error"):
                    raise ValueError(f"Player raised an error on frame {turn['frame']}")
                tool, params = _parse_action(result)
                sent = sha256(msg.SerializeToString(deterministic=True)).hexdigest()
                answers.append(
                    dict(
                        frame=turn["frame"],
                        original_wire=ctx["wire_sha256"],
                        sent_wire=sent,
                        tool=tool,
                        params=params,
                    )
                )
        paths[condition] = answers
    edited = [
        r["frame"]
        for r in paths["omit_one_history"]
        if r["original_wire"] != r["sent_wire"]
    ]
    assert edited == ([after] if carried else [])
    assert all(r["original_wire"] == r["sent_wire"] for r in paths["as_delivered"])
    original = [
        dict(frame=v["frame"], tool=v["tool"], params=v["params"]) for v in ledger
    ]
    correct = all(
        {k: v[k] for k in rec} == rec
        for v, rec in zip(paths["as_delivered"], original, strict=True)
    )
    assert correct
    differences = [
        dict(
            frame=a["frame"],
            recorded=[a["tool"], a["params"]],
            without_history=[b["tool"], b["params"]],
        )
        for a, b in zip(paths["as_delivered"], paths["omit_one_history"], strict=True)
        if (a["tool"], a["params"]) != (b["tool"], b["params"])
    ]
    return dict(
        notebook=read(PAIRED / "candidate.json")["notebook"],
        diagnostic_notebook=read(work / "builds.json")["trial"]["notebook"],
        held_on=ledger[pause]["frame"],
        reply_ms=ledger[pause]["relay_ms"],
        history_carried_on=after,
        history=carried,
        flashes_in_history=overlap,
        actual_frames=len(restored),
        recent_frames=len(recent),
        changed_request_frames=edited,
        actual_turns=len(ledger),
        actual_rounds=case["rounds"],
        matches_live=correct,
        different_replies=len(differences),
        first_difference=next(iter(differences), None),
        replies=paths,
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("work", "kit", "package", "replays", "output"):
        cli.add_argument(key, type=Path)
    a = cli.parse_args()
    a.output.write_text(
        json.dumps(
            replay(
                *(
                    getattr(a, k).resolve()
                    for k in ("work", "kit", "package", "replays")
                )
            ),
            indent=2,
        )
        + "\n"
    )
