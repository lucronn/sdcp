# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "pillow==13.0.0", "playwright==1.60.0", "ipython", "polars", "pandas", "pyarrow",
#   "grpcio", "grpcio-tools", "numpy", "pydantic>=2", "opentelemetry-api",
# ]
# ///
"""Play a saved GGA notebook on the registered 16-game practice schedule."""

import argparse
from contextlib import contextmanager
from datetime import date, datetime, timezone
import json
import math
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from types import ModuleType

from judge_schedule import HERE, SAMPLES, SUBSTITUTES, camera_sources, copy_sdk, digest, read, save, stage


@contextmanager
def participant(runner, notebook, directory, sdk):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GGA_", "KAGGLE_"))}
    env.update(KAGGLE_IS_COMPETITION_RERUN="1", GGA_ROOT=str(sdk), PYTHONPATH=str(sdk), PYTHONUNBUFFERED="1")
    with (directory / "server.log").open("x") as log:
        proc = subprocess.Popen([sys.executable, runner, "--serve", notebook], cwd=directory,
                                env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            listening = directory / "listening.json"
            deadline = time.monotonic() + 900
            while not listening.is_file():
                if proc.poll() is not None:
                    raise RuntimeError(f"Notebook exited {proc.returncode}. See {log.name}")
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"Notebook exceeded the 15-minute startup window. See {log.name}")
                time.sleep(0.1)
            entry = read(listening)
            if entry["pid"] != proc.pid or entry["notebook_sha256"] != digest(notebook):
                raise ValueError("The responding participant differs from the frozen notebook")
            yield entry["port"]
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def install_fixture_readers(gym):
    from gga import readers
    from gga.state import Hook, Reader, reader_js

    # The release omits the host's pause hooks. Gym v3 specifies plain controls for its games.
    pause = ModuleType("gga.readers.pause")
    pause.without_pause = lambda reader: reader
    pause.pause_input_script = lambda game: None
    sys.modules[pause.__name__] = pause
    registry = read(gym / "readers.json")
    for name in SUBSTITUTES:
        row = registry[name]
        script = reader_js(row["js"])
        if row["path"].endswith(".html"):
            script = f"<script>{script}</script>"
        hook = Hook(path=row["path"], sha256=row["sha256"], append=script)
        readers.READERS[name] = Reader(game=name, hooks=(hook,))


def aggregate(rows, scenario):
    if len(rows) != 16 or {row["game"] for row in rows} != set(SAMPLES + SUBSTITUTES):
        raise ValueError("Expected all sixteen distinct registered games")
    if any(row["group"] != ("published" if row["game"] in SAMPLES else "substitute") for row in rows):
        raise ValueError("A measured game was assigned to the wrong part of the practice schedule")
    groups = {}
    for group in ("published", "substitute"):
        selected = [g for g in rows if g["group"] == group]
        values, missing, lower_bounds = [], [], []
        for row in selected:
            name = row["game"]
            result = row["readings"].get(scenario if name == "asteroid_capitalist" else "observed")
            if result is None or result["normalized"] is None:
                missing.append(name)
                continue
            value = result["normalized"]
            if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1:
                raise ValueError(f"{name}: invalid normalized reading")
            values.append(value)
            if result["lower_bound"] and value < 1:
                lower_bounds.append((name, value))
        supported = math.fsum(values)
        upper = supported + len(missing) + math.fsum(1 - value for _, value in lower_bounds)
        groups[group] = dict(members=len(selected), measured=len(values), missing=missing,
                             lower_bounds=[name for name, _ in lower_bounds],
                             weighted_observation=supported / 16 if not missing else None,
                             practice_bounds=[supported / 16, upper / 16])
    low, high = (math.fsum(group["practice_bounds"][i] for group in groups.values()) for i in (0, 1))
    value = low if all(group["weighted_observation"] is not None for group in groups.values()) else None
    return dict(components=groups, practice_observation=value, practice_bounds=[low, high])


