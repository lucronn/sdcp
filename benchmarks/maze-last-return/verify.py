"""Rebuild both notebooks and replay the candidate against seven dated game histories."""

import argparse
import json
import subprocess
import sys
import tarfile
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PREVIOUS = (
    HERE.parent / "practice-score-references/flower-retries/exit-charge/second-arrow"
)
STUDY = PREVIOUS / "spare-charge"
sys.path.insert(0, str(PREVIOUS))
from source_replay import RECORDS, REPLAY

sys.path.insert(0, str(STUDY))
from bundles import restore


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def missing_pictures(folder, last_frame):
    result = {}
    with (folder / "turns.jsonl").open() as ledger:
        for row in map(json.loads, ledger):
            frame = row["frame"]
            if frame > last_frame:
                break
            digest = row["image_sha256"]
            if (
                not REPLAY["has_recorded_scene"](row)
                and REPLAY["original_image"](folder, frame, digest) is None
            ):
                result.setdefault(digest, []).append(frame)
    return result


def fill_from_archives(folder, needed, archives):
    opening = folder / "opening"
    opening.mkdir(exist_ok=True)
    for path in archives:
        if not needed:
            return
        with REPLAY["opening_archive"](path) as archive:
            for member in archive:
                key = member.name.removesuffix(".jpg")
                if key not in needed or not member.isfile():
                    continue
                data = archive.extractfile(member).read()
                assert sha256(data).hexdigest() == key
                for frame in needed.pop(key):
                    (opening / f"{frame:05d}.jpg").write_bytes(data)


SUPPLEMENTS = [
    RECORDS / "opening-images.tar.zst",
    RECORDS / "holdout-opening-images.tar.zst",
    PREVIOUS.parent / "other-opening-images.tar.xz",
    PREVIOUS / "missing-opening-images.tar.xz",
]


@contextmanager
def observations(name, root):
    if name in ("december", "september", "october"):
        parent = (
            STUDY / "october-control.tar.xz"
            if name == "october"
            else PREVIOUS / (name + ".tar.xz")
        )
        folder = root / name
        restore(STUDY / "supply-shortage" / (name + ".tar.xz"), folder, parent)
        needed = missing_pictures(folder, 7644 if name == "december" else 11996)
        fill_from_archives(
            folder, needed, SUPPLEMENTS + [HERE / "opening-pictures.tar.xz"]
        )
        assert not needed, (name, needed)
        yield folder
        return
    archive = {
        "april": RECORDS / "april-11-priced.tar.xz",
        "june19": RECORDS / "june-19-candidate.tar.xz",
    }.get(name, PREVIOUS / (name + ".tar.xz"))
    opening = [
        RECORDS / "holdout-opening-images.tar.zst",
        PREVIOUS.parent / "other-opening-images.tar.xz",
        PREVIOUS / "missing-opening-images.tar.xz",
    ]
    with REPLAY["archived_inputs"](
        archive,
        RECORDS / "opening-images.tar.zst",
        extra_opening_images=opening,
        optical_opening=True,
    ) as folder:
        yield folder


def build(source, path):
    subprocess.run(
        [sys.executable, "build_submission.py", str(path)], cwd=source, check=True
    )


def verify(kit):
    identity = read(HERE / "identity.json")
    expected = read(HERE / "archive.json")
    assert set(expected) == {
        "december",
        "september",
        "october",
        "june",
        "later-december",
        "april",
        "june19",
    }
    package = HERE / "practice-source.tar.gz"
    assert digest(package) == identity[package.name]["sha256"]
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = root / "source"
        with tarfile.open(package) as archive:
            archive.extractall(source, filter="data")
        assert digest(source / "agent.py") == identity["agent.py"]["sha256"]
        assert (source / "tests/test_last_chase_exit.py").read_bytes() == (
            HERE / "test_last_chase_exit.py"
        ).read_bytes()
        notebook = root / "rebuilt.ipynb"
        build(source, notebook)
        checksum = digest(notebook)
        assert checksum == identity["rebuilt.ipynb"]["sha256"]
        for name in expected:
            mod = REPLAY["LOAD_PLAYER"](notebook, kit, source)
            with observations(name, root) as folder:
                junction = 7644 if name == "december" else None
                result = REPLAY["replay_decisions"](
                    mod,
                    checksum,
                    folder,
                    kit,
                    11996,
                    junction=junction,
                    optical_opening=True,
                    measure_images=True,
                )
                assert result == expected[name], (name, result)
                print(name, result["matching_turns"], result["status"])
        subprocess.run(
            ["git", "apply", "--reverse", "--unidiff-zero", str(HERE / "player.patch")],
            cwd=source,
            check=True,
        )
        build(source, notebook)
        assert digest(notebook) == identity["parent"]
        mod = REPLAY["LOAD_PLAYER"](notebook, kit, source)
        prior = read(HERE / "peak-decision.json")
        folder = root / "december"
        peak = max(
            (
                a["peak"]
                for a in read(folder / "practice.json")["maze_attempts"]
                if a["peak"]
            ),
            key=lambda p: p["score"],
        )
        frame = peak["frame"]
        assert frame == prior["score_picture"]["frame"]
        step = mod.DungeonNavigator.step
        policies = []

        def watch(navigator, obs):
            action = step(navigator, obs)
            if obs.frame == frame:
                policies.append(
                    (
                        navigator.active_charge_route,
                        navigator.use_charge_route,
                        navigator.room_memory.reserves.target,
                        navigator.room_memory.recall_target,
                        action.params.get("key"),
                    )
                )
            return action

        mod.DungeonNavigator.step = watch
        result = REPLAY["replay_decisions"](
            mod,
            identity["parent"],
            folder,
            kit,
            frame,
            junction=frame,
            optical_opening=True,
            measure_images=True,
        )
        assert result == prior["replay"] and result["stairs_calls"] == []
        assert policies == [(False, False, None, None, "ArrowDown")]
        photo = folder / peak["image"]
        assert digest(photo) == prior["score_picture"]["picture"] == peak["sha256"]
        board, hud = mod.dungeon_scene(photo.read_bytes())
        pos, stairs = board.index("@"), board.index(">")
        actual = expected["december"]["recorded"][1]["key"]
        assert (
            mod.bank_adjacent_stairs(board, pos, stairs, hud["battery"], actual)
            == expected["december"]["replayed"][1]["key"]
        )
        ground = list(board)
        ground[stairs] = "#"
        routes = mod.dungeon_routes(ground, pos)
        distance = min(
            length for tile, (length, _) in routes.items() if ground[tile] == "b"
        )
        assert (hud["score"], hud["battery"], distance, stairs - pos) == (
            1260,
            2,
            3,
            -1,
        )
        print(
            "The original peak photo shows two charge, an adjacent exit and a battery three moves away."
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sdk",
        type=Path,
        required=True,
        help="Organizer SDK directory containing games.json and gga/",
    )
    verify(parser.parse_args().sdk.resolve())
