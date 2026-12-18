"""Measure unchanged practice calls. Materialize the selected wire samples only after play."""

import argparse
import gc
import gzip
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import runpy
import sys
import tarfile
import threading
import time
from replay import module, wire


def stamp():
    return [time.perf_counter_ns(), time.thread_time_ns()]


def read(path):
    return json.loads(path.read_bytes())


def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def main(project, official, builder_path, output, games, minutes):
    os.environ.update(GGA_ROOT=str(official), GGA_GAMES=games, GGA_MINUTES=str(minutes))
    sys.path[:0] = [str(project), str(official)]
    from kaggle_evaluation import gga_gateway
    from kaggle_evaluation.core import relay
    from kaggle_evaluation.core.serialization import serialize

    selected = module("practice_tool_catalog", builder_path)
    sys.modules["practice_tool_catalog"] = selected
    gateway = gga_gateway.GGAGateway
    prepare, predict, send = (
        gateway._observation_request,
        gateway.predict,
        relay.Client._send_with_deadline,
    )
    owner = threading.get_ident()
    records, samples, collections = {}, {}, []
    current = gc_start = None

    def collection(phase, info):
        nonlocal gc_start
        if threading.get_ident() == owner:
            if phase == "start":
                gc_start = stamp()
            elif gc_start is not None:
                collections.append([info["generation"], gc_start, stamp()])
                gc_start = None

    def request(self, obs, tools):
        nonlocal current
        assert current is None and self.client.serialize_request.reuses_tool_catalog
        game, frame = obs["info"]["game_id"], obs["frame"]
        row = dict(game=game, frame=frame, seconds=obs["elapsed_s"])
        row["start"] = stamp()
        message = prepare(self, obs, tools)
        row["prepared"] = stamp()
        current = row
        select = samples.setdefault(game, {})
        elapsed = row["prepared"][0] - row["start"][0]
        entry = (elapsed, frame, obs, tools, message)
        select.setdefault("first", entry)
        if "slowest" not in select or elapsed > select["slowest"][0]:
            select["slowest"] = entry
        select["last"] = entry
        return message

    def rpc(self, message):
        if current is None or threading.get_ident() != owner:
            return send(self, message)
        assert "send" not in current
        current["send"] = stamp()
        try:
            return send(self, message)
        finally:
            current["returned"] = stamp()

    def response(self, *args, **kwargs):
        nonlocal current
        result = predict(self, *args, **kwargs)
        if current is not None:
            current["end"] = stamp()
            records.setdefault(current["game"], []).append(current)
            current = None
        return result

    program = project / "practice_notebook.py"
    sys.argv = [
        str(program),
        str(project / "runs/verified-notebooks/current.ipynb"),
        str(output),
        "--official",
        str(official),
        "--games",
        games,
        "--minutes",
        str(minutes),
        "--practice-date",
        "2026-03-11",
        "--profile-decisions",
        "--hash-frames",
        "--reuse-tool-catalog",
    ]
    gateway._observation_request, gateway.predict, relay.Client._send_with_deadline = (
        request,
        response,
        rpc,
    )
    gc.callbacks.append(collection)
    try:
        runpy.run_path(str(program), run_name="__main__")
    finally:
        gc.callbacks.remove(collection)
        (
            gateway._observation_request,
            gateway.predict,
            relay.Client._send_with_deadline,
        ) = prepare, predict, send
        output.with_suffix(".trace.json").write_text(
            json.dumps(
                dict(rows=records, collections=collections), separators=(",", ":")
            )
        )
    result = read(output / "practice.json")
    episodes = result.get("episodes", [result])
    import polars as pl

    parquet = pl.read_parquet(output / "submission.parquet").to_dicts()
    official_rows = read(output / "gga_run_details.json")["per_game_results"]
    notebook = read(output / "notebook/listening.json")["notebook_sha256"]
    agent = sha256((output / "notebook/agent.py").read_bytes()).hexdigest()
    reports = {}
    for ep in episodes:
        game = ep["game"]
        folder = output / ep["evidence_directory"]
        assert ep == read(folder / "practice.json") and ep["gateway_row"] in parquet
        assert ep["notebook_sha256"] == notebook and ep["source_sha256"] == agent
        official_row = next(r for r in official_rows if r["game_id"] == game)
        assert official_row["status"] == "ok" and official_row["steps"] == ep["steps"]
        assert (
            ep["practice_date"] == "2026-03-11"
            and ep["practice_request_builder"] == "reuse-tool-catalog"
        )
        turn_path, clock_path = (
            folder / "turns.jsonl",
            folder / "decision-timings.jsonl",
        )
        rows = []
        for turn, clock, row in zip(
            lines(turn_path), lines(clock_path), records[game], strict=True
        ):
            assert (
                turn["frame"] == row["frame"] == clock["frame"]
                and turn["seconds"] == row["seconds"] == clock["seconds"]
            )
            assert turn["relay_ms"] == clock["relay_ms"]
            entry = {
                k: turn[k]
                for k in (
                    "frame",
                    "seconds",
                    "previous",
                    "fps",
                    "grid_frames",
                    "tool",
                    "params",
                    "relay_ms",
                    "image_sha256",
                )
            }
            if turn["seconds"] <= 12:
                assert (
                    sha256(
                        (folder / "opening" / f"{turn['frame']:05d}.jpg").read_bytes()
                    ).hexdigest()
                    == turn["image_sha256"]
                )
            entry.update(
                clocks={
                    k: row[k] for k in ("start", "prepared", "send", "returned", "end")
                },
                agent_wall_ns=clock["agent_wall_ns"],
                agent_cpu_ns=clock["agent_thread_cpu_ns"],
                ok=clock["ok"],
            )
            rows.append(entry)
        assert len(rows) == ep["steps"]
        proof = {}
        for label, (_, frame, obs, tools, message) in samples[game].items():
            actual = wire(message)
            assert (
                wire(selected.stock(obs, tools)) == actual
                and wire(selected.RequestBuilder().build(obs, tools)) == actual
            )
            picture = sha256(obs["image"]).hexdigest()
            assert (
                next(r for r in rows if r["frame"] == frame)["image_sha256"] == picture
            )
            proof[label] = dict(
                frame=frame,
                image_sha256=picture,
                length=len(actual),
                wire_sha256=sha256(actual).hexdigest(),
                picture_bytes=len(obs["image"]),
                strip_bytes=sum(len(im) for _, im in obs["frames"]),
                history_bytes=sum(len(im) for _, im in obs["history"]),
                catalog_sha256=sha256(wire(serialize(tools))).hexdigest(),
            )
        fields = (
            "game",
            "game_s",
            "practice_date",
            "steps",
            "decision_grid",
            "agent_errors",
            "refused",
            "dropped",
            "wall_capped_s",
            "gateway_row",
        )
        reports[game] = dict(
            receipt={k: ep[k] for k in fields},
            turns=rows,
            samples=proof,
            sources={
                p.name: sha256(p.read_bytes()).hexdigest()
                for p in (folder / "practice.json", turn_path, clock_path)
            },
        )
    assert len(episodes) == len(records) == len(parquet) == len(official_rows)
    data = dict(
        games=reports,
        collections=collections,
        notebook=notebook,
        agent=agent,
        parquet=parquet,
        builder=sha256(builder_path.read_bytes()).hexdigest(),
        runner=sha256(program.read_bytes()).hexdigest(),
        kit={
            p.__name__: sha256(Path(p.__file__).read_bytes()).hexdigest()
            for p in (gga_gateway, relay)
        },
        sources={
            n: sha256((output / n).read_bytes()).hexdigest()
            for n in ("submission.parquet", "practice.json", "gga_run_details.json")
        },
    )
    dest = output.with_suffix(".json.gz")
    dest.write_bytes(
        gzip.compress(json.dumps(data, separators=(",", ":")).encode(), mtime=0)
    )
    # The game is finished. Keep one original message for each selected game/frame.
    with tarfile.open(output.with_suffix(".wires.tar.gz"), "w:gz") as archive:
        for game, selected_rows in samples.items():
            unique = {row[1]: row[4] for row in selected_rows.values()}
            for frame, message in sorted(unique.items()):
                raw = wire(message)
                entry = tarfile.TarInfo(f"{game}/{frame}.pb")
                entry.size = len(raw)
                archive.addfile(entry, BytesIO(raw))
    print({k: len(v["turns"]) for k, v in reports.items()}, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for name in ("project", "official", "builder", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("games")
    p.add_argument("minutes", type=float)
    a = p.parse_args()
    main(
        *(q.resolve() for q in (a.project, a.official, a.builder, a.output)),
        a.games,
        a.minutes,
    )
