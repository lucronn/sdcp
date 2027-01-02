"""Register and grade a matched eight-game Open Jam panel."""

import argparse
from datetime import UTC, datetime
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import shlex
import subprocess
import sys
import tarfile
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
STUDY = "experiments/kaggle_ranked_vision/owned_policy/named_opening_transfer/study.py"
ROOT = next(path for path in (HERE, *HERE.parents) if (path / STUDY).is_file())
VISION = ROOT / "experiments/kaggle_ranked_vision"
SCORING = ROOT / "experiments/kaggle_scoring"
RANKED = ROOT / ".state/kaggle-ranked-0600-20261231"
OWNED = ROOT / ".state/kaggle-owned-policy-20270101"
RELEASE = "experiments/kaggle_scoring/judge-registration.json"
REGISTRY = "data/extra_games/games_extra.json"
REFEREE = "experiments/kaggle_ranked_vision/open_jam_gameplay.py"
ZIP = "abb962f1cc91eda7dece3e9573471a4d8857b61cb60dae5f9b278f7e4c808feb"
REMOTE = "/tmp/sdcp-owned-policy-a424c16c1698"
RUNTIME = Path("/tmp/sdcp-mine-frontier-095030094ded")
ARMS = ("save-9", "save-13")
SECONDS = 30
SALT = "sdcp-owned-save9-save13-open-jam-20270102"
LANES = {
    "0-3": {"gauntlet_13c": "keyboard", "junojs": "pointer", "glitched_15": "puzzle", "super_section": "timing"},
    "4-7": {"backspace_figadore": "keyboard", "pulse": "pointer", "terraform": "puzzle", "lovely_drive": "timing"},
}
PLAYERS = {
    "save-9": ("v7-transfer", 9, "fb31ef4951e17aa24b6a48ac6ee396e5986a405c799674edbf834c4fbe8e8b4c"),
    "save-13": ("v11-measured-controls", 13, "84435b383731c5cd359bc2932fbd53fd850d644e88e48e5091e6b55b1a511e46"),
}

sys.path[:0] = [str(SCORING), str(VISION), str(ROOT), str(RANKED)]
from judge_schedule import camera_sources, digest, read, save, seed, verify_kit
from experiments.kaggle_ranked_vision.owned_policy.named_opening_transfer import study


def bind(path, expected):
    if digest(path) != expected:
        raise ValueError(f"Changed evidence: {path}")
    return path


def participant(variant, number, identity):
    case = OWNED / variant / "participant"
    build = read(case / "build.json")
    path = bind(case / "private" / build["code_file"], identity)
    receipt_path = case / "hosted/verified.json"
    receipt = read(receipt_path)
    returned = bind(case / "hosted/source" / build["code_file"], receipt["returned_notebook_sha256"])

    def cell_sources(notebook):
        return [(cell["cell_type"], "".join(cell["source"])) for cell in read(notebook)["cells"]]

    if ((receipt["version"], receipt["uploaded_notebook_sha256"], build["gpu_notebook"]) != (number, identity, identity)
            or receipt["kernel"] != "lucron/sdcp-owned-game-policy" or receipt["private"] is not True
            or receipt["internet"] is not False or cell_sources(path) != cell_sources(returned)):
        raise ValueError(f"Exact private save {number} failed enrollment")
    for name, expected in receipt["returned_weights"].items():
        if expected != build["installed"][name]:
            raise ValueError(f"Weight record differs for {name}")
        bind(case / "hosted/outputs" / name, expected)
    return path, dict(path=f"notebooks/save-{number}.ipynb", sha256=identity, installed=build["installed"],
                      kernel=receipt["kernel"], version=number, receipt=digest(receipt_path),
                      returned_source=receipt["returned_notebook_sha256"], weights=receipt["returned_weights"])


