"""Replay a frozen navigator from original opening JPEGs and its recorded optical inputs."""
import argparse
from contextlib import contextmanager
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
LOAD_PLAYER = run_path(str(HERE.parents[2] / "replay_prefix.py"))["load_player"]


def original_image(run, frame, digest):
    names = [run / f"opening/{frame:05}.jpg", run / f"fork-{frame}.jpg"]
    names.extend(run / folder / (digest + ".jpg") for folder in ("terrain-pictures", "gap-pictures", "junction", "pictures"))
    for path in (*names, *run.glob("*.jpg"), *run.glob("opening/*.jpg")):
        if path.is_file():
            jpeg = path.read_bytes()
            if sha256(jpeg).hexdigest() == digest:
                return jpeg
    return None


def replay(book, run, kit, stop, junction=None, runtime=None, served=None, omit_partial=False,
           optical_opening=False):
    expected = json.loads((HERE.parents[1] / "identity.json").read_bytes())
    identity = sha256(book.read_bytes()).hexdigest()
    runtime = runtime or run / "notebook"
    if served is None:
        startup = json.loads((runtime / "listening.json").read_bytes())
        assert startup["notebook_sha256"] == identity
        ledger_startup = run / "notebook/listening.json"
        if ledger_startup.is_file():
            assert json.loads(ledger_startup.read_bytes())["notebook_sha256"] == identity
    else:
        assert served["notebook"] == identity and served["agent"] == expected["agent_sha256"]
    assert identity == expected["candidate"]
    assert sha256((runtime / "agent.py").read_bytes()).hexdigest() == expected["agent_sha256"]
    for cell in json.loads(book.read_bytes())["cells"]:
        command, _, source = "".join(cell["source"]).partition("\n")
        if command.startswith("%%writefile "):
            assert (runtime / command.split()[1]).read_bytes() == source.encode()
    agent = LOAD_PLAYER(book, kit, runtime)
    return replay_decisions(agent, identity, run, kit, stop, junction, omit_partial,
                            measure_images=optical_opening, optical_opening=optical_opening)


def replay_decisions(agent, identity, run, kit, stop, junction=None, omit_partial=False, measure_images=False,
                     *, optical_opening=False):
    navigator = agent.DungeonNavigator()
    info = json.loads((kit / "games.json").read_bytes())["games"]["blarglike"]
    matched = partial = 0
    digest = sha256()
    report = dict(notebook=identity, requested_frame=stop, status="end_of_ledger")
    calls = []
    jpeg_turns = jpeg_bytes = 0
    original = getattr(agent, "bank_adjacent_stairs", None)
    if junction is not None and original is not None:

        def trace_stairs(cells, at, stairs, charge, proposed):
            action = original(cells, at, stairs, charge, proposed)
            if frame == junction:
                calls.append(dict(frame=frame, player=at, stairs=stairs, charge=charge,
                                  proposed=proposed, returned=action))
            return action

        agent.bank_adjacent_stairs = trace_stairs
    with (run / "turns.jsonl").open() as log:
        for row in map(json.loads, log):
            frame = row["frame"]
            if frame != (matched + 1) * 4:
                report.update(status="missing_delivery", frame=(matched + 1) * 4)
                break
            obs = SimpleNamespace(frame=frame, elapsed_s=row["seconds"], last_action=row["previous"],
                                  info=dict(info, width=1600, height=1000, grid_frames=4, fps=20,
                                            remaining_s=600-row["seconds"]))
            jpeg_input = None
            if (frame <= 240 and not optical_opening) or frame == junction:
                path = run / (f"opening/{frame:05}.jpg" if frame <= 240 else f"fork-{frame}.jpg")
                obs.image = path.read_bytes() if path.is_file() else original_image(run, frame, row["image_sha256"])
                if obs.image is None:
                    report.update(status="unavailable_jpeg", frame=frame, image=row["image_sha256"])
                    break
                assert sha256(obs.image).hexdigest() == row["image_sha256"]
                jpeg_input = obs.image
            else:
                cells, hud = row.get("maze_tiles"), row.get("hud")
                if cells is None or hud is None:
                    if omit_partial or not has_recorded_scene(row):
                        obs.image = original_image(run, frame, row["image_sha256"])
                        if obs.image is None:
                            report.update(status="unavailable_scene", frame=frame, image=row["image_sha256"])
                            break
                        jpeg_input = obs.image
                    else:
                        cells, hud = row["maze_scene"]["cells"], row["maze_scene"]["hud"]
                        partial += 1
                if cells is not None and hud is not None:
                    obs.image = bytes.fromhex(row["image_sha256"])
                    navigator.last_image = obs.image
                    navigator.last_scene = list(cells), dict(hud)
                    navigator.readings.terrain_view = None
            if measure_images and jpeg_input is not None:
                jpeg_turns += 1
                jpeg_bytes += len(jpeg_input)
            action = navigator.step(obs)
            if (action.tool, action.params) != (row["tool"], row["params"]):
                report.update(status="different_action", frame=frame, recorded=[row["tool"], row["params"]],
                              replayed=[action.tool, action.params])
                break
            digest.update(json.dumps([frame, row["image_sha256"], action.tool, action.params],
                                     sort_keys=True, separators=(",", ":")).encode() + b"\n")
            matched += 1
            if frame == stop:
                report["status"] = "matched"
                break
    report.update(matching_turns=matched, partial_readings_used=partial, controls_sha256=digest.hexdigest(),
                  stairs_calls=calls)
    if measure_images:
        report.update(jpeg_input_turns=jpeg_turns, jpeg_input_bytes=jpeg_bytes)
    return report


