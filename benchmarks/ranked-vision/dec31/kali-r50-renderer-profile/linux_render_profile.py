"""Compare fresh Linux rendering profiles on the frozen external CPU practice pack."""

import argparse
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
import fcntl
from hashlib import file_digest
from io import BytesIO
from itertools import combinations
import json
import os
from pathlib import Path, PurePosixPath
import platform
import shlex
import shutil
from statistics import fmean
import subprocess
import sys
import tarfile


PROJECT = Path(__file__).resolve().parents[2]
PACK_CASE = PROJECT / ".state/kaggle-local-judge-20261231/practice-pack-v2"
GATES = PROJECT / ".state/loops-wire-20261228/core-3"
SECONDS = 12
MODES = {
    "default": {"LIBGL_ALWAYS_SOFTWARE": None, "GALLIUM_DRIVER": None},
    "llvmpipe": {"LIBGL_ALWAYS_SOFTWARE": "1", "GALLIUM_DRIVER": "llvmpipe"},
}
REFERENCE = "hosted-12"
REFERENCE_FILES = (
    "build.json", "private-request.json", "download/collection.json", "download/status.jsonl",
    "download/panel/scores.json", "download/pack-evidence.tar.gz",
)


def now():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return json.loads(path.read_bytes())


def write(path, record):
    with path.open("x") as stream:
        json.dump(record, stream, indent=2, allow_nan=False)
        stream.write("\n")


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def require(path, expected):
    if digest(path) != expected:
        raise ValueError(f"File differs from the freeze: {path}")


def register(study, pack_case, ubuntu):
    from compare_pack_transfer import verified_panel

    pack_plan = pack_case / "registration.json"
    plan = read(pack_plan)
    hosted = pack_case / REFERENCE
    build = read(hosted / "build.json")
    request = read(hosted / "private-request.json")
    collected = read(hosted / "download/collection.json")
    status = json.loads((hosted / "download/status.jsonl").read_text().splitlines()[-1])
    if (build["seconds"] != SECONDS or build["registration"] != digest(pack_plan)
            or request["notebook_sha256"] != build["notebook_sha256"]
            or collected["numbered"] != f"{request['kernel']}/{request['version']}"
            or status["numbered"] != collected["numbered"] or status["status"] != "COMPLETE"
            or collected["build"] != digest(hosted / "build.json")):
        raise ValueError("Kaggle's retained notebook or terminal receipt differs from the frozen pack")
    require(hosted / "download/pack-evidence.tar.gz", collected["archive"])
    require(hosted / "download/panel/scores.json", collected["scores"])
    hosted_metadata = read(hosted / "download/source/kernel-metadata.json")
    hosted_source = f"download/source/{Path(hosted_metadata['code_file']).name}"
    require(hosted / hosted_source, collected["source"])
    kaggle, _ = verified_panel(hosted / "download/panel", plan, registration=pack_plan)
    prior_amdgpu, _ = verified_panel(pack_case / "linux-12", plan, registration=pack_plan)
    if kaggle["installed_agent"] != prior_amdgpu["installed_agent"]:
        raise ValueError("The original Linux and Kaggle participants differ")
    for name, wanted in build["files"].items():
        require(pack_case / "linux-source" / name, wanted)
    browsers = {row["render"]["browser"] for run in (prior_amdgpu, kaggle) for row in run["per_game"]}
    if len(browsers) != 1:
        raise ValueError("The retained reference browsers differ")
    browser, = browsers
    tools = {"chain": ("verify_chain.py", "6"), "acceptance": ("verify_acceptance.py",),
             "retry": ("verify_retries.py",)}
    rtk = ["rtk", "proxy"] if shutil.which("rtk") else []
    phase = {name: subprocess.check_output([*rtk, sys.executable, "-B", str(GATES / args[0]), *args[1:]])
             for name, args in tools.items()}
    study.mkdir(parents=True, exist_ok=True)
    for name, data in phase.items():
        witness = study / f"phase-{name}.log"
        if witness.is_file() and witness.read_bytes() != data:
            raise ValueError(f"The verified phase evidence differs: {name}")
        witness.write_bytes(data)
    path = study / "registration.json"
    modes = {"llvmpipe": MODES["llvmpipe"]} if ubuntu else MODES
    seal = dict(registered_at_utc=read(path)["registered_at_utc"] if path.is_file() else now(),
                pack_registration=digest(pack_plan), notebook=plan["notebook_sha256"],
                installed_agent=kaggle["installed_agent"], payload=build["files"], browser=browser,
                linux_before={key: prior_amdgpu[key] for key in ("host", "python", "packages")},
                prior_linux_scores=digest(pack_case / "linux-12/scores.json"),
                kaggle_numbered=collected["numbered"],
                kaggle_fingerprints={name: digest(hosted / name) for name in (*REFERENCE_FILES, hosted_source)},
                platform="Ubuntu 24.04 x86_64" if ubuntu else "Kali x86_64",
                seconds=SECONDS, games=plan["games"], seeds=plan["seeds"],
                date=plan["date"], seed_salt=plan["seed_salt"], clock_hz=plan["clock_hz"],
                grid_frames=plan["grid_frames"], organizer=plan["organizer"]["commit"],
                order=list(modes), mode_environment=modes, launcher=digest(Path(__file__)),
                phase_evidence={name: digest(study / f"phase-{name}.log") for name in phase},
                cameras="Use the same decision grids in all arms. For pre-input error, include cameras through the "
                        "earliest acknowledged non-skip effect grid of any arm. The SDK images the grid before its input.",
                timing="Match only shared acknowledged grids with valid clocks on all arms. Treat receipt frame as effect, "
                       "received_frame as counted arrival, and run_frame as render arrival.",
                outcomes="Compare exact and absolute score errors, shared RGB error and effective input timing. "
                         "One 12-second repeat per profile permits a compatibility measurement.")
    if not path.exists():
        write(path, seal)
    if read(path) != seal:
        raise ValueError("Existing renderer registration differs from the frozen comparison")
    print(digest(path), flush=True)