def register():
    from build_hosted_judge import runner_files

    old = read(RANKED / "open-jam-plan.json")
    archive = bind(study.DATASET_ZIP, ZIP)
    games = {name: family for lane in LANES.values() for name, family in lane.items()}
    specs = read(study.DATASET / REGISTRY)["games"]
    for game in games:
        spec = specs[game]
        if spec["published"] or spec.get("trivial") or not spec.get("scoring"):
            raise ValueError(f"Missing released score for {game}")
    prior = {
        "glitched_15": study.STATE / "kaggle-owned-declared-controls-20270101/registration.json",
        "terraform": study.STATE / "kaggle-owned-named-opening-transfer-20270101/priority-repaired/registration.json",
    }
    seeds = {name: seed(name, SALT) for name in games}
    if any(seeds[name] in (old["seeds"].get(name), read(path)["seeds"][name]) for name, path in prior.items()):
        raise ValueError("An earlier puzzle seed was reused")
    with ZipFile(archive) as release_zip:
        dataset_files = {member.filename: sha256(release_zip.read(member)).hexdigest()
                         for member in release_zip.infolist() if not member.is_dir()}
    bind(study.DATASET / REGISTRY, dataset_files[REGISTRY])
    gate_rows = [line.split() for line in study.GATES.read_text().splitlines() if line.split() and
                 line.split()[0] in set("123456")]
    if [(row[0], row[-1]) for row in gate_rows] != [(str(i), "0") for i in range(1, 7)]:
        raise ValueError("Missing retained Linux phase evidence")
    files = {
        "panel.py": Path(__file__).read_bytes(), STUDY: (ROOT / STUDY).read_bytes(), RELEASE: (ROOT / RELEASE).read_bytes(),
        REFEREE: (ROOT / REFEREE).read_bytes(), "open-jam.zip": archive.read_bytes(),
    }
    for name in ("judge_schedule.py", "local_judge.py"):
        files[f"experiments/kaggle_scoring/{name}"] = (SCORING / name).read_bytes()
    camera = OWNED / "pointer-review/live/runner"
    files.update(runner_files(camera, camera_sources(camera)))
    players = {}
    for arm, reference in PLAYERS.items():
        path, players[arm] = participant(*reference)
        files[players[arm]["path"]] = path.read_bytes()
    order = {lane: [[game, arm] for idx, game in enumerate(names) for arm in (ARMS if idx % 2 == 0 else ARMS[::-1])]
             for lane, names in LANES.items()}
    plan_path = HERE / "registration.json"
    registered = read(plan_path)["registered_utc"] if plan_path.exists() else datetime.now(UTC).isoformat()
    exposure = (HERE / "lineage.json").read_bytes()
    files["lineage.json"] = exposure
    plan = dict(registered_utc=registered, dataset=old["dataset"], zip_sha256=ZIP, clock_ms=old["clock_ms"],
                games=list(games), family=games, titles={name: specs[name]["title"] for name in games},
                salt=SALT, seeds=seeds, seconds=SECONDS, decision_hz=5, order=order, players=players,
                prior_off_lineage={name: dict(registration=digest(path), seed=read(path)["seeds"][name])
                                   for name, path in prior.items()},
                previous_public_registration=digest(RANKED / "open-jam-plan.json"), phase_evidence=digest(study.GATES),
                files=dataset_files, bundle_files={name: sha256(data).hexdigest() for name, data in sorted(files.items())},
                rule="Two games per control family. Hold out titles from both actual player lineages. Fresh matched seeds, "
                     "30 second organizer clocks, alternating first arms. Record exact openings, acknowledged non-skip "
                     "inputs, raw referee readings and technical failures. A menu-only organizer zero is separately labeled. "
                     "A complete pair needs identical opening pictures and the pre-action camera prefix, complete clocks "
                     "and no delivery faults. Preserve each attempt.")
    study.seal(plan_path, plan)
    files[plan_path.name] = plan_path.read_bytes()
    bundle = HERE / "ubuntu-bundle.tar.gz"
    if not bundle.exists():
        with tarfile.open(bundle, "x:gz") as pack:
            for name, data in sorted(files.items()):
                item = tarfile.TarInfo(name)
                item.size = len(data)
                pack.addfile(item, BytesIO(data))
    with tarfile.open(bundle) as pack:
        if pack.getnames() != sorted(files) or any(pack.extractfile(name).read() != data for name, data in files.items()):
            raise ValueError("The Ubuntu bundle differs from registration")
    print(digest(plan_path), digest(bundle), seeds, flush=True)
    return plan, bundle


