# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "pillow==13.0.0", "playwright==1.60.0", "ipython", "polars", "pandas", "pyarrow",
#   "grpcio", "grpcio-tools", "numpy", "pydantic>=2", "opentelemetry-api",
# ]
# ///
"""Compare Kaggle GPU practice with a fresh local play of its acknowledged inputs."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from judge_schedule import HERE, copy_sdk, digest, read, save, verify_kit
from local_judge import participant


def turns(folder):
    return [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]


def acknowledged(rows):
    programs = {}
    for before, after in zip(rows, rows[1:]):
        receipt = after["previous"]
        reply = before["reply"]
        frame = receipt.get("frame")
        if (receipt.get("ok") is not True or receipt.get("dropped") or receipt.get("error")
                or receipt.get("tool") != reply["tool"] or frame != after["frame"]
                or frame <= before["frame"] or frame % 4 or frame in programs):
            raise ValueError(f"Cannot reconstruct an acknowledged input at frame {after['frame']}")
        programs[frame] = [reply["tool"], reply["params"]]
    return programs


def pictures(rows):
    indexed = {}
    for row in rows:
        for frame, key in row["pictures"]:
            if indexed.setdefault(frame, key) != key:
                raise ValueError(f"Conflicting pictures for frame {frame}")
    return indexed


def camera_difference(gpu, local, a, b):
    from PIL import Image, ImageChops, ImageStat

    common = sorted(a.keys() & b.keys())
    if not common:
        raise ValueError("No simultaneous camera frames")
    opening = common[0]
    errors = []
    consecutive = [f for f in common if f == opening or (f - opening) % 20 == 0]
    for frame in consecutive:
        with (Image.open(gpu / "pictures" / (a[frame] + ".jpg")) as left,
              Image.open(local / "pictures" / (b[frame] + ".jpg")) as right):
            if left.size != right.size:
                raise ValueError("The recorded viewports differ")
            delta = ImageChops.difference(left.convert("RGB"), right.convert("RGB"))
            errors.append(sum(ImageStat.Stat(delta).mean) / 3)
    return dict(common_frames=len(common), gpu_only_frames=len(a.keys() - b.keys()),
                local_only_frames=len(b.keys() - a.keys()), exact_jpeg=sum(a[f] == b[f] for f in common),
                first_different_frame=next((f for f in common if a[f] != b[f]), None),
                first_common_frame=opening, opening_gpu=a[opening], opening_local=b[opening],
                opening_rgb_mae_0_to_255=errors[0], sampled_frames=len(errors),
                mean_sampled_rgb_mae_0_to_255=sum(errors) / len(errors))


def compare(gpu_dir, local_dir, original, replayed):
    gpu_rows, local_rows = turns(gpu_dir), turns(local_dir)
    a, b = acknowledged(gpu_rows), acknowledged(local_rows)
    if (original["seed"], original["game_s"], original["game"]) != (
            replayed["seed"], replayed["game_s"], replayed["game"]):
        raise ValueError("Unmatched game, seed or duration")
    wrong = [frame for frame, action in a.items() if b.get(frame) != action]
    extra = [frame for frame, action in b.items() if frame not in a and action != ["skip", {}]]
    active = [f for f, action in a.items() if action[0] != "skip"]
    clock = {side: {key: data[key] for key in ("decisions", "missed_slots", "browser", "game_s", "points")}
             for side, data in (("gpu", original), ("local", replayed))}
    for side, folder, ledger in (("gpu", gpu_dir, gpu_rows), ("local", local_dir, local_rows)):
        result = read(folder / "gateway.json")
        render = result["render_stats"]
        delays = sorted(row["relay_ms"] for row in ledger)
        clock[side].update(renderer=render["gl_renderer"], game_wall_s=render["episode_wall_s"],
                           input_timeouts=render["input_timeouts"], median_reply_ms=median(delays),
                           p95_reply_ms=delays[(95 * len(delays) + 99) // 100 - 1],
                           picture_stats=result["picture_stats"])
    return dict(game=original["game"], seed=original["seed"], hosts=clock,
                points_delta=replayed["points"] - original["points"],
                acknowledged_programs=len(a), matched_programs=len(a) - len(wrong), non_skip=len(active),
                matched_non_skip=sum(a[f] == b.get(f) for f in active), mismatched_effective_frames=wrong,
                extra_non_skip_frames=extra, extra_neutral_frames=sum(f not in a and v == ["skip", {}]
                                                                    for f, v in b.items()),
                final_gpu_reply_without_followup=gpu_rows[-1]["reply"],
                action_counts=dict(Counter(v[0] for v in a.values())),
                camera=camera_difference(gpu_dir, local_dir, pictures(gpu_rows), pictures(local_rows)))


def player_file(plans, path):
    from build import cell

    script = ("from gga.protocol import Action\nPLANS = " + repr(plans) + "\n"
              "class Agent:\n"
              "    def step(self, obs, tools):\n"
              "        actions = PLANS[obs.info['description'], obs.info['controls']]\n"
              "        tool, params = actions.get(obs.frame + 4, ('skip', {}))\n"
              "        return Action(tool, params.copy())\n")
    save(path, dict(nbformat=4, nbformat_minor=4, metadata={}, cells=[
        cell("%%writefile agent.py\n" + script),
        cell("from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer\nGGAInferenceServer().run()\n")]))


def replay(args):
    project = args.project
    sys.path[:0] = [str(project / "experiments/kaggle_ranked_vision"), str(args.runner.parent)]
    from build import SERVE, fingerprint, source
    from build_general_practice import GAMES, practice_files
    from build_panel import panel_files
    from general_practice import grade

    verify_kit(args.kit, read(args.registration))
    case = args.case
    build = read(case / "build.json")
    receipt = read(case / "private-request.json")
    gpu = read(case / "hosted/measurements.json")
    if "private_rehearsal" in gpu:
        gpu = dict(gpu, rehearsal=f"{gpu['private_rehearsal']}/{gpu['version']}",
                   ranked_sha256=gpu["ranked_notebook"], practice_notebook=gpu["rehearsal_notebook"])
    gpu_save = read(case / "hosted/gpu-save.json")
    status = json.loads((case / "hosted/status-history.jsonl").read_text().splitlines()[-1])
    filename = read(case / "private/kernel-metadata.json")["code_file"]
    private = case / "private" / filename
    returned = case / "hosted/source" / filename
    archive = case / "hosted/outputs/general-practice.tar.gz"
    numbered = f"{receipt['kernel']}/{receipt['version']}"
    if (gpu["rehearsal"] != numbered or status["kernel"] != numbered or status["status"] != "COMPLETE"
            or gpu_save["kernel"] != receipt["kernel"] or gpu_save["version"] != receipt["version"]
            or gpu_save["internet"] or gpu_save["correctly_named_colors"] != 2
            or not gpu["startup"]["practice_ready"]
            or not digest(args.ranked) == gpu["ranked_sha256"] == build["ranked_sha256"]
            or not digest(private) == build["practice_notebook"] == gpu["practice_notebook"]
            == receipt["notebook_sha256"] == gpu_save["uploaded_notebook_sha256"]
            or digest(returned) != gpu_save["returned_notebook_sha256"]
            or not digest(archive) == args.archive_sha256 == gpu["archive_sha256"]):
        raise ValueError("GPU notebook, numbered receipt, archive or ranked source differs")
    ranked = read(args.ranked)["cells"]
    before, = (i for i, c in enumerate(ranked) if SERVE in source(c))
    rehearsal = read(private)["cells"]
    if (rehearsal[:before] + rehearsal[before + 1:-1] != ranked
            or build["matched_ranked_cells"] != len(ranked)
            or [source(c) for c in read(returned)["cells"]] != [source(c) for c in rehearsal]):
        raise ValueError("The numbered rehearsal did not preserve the ranked player's cells")
    benchmarks = project.parent / "sdcp-progress/benchmarks"
    collection = project / ".state/kaggle-round-entry-20261229/one-key/cache"
    registration = benchmarks / "round-entry/gesture-roles/registration.json"
    if tuple(build["games"]) == GAMES:
        if digest(registration) != build["registration_sha256"]:
            raise ValueError("The two-game rehearsal has a different registered source")
        files = practice_files(registration, collection)
        schedule = json.loads(files["schedule.json"])
    else:
        schedule = read(case / "schedule.json")
        salt, = {g["salt"] for g in schedule.values()}
        files = panel_files(benchmarks, collection, salt)
    salt, = {g["salt"] for g in schedule.values()}
    if (build["files"] != {name: fingerprint(data) for name, data in files.items()}
            or schedule != json.loads(files["schedule.json"]) or build["games"] != list(schedule)):
        raise ValueError("Registered game programs, schedule or counters differ")
    names = list(schedule) if args.games is None else args.games
    if not names or len(names) != len(set(names)) or not set(names) <= schedule.keys():
        raise ValueError("Select distinct registered games")
    selected = {name: schedule[name] for name in names}
    seconds, = {row["seconds"] for row in selected.values()}
    with TemporaryDirectory(prefix="gga-gpu-replay-") as tmp:
        work = Path(tmp)
        fixture, original_dir = work / "fixture", work / "original"
        for key, data in files.items():
            target = fixture / key
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        copy_sdk(args.kit, fixture)
        copy_sdk(args.kit, work / "participant-sdk")
        sys.path.insert(0, str(fixture / "referee"))
        (fixture / "schedule.json").write_text(json.dumps(selected))
        with tarfile.open(archive) as tar:
            members = [m for m in tar if m.name.split("/", 1)[0] in selected]
            tar.extractall(original_dir, members=members, filter="data")
        measures, plans = {}, {}
        by_name = {g["game"]: g for g in gpu["games"]}
        for name, game in selected.items():
            folder = original_dir / name
            measured = grade(folder, fixture, name, seconds)
            if measured != read(folder / "measurement.json") or any(
                    value != by_name[name].get(key) for key, value in measured.items()):
                raise ValueError(f"{name}: regrading the original GPU frames disagrees with its receipt")
            measures[name] = measured
            brief = game["registry"]["description"], game["registry"]["controls"]
            if brief in plans:
                raise ValueError("Ambiguous replay brief")
            plans[brief] = acknowledged(turns(folder))
        args.output.mkdir(parents=True, exist_ok=False)
        notebook = args.output / "replay-control.ipynb"
        player_file(plans, notebook)
        meta = dict(rehearsal=numbered, ranked_sha256=digest(args.ranked), archive_sha256=args.archive_sha256,
                    replay_control_sha256=digest(notebook), seed_salt=salt, duration_per_game_s=seconds,
                    registered_games=names, local_platform=platform.platform(),
                    started_utc=datetime.now(timezone.utc).isoformat())
        save(args.output / "replay-plan.json", meta)
        server = args.output / "participant"
        server.mkdir()
        episodes = args.output / "episodes"
        with participant(args.runner, notebook, server, work / "participant-sdk") as port:
            subprocess.run([sys.executable, "-B", fixture / "referee/general_practice.py", str(port),
                            fixture, episodes, "--seconds", str(seconds)], check=True, cwd=fixture)
        comparisons = []
        for name in selected:
            local_dir = episodes / name
            local = grade(local_dir, fixture, name, seconds)
            if local != read(local_dir / "measurement.json"):
                raise ValueError(f"{name}: local regrade disagrees with its receipt")
            comparisons.append(compare(original_dir / name, local_dir, measures[name], local))
        report = dict(**meta, games=comparisons, finished_utc=datetime.now(timezone.utc).isoformat())
        save(args.output / "replay-agreement.json", report)
        return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ("kit", "runner", "case", "ranked", "output"):
        cli.add_argument("--" + field, type=lambda s: Path(s).resolve(), required=True)
    cli.add_argument("--project", type=lambda s: Path(s).resolve(), default=HERE.parents[1])
    cli.add_argument("--registration", type=lambda s: Path(s).resolve(), default=HERE / "judge-registration.json")
    cli.add_argument("--archive-sha256", required=True)
    cli.add_argument("--games", nargs="+")
    result = replay(cli.parse_args())
    print(json.dumps([{k: r[k] for k in ("game", "points_delta", "matched_non_skip", "non_skip")}
                      for r in result["games"]], indent=2))