@contextmanager
def lock(path, mode):
    with path.open(mode) as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def profile_run(panel, freeze, mode):
    result = read(panel / "scores.json")
    if ((result["registration"], result["notebook"], result["installed_agent"], result["game_seconds"]) !=
            (freeze["pack_registration"], freeze["notebook"], freeze["installed_agent"], freeze["seconds"])):
        raise ValueError(f"Run did not use the registered game and participant sources: {mode}")
    if {row["game"]: row["seed"] for row in result["per_game"]} != freeze["seeds"]:
        raise ValueError(f"Unexpected games or seeds: {mode}")
    for row in result["per_game"]:
        render = row["render"]
        renderer = (render.get("gl_renderer") or "").lower()
        valid_renderer = "llvmpipe" in renderer if mode != "default" else "amd" in renderer and "llvmpipe" not in renderer
        if (not valid_renderer or render.get("browser") != freeze["browser"] or render.get("webgl") != "enabled"):
            raise ValueError(f"Unexpected renderer or browser in {mode}/{row['game']}: {renderer}")
        if (row["status"] != "ok" or render.get("game_s") != freeze["seconds"] or row["action_errors"]
                or row["dropped"] or row["retry"] is not None or render.get("wall_capped_s") is not None
                or render.get("input_timeouts") or render.get("observer_failures") or render.get("reader_lost")):
            raise ValueError(f"Incomplete score or input evidence in {mode}/{row['game']}")
    return result


