"""Replay complete practice cameras through one notebook's organizer prediction endpoint."""

from argparse import ArgumentParser
from contextlib import contextmanager
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from time import monotonic


def read(path):
    return json.loads(path.read_bytes())


def camera_turns(folder, steps, serialize):
    """Yield a turn only after its restored wire bytes match what the gateway supplied."""
    index = folder / "camera-requests.jsonl"
    if not index.is_file():
        raise ValueError(f"Camera lacks the organizer request index: {folder}")
    pictures = read(folder / "pictures.json")
    if len(pictures) != steps:
        raise ValueError("Camera length and organizer step count disagree")

    @lru_cache(maxsize=64)
    def jpeg(key):
        if not isinstance(key, str) or not re.fullmatch("[0-9a-f]{64}", key):
            raise ValueError("Invalid camera picture key")
        data = (folder / "pictures" / (key + ".jpg")).read_bytes()
        if sha256(data).hexdigest() != key:
            raise ValueError(f"Picture differs from its recorded bytes: {key}")
        return data

    tools = None
    previous = -1
    with index.open("rb") as contexts, (folder / "turns.jsonl").open("rb") as turns:
        for camera, data, recorded in zip(pictures, contexts, turns, strict=True):
            context, turn = json.loads(data), json.loads(recorded)
            frame = camera["frame"]
            if not (
                previous < frame == context["frame"] == turn["frame"]
                and camera["seconds"] == turn["seconds"]
                and camera["image"] == turn["image_sha256"]
            ):
                raise ValueError(f"Camera and turn ledger disagree at frame {frame}")
            previous = frame
            tools = context.get("tools", tools)
            if tools is None:
                raise ValueError(f"Missing organizer tool catalog at frame {frame}")
            obs = dict(
                context["fields"],
                frame=frame,
                elapsed_s=camera["seconds"],
                image=jpeg(camera["image"]),
                held=camera["held"],
                frames=[(s, jpeg(k)) for s, k in camera["recent"]],
                history=[(s, jpeg(k)) for s, k in context["history"]],
            )
            request = serialize("predict", {"observation": obs, "tools": tools})
            wire = request.SerializeToString(deterministic=True)
            if (
                len(wire) != context["wire_bytes"]
                or sha256(wire).hexdigest() != context["wire_sha256"]
            ):
                raise ValueError(f"Restored organizer request differs at frame {frame}")
            if obs["last_action"] != turn["previous"] or turn.get("agent_error"):
                raise ValueError(f"Original action receipt differs at frame {frame}")
            if camera["info"] is not None and camera["info"] != obs["info"]:
                raise ValueError(
                    f"Opening camera and organizer description differ at frame {frame}"
                )
            yield turn, context, obs, tools, request


def verified_pictures(folder, fps, serialize):
    """Index original capture ticks by the first verified request that delivered them."""
    packets = read(folder / "pictures.json")
    frames = {}
    for packet, (turn, context, obs, _, _) in zip(packets, camera_turns(folder, len(packets), serialize), strict=True):
        received = turn["frame"]
        if obs["info"]["fps"] != fps or abs(obs["elapsed_s"]*fps-received) > 1e-6:
            raise ValueError(f"Camera clock disagrees at decision {received}")
        if not packet["recent"] or packet["recent"][-1][1] != packet["image"]:
            raise ValueError(f"Current picture differs from the recent strip at decision {received}")
        for source, strip in (("history", context["history"]), ("recent", packet["recent"])):
            last = 0
            for seconds, key in strip:
                tick = round(seconds*fps)
                if abs(seconds*fps-tick)>1e-6 or not last < tick <= received:
                    raise ValueError(f"Invalid {source} picture clock at decision {received}")
                last = tick
                if tick in frames:
                    if frames[tick]["jpeg"] != key:
                        raise ValueError(f"Conflicting pictures for frame {tick}")
                else:
                    frames[tick] = dict(jpeg=key, received=received, source=source)
            if source=="recent" and last!=received:
                raise ValueError(f"Recent strip ends before decision {received}")
    return dict(sorted(frames.items()))


def episodes(root):
    practice = read(root / "practice.json")
    runs = practice.get("episodes", [practice])
    order = practice.get("game_order", [practice.get("game")])
    official = read(root / "gga_run_details.json")["per_game_results"]
    if (
        not order
        or [g["game"] for g in runs] != order
        or [g["game_id"] for g in official] != order
    ):
        raise ValueError("Native organizer and recorded game order disagree")
    for run, original in zip(runs, official, strict=True):
        name = run["game"]
        if not name or Path(name).name != name or name in (".", ".."):
            raise ValueError("Invalid episode directory")
        relative = Path("games") / name if "episodes" in practice else Path(".")
        if Path(run.get("evidence_directory", relative)) != relative:
            raise ValueError(f"Unexpected evidence directory for {name}")
        if (
            original["status"] != "ok"
            or run["steps"] != original["steps"]
            or run["agent_errors"]
            or (root / relative / "retry").exists()
        ):
            raise ValueError(f"Missing original episode history for {name}")
        yield name, root / relative, run["steps"]


