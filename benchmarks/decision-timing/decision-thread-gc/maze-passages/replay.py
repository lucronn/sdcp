"""Replay the organizer pictures or the flower queries they elicited in a fresh player."""

import argparse
import gc
import gzip
import inspect
import json
import sys
import tracemalloc
from hashlib import sha256
from pathlib import Path
from time import thread_time_ns


def fingerprint(value):
    data = json.dumps(value, separators=(",", ":"), sort_keys=True).encode()
    return sha256(data).hexdigest()


def sdk_replay(agent, args, capture_queries):
    from gga import protocol
    from kaggle_evaluation.gga.gga_inference_server import _reconstruct_observation

    ledger = json.loads(gzip.decompress(args.ledger.read_bytes()))
    turns = ledger["games"]["blarglike"]["turns"][:128]
    assert [r["frame"] for r in turns] == list(range(4, 513, 4))
    game = json.loads(args.games.read_bytes())["games"]["blarglike"]
    catalog = protocol.tools(1600, 1000)
    player = agent.Agent()
    layouts, calls, times, controls = [], [], [], []
    if capture_queries:
        original = agent.flower_intercept_board

        def observe(blocked):
            layout = bytes(blocked).hex()
            if layout not in layouts:
                layouts.append(layout)
            level = layouts.index(layout)
            calls.append(["board", frame, level])
            walks, score = original(blocked)

            class Rows:
                def __getitem__(self, cell):
                    options = walks[cell]
                    calls.append(["walk", frame, level, cell, options])
                    return options

            def record_score(dest, flower, horizon):
                result = score(dest, flower, horizon)
                calls.append(
                    ["score", frame, level, dest, flower, horizon, result.hex()]
                )
                return result

            return Rows(), record_score

        agent.flower_intercept_board = observe
    for row in turns:
        frame = row["frame"]
        digest = row["image_sha256"]
        image = (args.capture / "pictures" / (digest + ".jpg")).read_bytes()
        assert sha256(image).hexdigest() == digest
        obs = _reconstruct_observation(
            dict(
                image=image,
                frame=frame,
                elapsed_s=row["seconds"],
                last_action=row["previous"],
                info=dict(
                    game,
                    fps=20,
                    grid_frames=4,
                    width=1600,
                    height=1000,
                    remaining_s=30 - row["seconds"],
                ),
            )
        )
        start = thread_time_ns()
        action = player.step(obs, catalog)
        times.append(thread_time_ns() - start)
        assert [action.tool, action.params] == [row["tool"], row["params"]], frame
        controls.append([frame, digest, action.tool, action.params])
    if capture_queries:
        return dict(layouts=layouts, calls=calls, actions=fingerprint(controls))
    return dict(actions=fingerprint(controls), times_ns=times, cpu_ns=sum(times))


def play(agent, layouts, calls, verify=False):
    boards = {}
    for op, _, level, *args in calls:
        if op == "board":
            boards[level] = agent.flower_intercept_board(layouts[level])
        elif op == "walk":
            cell, expected = args
            value = boards[level][0][cell]
            if verify:
                assert value == tuple(map(tuple, expected))
        else:
            assert op == "score"
            dest, flower, horizon, expected = args
            value = boards[level][1](dest, flower, horizon)
            if verify:
                assert value.hex() == expected
    return boards


def verify_rows(boards, layouts):
    from test_passages import expected

    counts, materialized, samples = [], [], []
    for level, layout in enumerate(layouts):
        walks, score = boards[level]
        eager = isinstance(walks, list)
        materialized.append(
            len(walks) if eager else sum(x is not None for x in walks.rows)
        )
        drifts = inspect.getclosurevars(score).nonlocals.get("drifts")
        for cell in range(len(layout)):
            row = (walks[cell], drifts[cell]) if eager else walks.row(cell)
            assert row == expected(layout, cell)
        open_cells = [i for i, kind in enumerate(layout) if not kind]
        # Exhaust two turns on the first pictured room. Also cover longer horizons
        # in all three rooms, including every available distance to nearby open cells.
        pairs = (
            [(p, f, 2) for p in open_cells for f in open_cells] if level == 0 else []
        )
        pairs.extend(
            (p, f, n)
            for p in open_cells[::13]
            for f in open_cells
            if abs(p % 30 - f % 30) + abs(p // 30 - f // 30) <= 4
            for n in (1, 3, 4, 5)
        )
        values = [score(p, f, n).hex() for p, f, n in pairs]
        counts.append(len(values))
        samples.append(fingerprint(values))
    return dict(
        materialized=materialized,
        cells=list(map(len, layouts)),
        extra_score_counts=counts,
        extra_score_digests=samples,
    )


def run(args):
    sys.path[:0] = [str(args.runtime.resolve()), str(args.sdk.resolve())]
    import agent

    if args.mode in ("capture", "whole"):
        result = sdk_replay(agent, args, args.mode == "capture")
    else:
        queries = json.loads(args.queries.read_bytes())
        layouts = [tuple(bytes.fromhex(layout)) for layout in queries["layouts"]]
        calls = queries["calls"]
        if args.mode == "verify":
            result = verify_rows(play(agent, layouts, calls, verify=True), layouts)
        elif args.mode == "memory":
            gc.collect()
            tracemalloc.start()
            before = tracemalloc.get_traced_memory()[0]
            boards = play(agent, layouts, calls)
            retained, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            assert len(boards) == len(layouts)
            result = dict(retained_bytes=retained - before, peak_bytes=peak - before)
        else:
            start = thread_time_ns()
            boards = play(agent, layouts, calls)
            result = dict(cpu_ns=thread_time_ns() - start)
            assert len(boards) == len(layouts)
    result["source"] = sha256(Path(agent.__file__).read_bytes()).hexdigest()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode", choices=("whole", "isolated", "capture", "memory", "verify")
    )
    for name in ("runtime", "sdk", "games", "capture", "ledger", "queries"):
        parser.add_argument(name, type=Path)
    print(json.dumps(run(parser.parse_args())))
