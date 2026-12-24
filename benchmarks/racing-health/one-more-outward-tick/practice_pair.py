"""Restore the frozen notebooks and check a native race with the participant that actually played it."""

from hashlib import sha256
from pathlib import Path
import os
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
sys.path.insert(0, str(HEALTH / "right-turn-clearance"))
from score import inspect_race, keys_at, parsed, steering
from observe import inspect
from pair import check_player, read

ROLES = ("release", "trial")


def prepare(root, source_archive, kit, *, study=HERE):
    pins = read(study / "release.json")
    builds = read(study / "builds.json")
    if sha256(source_archive.read_bytes()).hexdigest() != pins["source"]:
        raise ValueError("Wrong selected source package")
    inputs = read(
        HERE.parents[1] / "submission-output/public-roster/hosted-linux/inputs.json"
    )
    for name, expected in inputs["files"].items():
        if sha256((kit / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Unexpected organizer file {name}")
    root.mkdir()
    (root / "kit").symlink_to(kit, target_is_directory=True)
    for role in ROLES:
        folder = root / role
        with tarfile.open(source_archive) as package:
            package.extractall(folder, filter="data")
        if role == "trial":
            subprocess.run(
                ["patch", "-p1", "-i", study / "planner.patch"], cwd=folder, check=True
            )
        subprocess.run(
            [sys.executable, "build_submission.py", root / (role + ".ipynb")],
            cwd=folder,
            check=True,
        )
        check_player(root, role, builds[role])


def audit(folder, road, players, *, study=HERE):
    runner = HEALTH / "racing-side-clearance/courses.py"
    env = {**os.environ, "SDCP_CLEARANCE_STUDY": study.name}
    for name in ("kit", *ROLES):
        (folder / name).symlink_to(players / name, target_is_directory=True)
    for role in ROLES:
        path = folder / (role + "-audit.json")
        previous = read(path)
        subprocess.run(
            [sys.executable, runner, folder, road, "--audit", role], env=env, check=True
        )
        if read(path) != previous:
            raise ValueError(
                "Replaying the original pictures produced a different native audit"
            )


def candidate_trace(race, role):
    """Run the candidate on this camera and observe each change to the underlying planner."""
    import agent
    from unittest.mock import patch

    extend = agent.extend_corner_turn
    events = []

    def measured(directions, marks, player, obs, speed):
        result = extend(directions, marks, player, obs, speed)
        if tuple(result) != tuple(directions):
            side = "ArrowRight" if directions[0] == 2 else "ArrowLeft"
            events.append(
                dict(
                    frame=obs.frame,
                    image=sha256(obs.image).hexdigest(),
                    car=list(player),
                    side=side,
                    scroll=speed,
                    orange=[list(box) for box in marks],
                    ordinary_keys=[[side], ["ArrowDown"], ["ArrowDown"], ["ArrowDown"]],
                    changed_keys=[[side], [side], ["ArrowDown"], ["ArrowDown"]],
                )
            )
        return result

    with patch.object(agent, "extend_corner_turn", measured):
        report = inspect(race, role, replay_only=True)
    different = []
    for choice, recorded in zip(
        report["choices"], parsed(race, "turns.jsonl"), strict=True
    ):
        if choice["choice"] != [recorded["tool"], recorded["params"]]:
            different.append(recorded["frame"])
    expected = [e["frame"] for e in events] if role == "release" else []
    if different != expected:
        raise ValueError(f"Unexpected candidate replay decisions in {race.name}")
    return events


def picture_storage(races):
    """Count JPEG content stored once under two original camera paths."""
    control, trial = (
        {p.name: p for p in (races[r] / "pictures").glob("*.jpg")} for r in ROLES
    )
    common = control.keys() & trial.keys()
    if any(not control[k].samefile(trial[k]) for k in common):
        raise ValueError(
            "A matching JPEG was restored twice rather than as the native hard link"
        )
    shared_bytes = sum(control[k].stat().st_size for k in common)
    separate_bytes = sum(
        p.stat().st_size for images in (control, trial) for p in images.values()
    )
    return dict(
        release_files=len(control),
        trial_files=len(trial),
        shared_files=len(common),
        independent_jpeg_bytes=separate_bytes,
        stored_jpeg_bytes=separate_bytes - shared_bytes,
        shared_jpeg_bytes=shared_bytes,
    )


def pair(folder, road, seed, labels, *, order, expected_run, study=HERE, trace=candidate_trace):
    import agent
    from race_score import read_race_score

    builds = read(study / "builds.json")
    host = read(folder / "host.json")
    if (
        (host["os"], host["machine"], host["order"], str(host["run"]))
        != ("Linux", "x86_64", order, str(expected_run))
        or host["stage"]["notebook"] != builds["release"]["notebook"]
        or host["stage"]["verified_files"] != 102
    ):
        raise ValueError("Unexpected race host, notebook, assets or order")
    races = {r: folder / (road + "-" + r) for r in ROLES}
    rows = {
        r: inspect_race(
            folder, r, builds[r], labels, agent, read_race_score, road=road, seed=seed
        )
        for r in ROLES
    }
    if rows["release"]["layout"] != rows["trial"]["layout"]:
        raise ValueError("The runners saw different layouts")
    comp = steering(races["release"], races["trial"])
    events = {r: trace(races[r], r) for r in ROLES}
    first = comp["first_different_request"]
    aligned = False
    if first is None:
        aligned = not any(events.values()) and comp["differing_pictures"] == 0
    elif all(events[r] and events[r][0]["frame"] == first for r in ROLES):
        old, new = (events[r][0] for r in ROLES)
        changed_tick = next(i for i, (a, b) in enumerate(zip(
            old["ordinary_keys"], new["changed_keys"], strict=True)) if a != b)
        aligned = (
            old == new
            and comp["picture_at_request"] == [old["image"], new["image"]]
            and comp["matched_prior_requests"] == first // 4 - 1
            and comp["matched_prior_pictures"] >= first + 4 + changed_tick
            and keys_at(races["release"], first) == old["ordinary_keys"]
            and keys_at(races["trial"], first) == new["changed_keys"]
        )
    clocks = all(row["complete"] for row in rows.values())
    return dict(
        seed=seed,
        order=order,
        **rows,
        camera=comp,
        storage=picture_storage(races),
        events=events,
        complete=clocks,
        eligible=clocks and aligned,
    )