@contextmanager
def participant(source, kit, book, folder):
    from kaggle_evaluation.core.relay import Client
    from kaggle_evaluation.gga_gateway import DECISION_LIMIT_S
    from practice_notebook import wait_for_server

    folder.mkdir()
    env = dict(
        os.environ,
        PYTHONPATH=str(kit),
        KAGGLE_IS_COMPETITION_RERUN="1",
        GGA_ROOT=str(kit),
    )
    with (folder / "server.log").open("xb") as log:
        process = subprocess.Popen(
            [sys.executable, source / "practice_notebook.py", "--serve", book],
            cwd=folder,
            stdout=log,
            stderr=subprocess.STDOUT,
            env=env,
        )
        try:
            port, identity = wait_for_server(process, folder)
            if identity != sha256(book.read_bytes()).hexdigest():
                raise ValueError("Notebook identity differs from the supplied file")
            client = Client("127.0.0.1", ports=[port])
            try:
                client.endpoint_deadline_seconds = DECISION_LIMIT_S
                if client.send("predict", {"ping": True}) != {"ready": True}:
                    raise RuntimeError(
                        "Notebook did not acknowledge organizer readiness"
                    )
                yield client, identity
            finally:
                client.close()
        finally:
            if process.poll() is None:
                process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def replay(root, book, output, kit, source, *, empty_program=False):
    from kaggle_evaluation.gga_gateway import _parse_action

    started = monotonic()
    output.mkdir(parents=True, exist_ok=False)
    summary = dict(
        mode="empty_program" if empty_program else "original",
        status="incomplete",
        episodes={},
        verified_requests=0,
        matching_controls=0,
        first_difference=None,
    )
    try:
        runs = list(episodes(root))
        with (
            participant(source, kit, book, output / "notebook") as (client, identity),
            (output / "comparisons.jsonl").open("x") as log,
        ):
            summary["notebook"] = identity
            for game, folder, steps in runs:
                counts = dict(
                    verified=0,
                    matching=0,
                    nonempty_program=0,
                    older_frames=0,
                    wire_bytes=0,
                )
                summary["episodes"][game] = counts
                for turn, ctx, obs, tools, req in camera_turns(
                    folder, steps, client.serialize_request
                ):
                    counts["verified"] += 1
                    counts["nonempty_program"] += bool(obs["program"])
                    counts["older_frames"] += len(obs["history"])
                    counts["wire_bytes"] += ctx["wire_bytes"]
                    summary["verified_requests"] += 1
                    if empty_program and obs["program"]:
                        req = client.serialize_request(
                            "predict",
                            {"observation": dict(obs, program=[]), "tools": tools},
                        )
                    reply = client.send("predict", req)
                    if (
                        not isinstance(reply, dict)
                        or not isinstance(reply.get("tool"), str)
                        or (reply.get("meta") or {}).get("error")
                    ):
                        raise RuntimeError(
                            f"Notebook failed at {game} frame {turn['frame']}"
                        )
                    actual = list(_parse_action(reply))
                    expected = [turn["tool"], turn["params"]]
                    matches = actual == expected
                    counts["matching"] += matches
                    summary["matching_controls"] += matches
                    entry = dict(
                        game=game,
                        frame=turn["frame"],
                        image=turn["image_sha256"],
                        request=ctx["wire_sha256"],
                        recorded=expected,
                        replay=actual,
                        matches=matches,
                    )
                    log.write(json.dumps(entry, separators=(",", ":")) + "\n")
                    if not matches and summary["first_difference"] is None:
                        summary["first_difference"] = entry
                        if not empty_program:
                            summary["status"] = "different_action"
                            return summary
        summary["status"] = "diagnostic_complete" if empty_program else "matched"
        return summary
    except BaseException as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        summary["wall_s"] = monotonic() - started
        (output / "comparison.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("recording", "notebook", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--official", required=True, type=Path)
    cli.add_argument("--practice-source", required=True, type=Path)
    cli.add_argument("--diagnose-empty-program", action="store_true")
    a = cli.parse_args()
    source, kit = a.practice_source.resolve(), a.official.resolve()
    sys.path[:0] = [str(kit), str(source)]
    result = replay(
        a.recording.resolve(),
        a.notebook.resolve(),
        a.output.resolve(),
        kit,
        source,
        empty_program=a.diagnose_empty_program,
    )
    print(
        result["status"],
        result["matching_controls"],
        "of",
        result["verified_requests"],
        flush=True,
    )