def play(study, runtime, pack, kit, destination, after_lock):
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise ValueError("The renderer play command uses the existing x86_64 Linux host")
    path = study / "registration.json"
    freeze = read(path)
    require(Path(__file__), freeze["launcher"])
    os_release = platform.freedesktop_os_release()
    ubuntu = freeze["platform"] == "Ubuntu 24.04 x86_64"
    modes = {"llvmpipe": MODES["llvmpipe"]} if ubuntu else MODES
    if (freeze["mode_environment"] != modes or freeze["order"] != list(modes) or freeze["seconds"] != SECONDS
            or os_release["ID"] != ("ubuntu" if ubuntu else "kali") or (ubuntu and os_release["VERSION_ID"] != "24.04")):
        raise ValueError("The requested profile or duration differs from the freeze")
    for name, wanted in freeze["payload"].items():
        require(runtime / name, wanted)
    require(runtime / "registration.json", freeze["pack_registration"])
    destination.mkdir(parents=True, exist_ok=True)
    if after_lock is not None:
        print("Waiting for", after_lock, flush=True)
    preceding = lock(after_lock, "rb") if after_lock is not None else nullcontext()
    with lock(destination / "run.lock", "ab"), preceding:
        for mode, values in modes.items():
            folder = destination / mode
            folder.mkdir(exist_ok=True)
            completed = folder / "complete"
            if completed.is_dir():
                profile_run(completed, freeze, mode)
                continue
            number = 1 + len(list(folder.glob("attempt-*")))
            attempt = folder / f"attempt-{number}"
            attempt.mkdir()
            panel = attempt / "panel"
            env = dict(os.environ)
            for key, value in values.items():
                if value is None:
                    env.pop(key, None)
                else:
                    env[key] = value
            launch = dict(renderer_study=digest(path), profile=mode, environment={k: env.get(k) for k in values},
                          started_at_utc=now(), launcher=digest(Path(__file__)),
                          distribution=os_release.get("PRETTY_NAME"))
            write(attempt / "launch.json", launch)
            print(f"Starting {mode} at {launch['started_at_utc']}", flush=True)
            args = [sys.executable, "-Bu", runtime / "practice_pack_transfer.py", runtime / "registration.json",
                    pack, kit, runtime / "runner/practice_notebook.py", runtime / "participant.ipynb",
                    panel, "--seconds", str(freeze["seconds"])]
            with (attempt / "play.log").open("x") as output:
                subprocess.run(args, env=env, stdout=output, stderr=subprocess.STDOUT, check=True)
            run = profile_run(panel, freeze, mode)
            if not ubuntu and any(run[key] != expected for key, expected in freeze["linux_before"].items()):
                raise ValueError("The new panel used a different Linux, Python or package runtime")
            write(panel / "renderer-profile.json", dict(launch, finished_at_utc=now(), scores_sha256=digest(panel / "scores.json")))
            completed.symlink_to(panel.relative_to(folder), target_is_directory=True)
            print(f"Completed {mode}", flush=True)


class ArchivePath:
    """Read only the panel evidence used by the verifier, with JPEGs held in memory."""

    def __init__(self, files, name=PurePosixPath(".")):
        self.files = files
        self.name = name

    def __truediv__(self, part):
        return ArchivePath(self.files, self.name / part)

    def __str__(self):
        return str(self.name)

    def is_file(self):
        return self.name in self.files

    def is_dir(self):
        return any(self.name in child.parents for child in self.files)

    def read_bytes(self):
        if not self.is_file():
            raise FileNotFoundError(self.name)
        return self.files[self.name]

    def open(self, mode):
        if mode != "rb":
            raise ValueError("The streamed panel is read only")
        return BytesIO(self.read_bytes())


def remote_panel(host, path, games):
    fields = ["run.json", "scores.json", "gga_run_details.json", "submission.parquet", "renderer-profile.json",
              "participant/agent.py", "participant/listening.json"]
    fields += [f"games/{game}/{name}" for game in games for name in ("turns.jsonl", "opening")]
    command = shlex.join(["tar", "-C", str(path), "-cf", "-", "--", *fields])
    args = ["ssh", "-oBatchMode=yes", "-oConnectTimeout=20", "-oServerAliveInterval=10",
            "-oServerAliveCountMax=3", "--", host, command]
    prefix = ["rtk", "proxy"] if shutil.which("rtk") else []
    files = {}
    with subprocess.Popen([*prefix, *args], stdout=subprocess.PIPE) as process:
        with tarfile.open(fileobj=process.stdout, mode="r|") as saved:
            for member in saved:
                name = PurePosixPath(member.name)
                if member.isdir():
                    continue
                if not member.isfile() or name.is_absolute() or ".." in name.parts or name in files:
                    raise ValueError(f"Unexpected streamed panel file: {name}")
                with saved.extractfile(member) as picture:
                    files[name] = picture.read()
        if process.wait() != 0:
            raise RuntimeError(f"Failed to stream the recorded panel at {path}")
    return ArchivePath(files)