def build_runtime(book, runtime, expected=None):
    if expected is None:
        expected = json.loads((HERE.parents[1] / "identity.json").read_bytes())
    assert sha256(book.read_bytes()).hexdigest() == expected["candidate"]
    cells = json.loads(book.read_bytes())["cells"]
    runtime.mkdir()
    for cell in cells:
        command, _, source = "".join(cell["source"]).partition("\n")
        if command.startswith("%%writefile "):
            name = command.split()[1]
            assert Path(name).name == name and name.endswith(".py")
            (runtime / name).write_bytes(source.encode())
    native, = [c for c in cells if c["id"] == "native-helpers"]
    subprocess.run([sys.executable, "-c", "".join(native["source"])], cwd=runtime,
                   check=True, stdout=sys.stderr)
    builds = json.loads((HERE.parents[1] / "builds.json").read_bytes())
    helpers = builds["linux"]["helpers"]
    assert sorted(p.name for p in runtime.glob("*.so")) == sorted(helpers)


def has_recorded_scene(row, *, allow_partial=True):
    if row.get("maze_tiles") is not None and row.get("hud") is not None:
        return True
    scene = row.get("maze_scene") or {}
    return allow_partial and scene.get("cells") is not None and scene.get("hud") is not None


@contextmanager
def opening_archive(path):
    if path.suffix == ".zst":
        data = subprocess.run(["zstd", "-qdc", "--", str(path.resolve(strict=True))], stdout=subprocess.PIPE, check=True).stdout
        with tarfile.open(fileobj=BytesIO(data), mode="r:") as archive:
            yield archive
    else:
        with tarfile.open(path, "r|xz") as archive:
            yield archive


@contextmanager
def archived_inputs(run, opening_images, *, extra_opening_images=(), optical_opening=False, omit_partial=False,
                    junction=None):
    with TemporaryDirectory() as folder:
        root = Path(folder)
        with tarfile.open(run, "r|xz") as game:
            for member in game:
                name = member.name
                if member.isfile() and Path(name).name == name and (name in ("turns.jsonl", "served.json") or name.endswith(".jpg")):
                    (root / name).write_bytes(game.extractfile(member).read())
        with (root / "turns.jsonl").open() as ledger:
            opening = {r["frame"]: r["image_sha256"] for r in map(json.loads, ledger)
                       if r["frame"] <= 240 and (r["frame"] == junction or not optical_opening
                           or not has_recorded_scene(r, allow_partial=not omit_partial))}
        needed = set(opening.values())
        images = {}
        for path in (opening_images, *extra_opening_images):
            with opening_archive(path) as archive:
                for member in archive:
                    digest = member.name.removesuffix(".jpg")
                    if member.isfile() and digest in needed:
                        jpeg = archive.extractfile(member).read()
                        assert sha256(jpeg).hexdigest() == digest
                        images[digest] = jpeg
        (root / "opening").mkdir()
        for frame, digest in opening.items():
            if optical_opening and digest not in images:
                continue
            (root / "opening" / f"{frame:05}.jpg").write_bytes(images[digest])
        yield root


def archived_replay(book, run, kit, stop, junction, runtime, opening_images, omit_partial=False, optical_opening=False):
    with archived_inputs(run, opening_images, optical_opening=optical_opening, omit_partial=omit_partial,
                         junction=junction) as root:
        if runtime is None:
            runtime = root / "notebook"
            build_runtime(book, runtime)
        served = json.loads((root / "served.json").read_bytes())
        return replay(book, root, kit, stop, junction, runtime, served, omit_partial, optical_opening)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("book", "run", "kit"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--stop", type=int, default=11996)
    parser.add_argument("--junction", type=int)
    parser.add_argument("--omit-partial", action="store_true",
                        help="Test the same evidence with partial readings withheld; original JPEGs remain available")
    parser.add_argument("--runtime", type=Path, help="Materialized notebook directory from the frozen player")
    parser.add_argument("--opening-images", type=Path, help="Digest-named original opening JPEG archive")
    parser.add_argument("--optical-opening", action="store_true",
                        help="Use recorded board and counter readings from the first eligible turn")
    args = vars(parser.parse_args())
    if args["run"].is_file():
        if not args["opening_images"]:
            parser.error("Archived games require --opening-images")
        result = archived_replay(**args)
    else:
        args.pop("opening_images")
        result = replay(**args)
    print(json.dumps(result, indent=2))