def episode(run, witness, schedule, seconds, notebook, source):
    from gga import scoring
    from practice_notebook import game_receipt
    from practice_references import game_reference

    name = run["game_id"]
    sample = name in SAMPLES
    if run.get("seed", schedule["seeds"][name]) != schedule["seeds"][name]:
        raise ValueError(f"{name}: gateway seed differs from the registration")
    render = run.get("render_stats", {})
    turns = []
    reader_error = getattr(witness, "reader_error", None)
    if witness is not None and (witness.folder / "turns.jsonl").is_file():
        turns = [json.loads(line) for line in (witness.folder / "turns.jsonl").read_text().splitlines()]
    accepted = sum(b["previous"].get("ok") is True and not b["previous"].get("dropped")
                   and not b["previous"].get("error") and b["previous"].get("frame") == b["frame"]
                   and b["previous"].get("tool") == a["tool"] for a, b in zip(turns, turns[1:]))
    status = run["status"]
    row = dict(game=name, group="published" if sample else "substitute", status=status, seed=run.get("seed"),
               game_seconds=render.get("game_s"), steps=run["steps"], recorded_decisions=len(turns),
               confirmed_input_receipts=accepted, possible_followups=max(0, len(turns) - 1),
               missed_slots=(max(0, math.ceil(render["game_s"] * 5) - 1 - len(turns))
                             if render.get("game_s") is not None else None),
               gateway_score=run.get("score"), refused=run.get("action_errors"), dropped=run.get("dropped"),
               agent_errors=sum("agent_error" in turn for turn in turns),
               render=render, retry=run.get("first_attempt"), agent_error=run.get("agent_error"),
               camera_reader_error=reader_error,
               scoring=schedule["registry"]["games"][name]["scoring"], readings={})
    readings = row["readings"]
    if status.startswith("skipped:") or run.get("crashed_twice"):
        empty = dict(value=None, normalized=0.0, lower_bound=False, evidence="organizer skipped or double crash")
        readings.update({key: empty for key in (("highest_single_balance", "sum_across_lives")
                                                 if name == "asteroid_capitalist" else ("observed",))})
    elif sample and turns and reader_error is None:
        receipt = game_receipt(name, seconds / 60, run, {"game_id": name, "score": run["normalized_score"]},
                               witness, notebook, source)
        refs = game_reference(receipt, schedule["registry"]["games"], scoring)
        save(witness.folder / "sample-measurement.json", dict(episode=receipt, reference=refs))
        for kind, value in refs["comparisons"].items():
            observations_missing = row["missed_slots"] or len(turns) != run["steps"]
            readings[kind] = dict(value, lower_bound=bool(value["lower_bound"] or observations_missing))
    elif not sample:
        raw, score = run.get("fixture_best"), run.get("score")
        rule = row["scoring"]
        if raw is not None and score is not None:
            expected = scoring.normalize(raw, rule["reference"], rule["direction"], scoring.floor_of(rule))
            if not math.isclose(expected, score, abs_tol=1e-9):
                raise ValueError(f"{name}: fixture counter and organizer normalization disagree")
        problems = render.get("reader_lost") or render.get("observer_failures")
        valid = score is not None and run.get("state") not in (None, "unavailable")
        readings["observed"] = dict(value=raw, normalized=score if valid else None, lower_bound=bool(problems),
                                    evidence="Game Gym v3 referee", state=run.get("state"))
    return row