def photo_errors(reference, candidate, grids, before_input):
    from PIL import Image, ImageChops, ImageStat

    (left, left_turns, _), (right, right_turns, _) = reference, candidate
    left_sha, right_sha = [{row["frame"]: row["image_sha256"] for row in turns} for turns in (left_turns, right_turns)]
    rows = []
    for grid in grids:
        identical = left_sha[grid] == right_sha[grid]
        mean = 0.0
        maximum = 0
        if not identical:
            filename = f"opening/{grid:05d}.jpg"
            with ((left / filename).open("rb") as a, (right / filename).open("rb") as b,
                  Image.open(a) as first, Image.open(b) as second):
                if first.size != second.size:
                    raise ValueError("The simultaneous camera sizes differ")
                error = ImageChops.difference(first.convert("RGB"), second.convert("RGB"))
                mean = fmean(ImageStat.Stat(error).mean)
                maximum = max(high for _, high in error.getextrema())
        rows.append(dict(frame=grid, same_jpeg=identical, rgb_mae=mean, max_channel_error=maximum))

    def summarize(entries):
        return dict(grids=len(entries), exact_jpegs=sum(row["same_jpeg"] for row in entries),
                    mean_rgb_mae=fmean(row["rgb_mae"] for row in entries) if entries else None,
                    max_channel_error=max((row["max_channel_error"] for row in entries), default=None))

    return dict(all_grids=summarize(rows), before_input=summarize([row for row in rows if row["frame"] in before_input]),
                per_grid=rows)


def input_errors(reference, candidate, clocks, grids):
    a, b = clocks
    equal = {grid for grid in grids if reference[2][grid] == candidate[2][grid]}
    active = {grid for grid in grids if reference[2][grid][0] != "skip"}
    effective = {grid for grid in equal if a[grid].effect_frame == b[grid].effect_frame}
    return dict(grids=len(grids), same_program=len(equal), same_effective_frame=len(effective),
                same_counted_arrival_frame=sum(a[grid].received_frame == b[grid].received_frame for grid in equal),
                same_render_arrival_frame=sum(a[grid].run_frame == b[grid].run_frame for grid in equal),
                reference_non_skip=len(active), same_non_skip_program=len(equal & active),
                same_non_skip_and_effective_frame=len(effective & active),
                extra_non_skip=sum(candidate[2][grid][0] != "skip" for grid in grids - active),
                mean_counted_arrival_error=fmean(abs(a[g].received_frame - b[g].received_frame) for g in equal) if equal else None,
                mean_render_arrival_error=fmean(abs(a[g].run_frame - b[g].run_frame) for g in equal) if equal else None)


def first_effect(accepted, clocks):
    grid = next((grid for grid, (tool, _) in accepted.items() if tool != "skip"), None)
    if grid is None:
        return None
    receipt = clocks.get(grid)
    return dict(effect_frame=receipt.effect_frame if receipt else grid,
                counted_arrival_frame=receipt.received_frame if receipt else None,
                render_arrival_frame=receipt.run_frame if receipt else None)