def prepare(identity):
    plan = read(bind(HERE / "registration.json", identity))
    for name, expected in plan["bundle_files"].items():
        bind(HERE / name, expected)
    dataset = HERE / "dataset"
    dataset.mkdir(exist_ok=True)
    with ZipFile(bind(HERE / "open-jam.zip", plan["zip_sha256"])) as release_zip:
        release_zip.extractall(dataset)
    for name, expected in plan["files"].items():
        bind(dataset / name, expected)
    linux = platform.freedesktop_os_release()
    release = read(HERE / RELEASE)
    if linux["ID"] != "ubuntu":
        raise ValueError("The comparison requires the registered Ubuntu organizer")
    verify_kit(RUNTIME / "kit", release)
    browser, = (RUNTIME / "browsers").glob("chromium_headless_shell-*/*/chrome-headless-shell")
    study.seal(HERE / "runtime.json", dict(registration=identity, os=linux["PRETTY_NAME"], platform=platform.platform(),
                sdk=release["organizer"]["commit"], python=platform.python_version(), browser_sha256=digest(browser),
                packages={name: version(name) for name in ("numpy", "pillow", "playwright", "grpcio")},
                cpu_affinity=sorted(os.sched_getaffinity(0)), renderer=os.environ["GALLIUM_DRIVER"]))


def execute(identity, lane, attempt):
    plan = read(bind(HERE / "registration.json", identity))
    runtime = read(HERE / "runtime.json")
    if runtime["registration"] != identity or sorted(os.sched_getaffinity(0)) != [int(lane[0]) + i for i in range(4)]:
        raise ValueError("The registered Ubuntu runtime or CPU lane differs")
    study.KIT, study.BROWSERS = RUNTIME / "kit", RUNTIME / "browsers"
    study.RUNNER, study.REFEREE, study.DATASET = HERE / "runner/practice_notebook.py", HERE / REFEREE, HERE / "dataset"
    players = {arm: row | {"path": str(HERE / row["path"])} for arm, row in plan["players"].items()}
    for game, arm in plan["order"][lane]:
        folder = HERE / "capture" / f"attempt-{attempt}" / game / arm
        if (folder / "receipt.json").is_file():
            continue
        if folder.exists():
            folder.rename(folder.with_name(folder.name + "-partial-" + datetime.now(UTC).strftime("%H%M%S%f")))
        try:
            study.capture(folder, plan | {"players": players}, identity, game, arm)
        except Exception as exc:
            folder.mkdir(exist_ok=True, parents=True)
            save(folder / "failure.json", dict(type=type(exc).__name__, message=str(exc)))
            print(game, arm, type(exc).__name__, str(exc), flush=True)


def launch(attempt, lanes=None):
    from experiments.kaggle_ranked_vision.owned_policy.matched_ubuntu import ubuntu_ssh

    plan, bundle = register()
    identity = digest(HERE / "registration.json")
    target = f"{REMOTE}/held-out-open-jam-{identity[:16]}"
    ssh = ubuntu_ssh()
    rsync = ["rsync", "-a", "-e", shlex.join(ssh)]
    subprocess.run([*ssh, "vps", f"mkdir -p {target}"], check=True)
    subprocess.run([*rsync, str(bundle), f"vps:{target}/"], check=True)
    base = (OWNED / "v7-transfer/linux/play-independent.sh").read_text()
    settings = base[base.index("runtime="):base.index("registration=")]
    settings += base[base.index("export PLAYWRIGHT_BROWSERS_PATH"):base.index("exec 8>")]
    lanes = lanes or plan["order"]
    tasks = "\n".join(f'taskset -c {lane} "$runtime/env/bin/python" -Bu panel.py execute {identity} {lane} {attempt} &\npid{i}=$!'
                      for i, lane in enumerate(lanes))
    waits = "\n".join(f'wait "$pid{i}" || status=$?' for i in range(len(lanes)))
    command = (f"set -euo pipefail\ncd {target}\n"
               f"tar -xzf {bundle.name}\n{settings}exec 8>{REMOTE}/ensemble-panel.lock\nflock 8\n"
               f'if [[ ! -s runtime.json ]]; then "$runtime/env/bin/python" -Bu panel.py prepare {identity}; fi\n'
               f"{tasks}\nstatus=0\n{waits}\nexit \"$status\"")
    try:
        subprocess.run([*ssh, "vps", command], check=True)
    finally:
        capture = f"{target}/./capture/attempt-{attempt}"
        for relative in (f"{target}/./runtime.json", capture):
            subprocess.run([*rsync, "-R", f"vps:{relative}", str(HERE) + "/"], check=False)


