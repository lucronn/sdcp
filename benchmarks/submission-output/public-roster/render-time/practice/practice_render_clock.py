"""Optional evaluator-side frame clocks for the local practice runner."""

from collections import Counter
from contextlib import ExitStack, contextmanager
from contextvars import ContextVar
import gzip
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import perf_counter_ns
from unittest.mock import patch


def record_browser(browser, frames, stack):
    active = ContextVar("practice_frame", default=None)
    run_frame = browser._run_pictured_frame

    async def frame(*args, **kwargs):
        row = {"before": browser.episode_frame, "start_ns": perf_counter_ns(), "completed": False}
        token = active.set(row)
        try:
            value = await run_frame(*args, **kwargs)
            row["completed"] = True
            return value
        finally:
            row.update(end_ns=perf_counter_ns(), after=browser.episode_frame)
            frames.append(row)
            active.reset(token)

    def timed(method, name):
        async def call(*args, **kwargs):
            row = active.get()
            if row is None:
                return await method(*args, **kwargs)
            start = perf_counter_ns()
            try:
                return await method(*args, **kwargs)
            finally:
                row.setdefault(name, []).append([start, perf_counter_ns()])
        return call

    stack.enter_context(patch.object(browser, "_run_pictured_frame", frame))
    stack.enter_context(patch.object(browser, "_frame_eval", timed(browser._frame_eval, "tick")))
    stack.enter_context(patch.object(browser, "_shots_after", timed(browser._shots_after, "picture")))


def save_attempt(folder, game, number, rows):
    path = folder / "render-timings" / game / f"attempt-{number}.jsonl.gz"
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            with gzip.GzipFile(filename="", mode="wb", fileobj=stream, mtime=0) as packed:
                for row in rows:
                    packed.write((json.dumps(row, separators=(",", ":")) + "\n").encode())
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

    def nested_ns(name):
        return sum(end - start for r in rows for start, end in r.get(name, ()))

    return dict(attempt=number, file=str(path.relative_to(folder)), frame_calls=len(rows),
                unfinished_frame_calls=sum(not r["completed"] for r in rows),
                frame_ns=sum(r["end_ns"] - r["start_ns"] for r in rows),
                tick_ns=nested_ns("tick"), picture_wait_ns=nested_ns("picture"))


@contextmanager
def profile_games(gateway, folder):
    """Attach clocks to each game built by this gateway and preserve retries separately."""
    folder = Path(folder)
    reports = {}
    attempts = Counter()
    run = gateway._run_single_game
    create = gateway._Game

    def one_game(game_id, *args, **kwargs):
        rows = []
        attempts[game_id] += 1
        with ExitStack() as stack:
            def timed_game(*args, **kwargs):
                game = create(*args, **kwargs)
                record_browser(game._browser, rows, stack)
                return game

            stack.enter_context(patch.object(gateway, "_Game", timed_game))
            try:
                return run(game_id, *args, **kwargs)
            finally:
                reports[game_id] = save_attempt(folder, game_id, attempts[game_id], rows)

    with patch.object(gateway, "_run_single_game", one_game):
        yield reports


def callback_overlap(report, output, decisions):
    """Join two ordered clocks without adding callback time twice."""
    with (
        gzip.open(Path(output) / report["file"], "rt", encoding="utf-8") as frames,
        Path(decisions).open(encoding="utf-8") as turns,
    ):
        pictures = (json.loads(line) for line in frames)
        points = (json.loads(line)["agent_clock"] for line in turns)
        frame = next(pictures, None)
        overlap = total = count = 0
        for turn in points:
            start, end = turn["start_ns"], turn["end_ns"]
            total += end - start
            count += 1
            while frame is not None and frame["start_ns"] < end:
                overlap += max(0, min(end, frame["end_ns"]) - max(start, frame["start_ns"]))
                if frame["end_ns"] > end:
                    break
                frame = next(pictures, None)
    return dict(callbacks=count, callback_ns=total, callback_during_frames_ns=overlap)
