"""Compare one competition server across game boundaries with fresh instances of the same notebook."""
from argparse import ArgumentParser
from contextlib import contextmanager
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "unfamiliar-paddle"))
from camera_replay import camera_turns, episodes, participant


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def canonical_cells(path):
    return [(c["id"], c["cell_type"], "".join(c["source"])) for c in read(path)["cells"]]


def verify_notebooks(release, returned, hosted):
    receipt = read(hosted)
    if (digest(release) != receipt["release_notebook"]
            or digest(returned) != receipt["returned_sha256"]
            or canonical_cells(release) != canonical_cells(returned)
            or receipt["source_cells"] != len(canonical_cells(returned))
            or receipt["status"] != "COMPLETE"):
        raise ValueError("The released and hosted notebook identities or source cells disagree")
    return receipt


def recording_map(mixed, pong):
    table = {key: (folder, steps) for key, folder, steps in episodes(mixed)}
    for case in ("correct", "exchanged", "handoff", "late"):
        folder = pong / (case + "-trial")
        _, camera, steps = next(episodes(folder))
        table[case] = (camera, steps)
    for name, (camera, steps) in table.items():
        expected = 299 if camera.parent == pong else 149
        if steps != expected or len(read(camera / "pictures.json")) != steps:
            raise ValueError(f"Incomplete original camera for {name}")
    return table


def play(client, recording, writer, *, expected=None):
    from kaggle_evaluation.gga_gateway import _parse_action

    folder, steps = recording
    result = {"turns": 0, "matches_fresh": 0, "matches_live": 0,
              "first_same_as_fresh": None, "first_difference": None}
    actions = []
    for i, (turn, context, _, _, message) in enumerate(camera_turns(folder, steps, client.serialize_request)):
        frame = turn["frame"]
        if frame != (i + 1) * 4:
            raise ValueError(f"Missing decision frame before {frame} in {folder.name}")
        reply = client.send("predict", message)
        if not isinstance(reply, dict) or not isinstance(reply.get("tool"), str) or (reply.get("meta") or {}).get("error"):
            raise RuntimeError(f"Unusable notebook reply at {folder.name} frame {frame}")
        action = list(_parse_action(reply))
        packet = context["wire_sha256"]
        original = [turn["tool"], turn["params"]]
        reference = action
        if expected is not None:
            key, reference = expected[i]
            if key != packet:
                raise ValueError(f"Different original request at {folder.name} frame {frame}")
        same = action == reference
        if i == 0:
            result["first_same_as_fresh"] = same
        if not same and result["first_difference"] is None:
            result["first_difference"] = {"frame": frame, "request": packet,
                                          "fresh": reference, "actual": action}
        result["turns"] += 1
        result["matches_fresh"] += same
        result["matches_live"] += action == original
        writer.write(json.dumps([frame, packet, original, action], separators=(",", ":")) + "\n")
        if expected is None:
            actions.append((packet, action))
    if result["turns"] != steps or (expected is not None and len(expected) != steps):
        raise ValueError(f"The original camera and fresh reference have unequal lengths for {folder.name}")
    return actions, result


@contextmanager
def server(source, kit, book, folder):
    with participant(source, kit, book, folder) as (client, identity):
        listener = read(folder / "listening.json")
        if listener["notebook_sha256"] != identity:
            raise ValueError("Notebook listener identity changed")
        yield client, listener
        if read(folder / "listening.json") != listener or client.send("predict", {"ping": True}) != {"ready": True}:
            raise ValueError("The original server was not ready at the end")


def run(args):
    receipt = verify_notebooks(args.release, args.returned, args.hosted)
    order = read(args.schedule)
    table = recording_map(args.mixed, args.pong)
    if len(order) != 32 or set(order) != set(table):
        raise ValueError("Expected 32 episodes covering all original recordings")
    args.output.mkdir(parents=True, exist_ok=False)
    report = {"status": "incomplete", "release_sha256": receipt["release_notebook"],
              "returned_sha256": receipt["returned_sha256"], "preceding_sha256": digest(args.preceding),
              "schedule_sha256": digest(args.schedule), "fresh": {}, "orders": {}}
    reference = {}
    root = args.output
    report_file = root / "results.json"
    try:
        for name in dict.fromkeys(order):
            with server(args.source, args.kit, args.returned, root / ("fresh-" + name)) as (client, _):
                with gzip.open(root / ("fresh-" + name + ".jsonl.gz"), "wt") as writer:
                    reference[name], counts = play(client, table[name], writer)
                    report["fresh"][name] = {k: counts[k] for k in ("turns", "matches_live")}

        for label, schedule in (("forward", order), ("reverse", order[::-1])):
            rows = []
            with server(args.source, args.kit, args.returned, root / label) as (client, listener):
                report["orders"][label] = {"one_server_pid": listener["pid"], "episodes": rows}
                for index, name in enumerate(schedule, 1):
                    with gzip.open(root / f"{label}-{index:02}.jsonl.gz", "wt") as writer:
                        _, counts = play(client, table[name], writer, expected=reference[name])
                    rows.append({"episode": index, "recording": name, **counts})
                    os.kill(listener["pid"], 0)
                    if index % 8 == 0:
                        print(label, index, "episodes", flush=True)

        with server(args.source, args.kit, args.preceding, root / "preceding") as (client, _):
            with gzip.open(root / "known-difference.jsonl.gz", "wt") as writer:
                _, control = play(client, table["exchanged"], writer, expected=reference["exchanged"])
        report["known_difference"] = control
        matched = all(r["turns"] == r["matches_fresh"] for s in report["orders"].values() for r in s["episodes"])
        report["status"] = "matched" if matched and control["first_difference"] else "failed"
    finally:
        report_file.write_text(json.dumps(report, indent=2) + "\n")
    return report["status"]


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("release", "returned", "hosted", "preceding", "source", "kit", "mixed", "pong", "output"):
        cli.add_argument(arg, type=lambda s: Path(s).resolve())
    cli.add_argument("--schedule", type=Path, default=HERE / "schedule.json")
    args = cli.parse_args()
    sys.path[:0] = [str(args.kit), str(args.source)]
    if run(args) != "matched":
        raise SystemExit("A boundary or sensitivity check failed. Inspect results.json.")