def grade():
    plan = read(HERE / "registration.json")
    identity = digest(HERE / "registration.json")
    runtime = read(HERE / "runtime.json")
    if runtime["registration"] != identity:
        raise ValueError("The captured runtime identifies a different registration")
    study.ARMS = ARMS
    pairs = []
    for game in plan["games"]:
        results, evidence = {}, {}
        for arm in ARMS:
            attempts = []
            for attempt in sorted((HERE / "capture").glob("attempt-*")):
                folder = attempt / game / arm
                if not folder.exists():
                    continue
                if (folder / "failure.json").exists():
                    attempts.append(dict(attempt=attempt.name, failure=read(folder / "failure.json")))
                    continue
                row, turns = study.grade(folder, plan, identity, game, arm)
                gateway = read(folder / "episodes" / game / "gateway.json")
                active = [(left, right) for left, right in zip(turns, turns[1:]) if left["reply"]["tool"] != "skip"
                          and right["previous"].get("ok") is True and not right["previous"].get("dropped")
                          and right["previous"].get("tool") == left["reply"]["tool"]]
                kinds = {}
                for left, right in active:
                    tool = left["reply"]["tool"]
                    kinds[tool] = kinds.get(tool, 0) + 1
                first = dict(frame=active[0][0]["frame"], time_s=active[0][0]["elapsed"],
                             tool=active[0][0]["reply"]["tool"], params=active[0][0]["reply"]["params"]) if active else None
                row.update(attempt=attempt.name, first_frame=turns[0]["frame"],
                           first_acknowledged_play=first, acknowledged_active=len(active), acknowledged_tools=kinds,
                           opening_picture=str((folder / "episodes" / game / f"frame-{turns[0]['frame']:05d}.jpg").relative_to(HERE)),
                           render=gateway["render_stats"], rejected=gateway["action_errors"], dropped=gateway["dropped"])
                evidence[arm] = turns
                attempts.append(row)
            results[arm] = attempts
        complete = None
        same_opening = same_prefix = None
        first_difference = None
        if len(evidence) == len(ARMS):
            left, right = (evidence[arm] for arm in ARMS)
            same_opening = left[0]["jpeg"] == right[0]["jpeg"] and left[0]["frame"] == right[0]["frame"]
            same_prefix = True
            for a, b in zip(left, right):
                same_prefix &= a["frame"] == b["frame"] and a["jpeg"] == b["jpeg"]
                if (a["reply"]["tool"], a["reply"]["params"]) != (b["reply"]["tool"], b["reply"]["params"]):
                    first_difference = [a["frame"], b["frame"]]
                    break
            comparable = all(rows and "problem" in rows[-1] and not rows[-1]["problem"] and not rows[-1]["missed_slots"]
                             and rows[-1]["latency_ms"] < 200 for rows in results.values())
            complete = bool(same_opening and same_prefix and comparable)
        pairs.append(dict(game=game, title=plan["titles"][game], family=plan["family"][game], seed=plan["seeds"][game],
                          same_opening=same_opening, same_camera_prefix=same_prefix, complete=complete,
                          first_action_difference=first_difference, arms=results))
    output = dict(registration=identity, runtime=runtime, pairs=pairs)
    snapshot = HERE / ("comparison-" + datetime.now(UTC).strftime("%H%M%S") + ".json")
    save(snapshot, output)
    print(snapshot, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("register", "launch", "prepare", "execute", "grade"))
    parser.add_argument("identity", nargs="?")
    parser.add_argument("lane", nargs="?", choices=LANES)
    parser.add_argument("attempt", nargs="?", type=int, default=1)
    args = parser.parse_args()
    if args.command == "register":
        register()
    elif args.command == "launch":
        launch(args.attempt)
    elif args.command == "prepare":
        prepare(args.identity)
    elif args.command == "execute":
        execute(args.identity, args.lane, args.attempt)
    else:
        grade()
