"""Replay the frozen programs with the ordinary SDK and independently regrade each episode."""

from argparse import ArgumentParser
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory


def digest(path):
    with path.open("rb") as stream:
        from hashlib import file_digest
        return file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def seal(path, record):
    data = (json.dumps(record, indent=2, allow_nan=False) + "\n").encode()
    if not path.exists():
        with NamedTemporaryFile(dir=path.parent) as tmp:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
            try:
                os.link(tmp.name, path)
            except FileExistsError:
                pass
    if path.read_bytes() != data:
        raise ValueError(f"A sealed result differs: {path}")


def inputs_and_score(episode, row, intervention):
    turns = [json.loads(line) for line in (episode / "turns.jsonl").read_bytes().splitlines()]
    reads = [json.loads(line) for line in (episode / "readings.jsonl").read_bytes().splitlines()]
    grade = read(episode / "grade.json")
    gateway = read(episode / "gateway.json")
    wanted = {int(k): v for k, v in row["inputs"].items()}
    actual = {t["delivery"]["frame"]: [t["reply"]["tool"], t["reply"]["params"]]
              for t in turns if t["delivery"].get("ok") and t["reply"]["tool"] != "skip"}
    if any([t["reply"]["tool"], t["reply"]["params"]] != wanted.get(t["frame"] + 4, ["skip", {}])
           for t in turns):
        raise ValueError("The ordinary SDK callback issued an unregistered program")
    grid, stop = intervention["effect_frame"], intervention["next_hosted_parent_effect"]
    before = [r for r in reads if r["frame"] < grid]
    after = [r for r in reads if grid < r["frame"] < stop]
    states = [r for i, r in enumerate(reads) if i == 0 or reads[i-1]["state"] != r["state"]]
    if not before or not after:
        raise ValueError("Missing observations around the registered intervention")
    files = {p.name: digest(p) for p in episode.iterdir() if p.is_file() and p.name != "verified.json"}
    return dict(seed=grade["seed"], seconds=grade["seconds"], raw=grade["raw"], capped=gateway["score"],
                browser=grade["browser"], renderer=gateway["render_stats"].get("gl_renderer"),
                missed_slots=grade["missed_slots"], opening=grade["opening"], decisions=grade["decisions"],
                expected_non_skip=len(wanted), exact_effect_non_skip=sum(actual.get(k) == v for k, v in wanted.items()),
                missing_or_changed_effects=sorted(k for k, v in wanted.items() if actual.get(k) != v),
                additional_effects=sorted(k for k in actual if k not in wanted), state_before_restart=before[-1],
                first_playing_in_window=next((r for r in after if r["state"] == "playing"), None),
                peak_before_next_parent=max(r["best_value"] for r in after if r["best_value"] is not None),
                state_changes=states, files=files)


def trial(args, plan, arm, registration, folder, verify_only=False):
    from gpu_panel import environment
    from judge_schedule import copy_sdk
    from local_judge import participant
    from run_panel import fixture

    entry = registration["hosts"][arm]
    book = args.registration.parent / f"{arm}.ipynb"
    if digest(book) != entry["notebook"]:
        raise ValueError("The replay notebook differs from its frozen inputs")
    case = dict(entry["case"], participant=entry["notebook"], arm=arm)
    with TemporaryDirectory(dir=args.output) as temp:
        work = Path(temp)
        sdk, fixture_root = work / "participant-sdk", work / "fixture"
        copy_sdk(args.kit, sdk)
        fixture(sdk, fixture_root, args.gym, case["game"], plan)
        env = environment(fixture_root)
        env["PYTHONPATH"] = os.pathsep.join(map(str, (fixture_root, args.bundle)))
        if not verify_only:
            folder.mkdir()
            seal(folder / "case.json", case)
            install = work / "participant"
            install.mkdir()
            with participant(args.runner, book, install, sdk) as port:
                with (folder / "gateway.log").open("x") as log:
                    subprocess.run([sys.executable, "-B", args.bundle / "referee_adapter.py", folder, args.gym,
                                    str(port), "gym"], cwd=fixture_root, env=env, stdout=log,
                                   stderr=subprocess.STDOUT, check=True, timeout=case["seconds"] + 140)
                listener = read(install / "listening.json")
                if listener["notebook_sha256"] != entry["notebook"]:
                    raise ValueError("The responding SDK loaded a different replay")
                seal(folder / "listener.json", listener)
        elif read(folder / "case.json") != case:
            raise ValueError("The retained case differs from the registered conditions")
        result = subprocess.check_output([sys.executable, "-B", args.bundle / "referee.py", "audit", folder,
                                          args.gym], cwd=fixture_root, env=env, timeout=60)
        if json.loads(result) != read(folder / "grade.json"):
            raise ValueError("The independent score differs from the original game")
    result = inputs_and_score(folder, entry, registration["intervention"])
    seal(folder / "verified.json", result)
    return result


def run(args):
    fingerprint = digest(args.registration)
    if fingerprint != args.sha256:
        raise ValueError("The replay registration differs from the requested fingerprint")
    registered = read(args.registration)
    if digest(Path(__file__)) != registered["script"] or digest(args.runner) != registered["runner"]:
        raise ValueError("The replay runner differs from the frozen source")
    for name, expected in registered["bundle_files"].items():
        if digest(args.bundle / name) != expected:
            raise ValueError(f"Changed original judge source: {name}")
    sys.path.insert(0, str(args.bundle))
    from run_panel import verify_mounts

    plan = read(args.bundle / "registration.json")
    verify_mounts(args.bundle, args.kit, args.gym, args.jam, plan)
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "study.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rows = {}
        for arm in registered["schedule"]:
            parent = args.output / arm
            parent.mkdir(exist_ok=True)
            receipts = list(parent.glob("attempt-*/verified.json"))
            if len(receipts) > 1:
                raise ValueError("More than one completed episode for a registered arm")
            if not receipts and args.verify_only:
                raise ValueError(f"No completed episode for {arm}")
            attempt = (receipts[0].parent if receipts else
                       parent / f"attempt-{1 + max((int(p.name.split('-')[1]) for p in parent.glob('attempt-*')), default=0)}")
            grade = trial(args, plan, arm, registered, attempt, verify_only=bool(receipts))
            rows[arm] = {k: v for k, v in grade.items() if k != "files"}
            rows[arm].update(attempt=attempt.name, verified=digest(attempt / "verified.json"))
            print(arm, grade["raw"], grade["peak_before_next_parent"],
                  grade["exact_effect_non_skip"], "/", grade["expected_non_skip"], flush=True)
        seal(args.output / "comparison.json", dict(registration=fingerprint, original_run=registered["numbered"],
                                                   platform=platform.platform(), python=sys.version, arms=rows))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("registration", "bundle", "kit", "gym", "jam", "runner", "output"):
        cli.add_argument("--" + key, type=lambda s: Path(s).resolve(), required=True)
    cli.add_argument("--sha256", required=True)
    cli.add_argument("--verify-only", action="store_true")
    run(cli.parse_args())