def judge(args):
    schedule = read(args.registration)
    cameras = camera_sources(args.runner.parent)
    if cameras != read(args.camera_lock):
        raise ValueError("Published-game camera measurements require the registered referee sources")
    expected = args.sha256
    notebook = args.output / "participant.ipynb"
    shutil.copyfile(args.notebook, notebook)
    if digest(notebook) != expected:
        raise ValueError("The requested notebook SHA-256 differs from the input")
    with TemporaryDirectory(prefix="gga-local-judge-") as temp:
        root = Path(temp)
        gateway, sdk = root / "gateway", root / "participant-sdk"
        stage(args.kit, args.gym, gateway, schedule)
        copy_sdk(args.kit, sdk)
        start = datetime.now(timezone.utc).isoformat()
        metadata = dict(notebook_sha256=expected, registration_sha256=digest(args.registration),
                        requested_game_seconds=args.seconds, default_game_seconds=schedule["reference_seconds"],
                        started_utc=start, platform=platform.platform(), python=sys.version.split()[0],
                        organizer_commit=schedule["organizer"]["commit"], dataset=schedule["gym"]["dataset"],
                        practice_date=schedule["practice_date"], seed_salt=schedule["salt"],
                        judge_sha256=digest(Path(__file__)), practice_runner_sha256=digest(args.runner),
                        camera_source_sha256=digest(args.camera_lock),
                        camera_libraries={p.name: digest(p) for p in args.runner.parent.glob("*.so")})
        save(args.output / "run.json", metadata)
        for key in list(os.environ):
            if key.startswith(("GGA_", "KAGGLE_")) or key == "SEED_SALT":
                os.environ.pop(key)
        os.environ.update(GGA_ROOT=str(gateway), GGA_HEADLESS="1", GGA_SEED_SALT=schedule["salt"])
        if args.seconds != schedule["reference_seconds"]:
            os.environ["GGA_MINUTES"] = str(args.seconds / 60)
        sys.path[:0] = [str(gateway), str(args.runner.parent)]
        from kaggle_evaluation.gga_gateway import GGAGateway, _evaluation_order
        import practice_notebook
        import polars as pl
        install_fixture_readers(args.gym)
        stock_stop = GGAGateway._stop_and_score

        def capture_raw(game, name, result):
            stock_stop(game, name, result)
            if name in SUBSTITUTES:
                result["fixture_best"] = game.best_value

        GGAGateway._stop_and_score = staticmethod(capture_raw)

        class JudgeObservations(practice_notebook.Observations):
            def finish(self):
                try:
                    super().finish()
                except Exception as error:
                    # Failure of a practice camera referee cannot cause a replay of a healthy game.
                    self.reader_error = f"{type(error).__name__}: {error}"
                    save(self.folder / "camera-reader-error.json", dict(message=self.reader_error))

        practice_notebook.Observations = JudgeObservations
        os.chdir(args.output)
        server = args.output / "participant"
        server.mkdir()
        with (participant(args.runner, notebook, server, sdk) as port,
              practice_notebook.practice_clock(date.fromisoformat(schedule["practice_date"]))):
            witnesses = practice_notebook.run_games(port, schedule["registry"]["games"])
        details = read(args.output / "gga_run_details.json")["per_game_results"]
        ordered = _evaluation_order(schedule["registry"]["games"])
        if [r["game_id"] for r in details] != ordered:
            raise ValueError("The gateway ran a different schedule")
        written = pl.read_parquet(args.output / "submission.parquet").to_dicts()
        if len(written) != len(ordered) or {r["game_id"]: r["score"] for r in written} != {
                r["game_id"]: r["normalized_score"] for r in details}:
            raise ValueError("The gateway output differs from its recorded game results")
        source = digest(server / "agent.py")
        rows = [episode(run, witnesses.get(run["game_id"]), schedule, args.seconds, expected, source)
                for run in details]
        if camera_sources(args.runner.parent) != cameras:
            raise ValueError("Published-game camera referee changed during the run")
        report = dict(**metadata, finished_utc=datetime.now(timezone.utc).isoformat(),
                      reference_scope="4 organizer references and 12 ten-minute community bot references",
                      scope="practice", per_game=rows, scenarios={name: aggregate(rows, name)
                      for name in ("highest_single_balance", "sum_across_lives")})
        save(args.output / "judge.json", report)
        return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ("kit", "gym", "runner", "notebook", "output"):
        cli.add_argument("--" + field, type=lambda s: Path(s).resolve(), required=True)
    cli.add_argument("--registration", type=lambda s: Path(s).resolve(), default=HERE / "judge-registration.json")
    cli.add_argument("--camera-lock", type=lambda s: Path(s).resolve(), default=HERE / "judge-camera-sources.json")
    cli.add_argument("--sha256", required=True)
    cli.add_argument("--seconds", type=int, default=600)
    args = cli.parse_args()
    if not 1 <= args.seconds <= 600:
        cli.error("Use 1 to 600 game seconds")
    args.output.mkdir(parents=True, exist_ok=False)
    try:
        result = judge(args)
    except Exception as exc:
        save(args.output / "failure.json", dict(error=type(exc).__name__, message=str(exc)))
        raise
    print(json.dumps(result["scenarios"], indent=2))