def compare(study, profiles, pack_case, host):
    from compare_hosts import delivery_clocks
    from compare_pack_transfer import readable_score, verified_panel

    registration = study / "registration.json"
    freeze = read(registration)
    pack_registration = pack_case / "registration.json"
    require(pack_registration, freeze["pack_registration"])
    hosted = pack_case / REFERENCE
    for name, wanted in freeze["kaggle_fingerprints"].items():
        require(hosted / name, wanted)
    plan = read(pack_registration)
    panels = {"kaggle": hosted / "download/panel"}
    arms = ("kaggle", *freeze["order"])
    for mode in freeze["order"]:
        path = profiles / mode / "complete"
        panels[mode] = remote_panel(host, path, freeze["games"]) if host else path
    reports, tables, launches = {}, {}, {}
    for mode, panel in panels.items():
        profile_run(panel, freeze, mode)
        if mode != "kaggle":
            launch = read(panel / "renderer-profile.json")
            if ((launch["renderer_study"], launch["profile"], launch["environment"]) !=
                    (digest(registration), mode, MODES[mode]) or launch["launcher"] != freeze["launcher"]
                    or launch["started_at_utc"] < freeze["registered_at_utc"]):
                raise ValueError(f"Missing pre-registered launch for {mode}")
            require(panel / "scores.json", launch["scores_sha256"])
            launches[mode] = launch
        reports[mode], tables[mode] = verified_panel(panel, plan, registration=pack_registration)
    games = []
    for game in freeze["games"]:
        traces = {mode: tables[mode][game][1] for mode in arms}
        reading = {mode: tables[mode][game][0] for mode in arms}
        if any(not readable_score(row, freeze["seconds"]) for row in reading.values()):
            raise ValueError(f"Unusable scoring window: {game}")
        shared = set.intersection(*({row["frame"] for row in trace[1]} for trace in traces.values()))
        first_actions = {mode: next((item["frame"] for item in trace[1] if item["tool"] != "skip"), None)
                         for mode, trace in traces.items()}
        clocks = {mode: delivery_clocks(trace) for mode, trace in traces.items()}
        first_effects = {mode: first_effect(trace[2], clocks[mode]) for mode, trace in traces.items()}
        limit = min((effect["effect_frame"] for effect in first_effects.values() if effect), default=None)
        before_input = {frame for frame in shared if limit is None or frame <= limit}
        timed = set.intersection(*(set(value) for value in clocks.values()))
        selected = list(combinations(arms, 2))
        cameras = {f"{a}_to_{b}": photo_errors(traces[a], traces[b], sorted(shared), before_input) for a, b in selected}
        inputs = {f"{a}_to_{b}": input_errors(traces[a], traces[b], (clocks[a], clocks[b]), timed) for a, b in selected}
        scores = {mode: {k: row[k] for k in ("raw", "normalized", "decisions", "state", "render")}
                  for mode, row in reading.items()}
        games.append(dict(game=game, seed=plan["seeds"][game], scores=scores, first_issued_frame=first_actions,
                          first_effect=first_effects, pre_input_through_frame=limit, cameras=cameras, inputs=inputs,
                          acknowledged={mode: len(trace[2]) for mode, trace in traces.items()}))
    aggregate = {}
    for mode in freeze["order"]:
        key = f"kaggle_to_{mode}"
        timings = [game["inputs"][key] for game in games]
        stats = {field: sum(row[field] for row in timings) for field in (
            "grids", "same_program", "same_effective_frame", "reference_non_skip", "same_non_skip_and_effective_frame",
            "same_counted_arrival_frame", "same_render_arrival_frame")}
        cameras = {}
        for group in ("all_grids", "before_input"):
            rows = [game["cameras"][key][group] for game in games if game["cameras"][key][group]["grids"]]
            count = sum(row["grids"] for row in rows)
            cameras[group] = dict(grids=count, exact_jpegs=sum(row["exact_jpegs"] for row in rows),
                                  mean_rgb_mae=sum(row["mean_rgb_mae"] * row["grids"] for row in rows)/count if count else None,
                                  max_channel_error=max((row["max_channel_error"] for row in rows), default=None))
        errors = {kind: [abs(game["scores"]["kaggle"][kind] - game["scores"][mode][kind])
                         for game in games if all(game["scores"][arm][kind] is not None for arm in arms)]
                  for kind in ("raw", "normalized")}
        aggregate[mode] = dict(cameras=cameras, input_clocks=stats,
                               score={kind: dict(games=len(vals), exact=vals.count(0), mean_error=fmean(vals) if vals else None)
                                      for kind, vals in errors.items()})
    report = dict(registration=digest(registration), kaggle_numbered=freeze["kaggle_numbered"],
                  runtime={mode: {k: run[k] for k in ("host", "python", "packages", "installed_agent")}
                           for mode, run in reports.items()}, linux_launches=launches, aggregate=aggregate, games=games)
    output = study / "comparison.json"
    if not output.is_file():
        write(output, report)
    if read(output) != report:
        raise ValueError("The existing comparison differs from this regrade")
    print(json.dumps(aggregate, indent=2), flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    for name in ("register", "play", "compare"):
        command = commands.add_parser(name)
        command.add_argument("study", type=lambda value: Path(value).resolve())
        if name != "play":
            command.add_argument("--pack-case", type=Path, default=PACK_CASE)
    commands.choices["register"].add_argument("--ubuntu-only", action="store_true",
                                                help="Freeze a separate Ubuntu llvmpipe control")
    launch = commands.choices["play"]
    for path in ("runtime", "pack", "kit", "destination"):
        launch.add_argument(path, type=lambda value: Path(value).resolve())
    launch.add_argument("--after-lock", type=Path)
    scoring = commands.choices["compare"]
    scoring.add_argument("profiles", type=Path)
    scoring.add_argument("--ssh-host", help="Stream the original JPEGs from this host without writing a local archive")
    args = cli.parse_args()
    if args.command == "register":
        register(args.study, args.pack_case, args.ubuntu_only)
    elif args.command == "play":
        play(args.study, args.runtime, args.pack, args.kit, args.destination, args.after_lock)
    else:
        compare(args.study, args.profiles, args.pack_case, args.ssh_host)


if __name__ == "__main__":
    main()
