"""Reproduce the fresh games with the frozen notebooks and their original optical inputs."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PAIRS = run_path(str(HERE / "pairs.py"))
REPLAY = run_path(str(HERE.parent.parent / "qualification/partial-readings/replay.py"))
ROLES = ("parent", "candidate")
REQUIRED = HERE / "opening-required.tar.xz"
EXTRA = HERE / "opening-baseline-extra.tar.xz"


def pack(work):
    pictures = {}
    required = set()
    for board in PAIRS["BOARDS"]:
        for role in ROLES:
            raw = work / f"{board}-{role}"
            with (raw / "turns.jsonl").open() as turns:
                rows = [r for r in map(json.loads, turns) if r["frame"] <= 240]
            assert [r["frame"] for r in rows] == list(range(4, 241, 4))
            for row in rows:
                jpeg = (raw / "opening" / f"{row['frame']:05}.jpg").read_bytes()
                digest = sha256(jpeg).hexdigest()
                assert digest == row["image_sha256"] and len(jpeg) == row["image_bytes"]
                pictures[digest] = jpeg
                if not REPLAY["has_recorded_scene"](row):
                    required.add(digest)
    for path, digests in ((REQUIRED, required), (EXTRA, pictures.keys() - required)):
        with tarfile.open(path, "w:xz", preset=3) as archive:
            for digest in sorted(digests):
                data = pictures[digest]
                member = tarfile.TarInfo(digest + ".jpg")
                member.size = len(data)
                archive.addfile(member, BytesIO(data))


def inputs(board, role, optical):
    return REPLAY["archived_inputs"](
        HERE / f"{board}-{role}.tar.xz", REQUIRED,
        extra_opening_images=() if optical else (EXTRA,), optical_opening=optical)


def shared_turn(board):
    card = json.loads((HERE / f"{board}.json").read_bytes())
    fork = card["comparison"]["first_changed_reply_on_shared_picture"]
    if fork and fork["frame"] == (card["comparison"]["identical_prefix"] + 1) * 4:
        return fork
    return None


def withhold_first_board(run):
    ledger = run / "turns.jsonl"
    with ledger.open() as recorded:
        rows = list(map(json.loads, recorded))
    changed = next(row for row in rows if REPLAY["has_recorded_scene"](row))
    for name in ("maze_scene", "maze_tiles", "hud"):
        changed.pop(name, None)
    for path in run.rglob("*.jpg"):
        if sha256(path.read_bytes()).hexdigest() == changed["image_sha256"]:
            path.unlink()
    with ledger.open("w") as edited:
        for row in rows:
            edited.write(json.dumps(row, separators=(",", ":")) + "\n")
    return changed["frame"]


def transcript(rows):
    digest = sha256()
    for row in rows:
        entry = [row["frame"], row["image_sha256"], row["tool"], row["params"]]
        digest.update(json.dumps(entry, sort_keys=True, separators=(",", ":")).encode() + b"\n")
    return digest.hexdigest()


def bypass_on_recording(agent, rows):
    """Observe overridden proposals while the navigator follows the underlying rule."""
    changes = []
    current = None
    original = agent.bank_adjacent_stairs

    class ObservedNavigator(agent.DungeonNavigator):
        def step(self, observation, **kwargs):
            nonlocal current
            current = observation.frame
            return super().step(observation, **kwargs)

    def bypass(cells, player, stairs, charge, proposed):
        vote = original(cells, player, stairs, charge, proposed)
        row = rows[current]
        if vote != proposed and row["tool"] == "press_key" and row["params"].get("key") == proposed:
            changes.append(dict(frame=current, proposed=proposed, stairs=vote, charge=charge,
                                hud=row.get("hud"), image_sha256=row["image_sha256"]))
        return proposed

    agent.DungeonNavigator = ObservedNavigator
    agent.bank_adjacent_stairs = bypass
    return changes


def native(role, book, kit):
    ids = PAIRS["identities"]()
    expected = dict(candidate=ids[role], agent_sha256=ids[f"{role}_agent"])
    results = {}
    with TemporaryDirectory() as temp:
        runtime = Path(temp) / "notebook"
        REPLAY["build_runtime"](book, runtime, expected=expected)
        assert sha256((runtime / "agent.py").read_bytes()).hexdigest() == expected["agent_sha256"]
        for board in PAIRS["BOARDS"]:
            result = {}
            for label, optical in (("baseline", False), ("optical", True)):
                with inputs(board, role, optical) as run:
                    served = json.loads((run / "served.json").read_bytes())
                    assert (served["notebook"], served["agent"]) == (ids[role], ids[f"{role}_agent"])
                    agent = REPLAY["LOAD_PLAYER"](book, kit, runtime)
                    result[label] = REPLAY["replay_decisions"](
                        agent, ids[role], run, kit, 11996, measure_images=True, optical_opening=optical)
                    if optical:
                        missing = withhold_first_board(run)
                        agent = REPLAY["LOAD_PLAYER"](book, kit, runtime)
                        result["missing_first_board"] = REPLAY["replay_decisions"](
                            agent, ids[role], run, kit, missing, optical_opening=True)
            fork = shared_turn(board)
            if fork:
                frame = fork["frame"]
                second = PAIRS["SHARED"]["roles"](board)[-1]
                with inputs(board, second, True) as run:
                    assert sha256((run / f"fork-{frame}.jpg").read_bytes()).hexdigest() == fork["jpeg_sha256"]
                    agent = REPLAY["LOAD_PLAYER"](book, kit, runtime)
                    result["shared_screen"] = REPLAY["replay_decisions"](
                        agent, ids[role], run, kit, frame, junction=frame, optical_opening=True)
            if role == "candidate":
                with inputs(board, "parent", True) as run:
                    agent = REPLAY["LOAD_PLAYER"](book, kit, runtime)
                    with (run / "turns.jsonl").open() as log:
                        rows = {r["frame"]: r for r in map(json.loads, log)}
                    changes = bypass_on_recording(agent, rows)
                    bypass = REPLAY["replay_decisions"](
                        agent, ids[role], run, kit, 11996, optical_opening=True)
                    bypass["different_proposals_on_matched_turns"] = [
                        event for event in changes if event["frame"] <= 4 * bypass["matching_turns"]]
                    result["without_stair_override_on_installed"] = bypass
            results[board] = result
    return results


def audit():
    ids = PAIRS["identities"]()
    linux = json.loads((HERE / "linux-replay.json").read_bytes())
    assert linux["host"] == "Linux" and set(linux["roles"]) == set(ROLES)
    result = {}
    required, all_openings = set(), set()
    for role in ROLES:
        saved = (HERE / f"replay-{role}.json").read_bytes()
        receipt = linux["roles"][role]
        assert receipt["exit"] == 0 and receipt["notebook"] == ids[role]
        assert receipt["results_sha256"] == sha256(saved).hexdigest()
        reports = json.loads(saved)
        for board in PAIRS["BOARDS"]:
            slot = f"{board}-{role}"
            card = result[slot] = {}
            with tarfile.open(HERE / f"{slot}.tar.xz") as archive:
                rows = list(map(json.loads, archive.extractfile("turns.jsonl")))
                served = json.load(archive.extractfile("served.json"))
            assert (served["notebook"], served["agent"]) == (ids[role], ids[f"{role}_agent"])
            card["live_jpeg_bytes"] = sum(r["image_bytes"] for r in rows)
            opening = [r for r in rows if r["frame"] <= 240]
            all_openings.update(r["image_sha256"] for r in opening)
            required.update(r["image_sha256"] for r in opening if not REPLAY["has_recorded_scene"](r))
            for label, optical in (("baseline", False), ("optical", True)):
                report = reports[board][label]
                assert report["notebook"] == ids[role]
                count = report["matching_turns"]
                assert 0 <= count <= len(rows) and report["requested_frame"] == 11996
                assert transcript(rows[:count]) == report["controls_sha256"]
                if report["status"] == "matched":
                    assert count == len(rows) == 2999 and rows[-1]["frame"] == report["requested_frame"]
                else:
                    assert report["frame"] == (count + 1) * 4
                    if report["status"] == "different_action":
                        row = rows[count]
                        assert [row["tool"], row["params"]] == report["recorded"] != report["replayed"]
                processed = count + int(report["status"] == "different_action")
                originals = [r for r in rows[:processed] if ((not optical and r["frame"] <= 240)
                             or not REPLAY["has_recorded_scene"](r))]
                with inputs(board, role, optical) as run:
                    for row in originals:
                        image = REPLAY["original_image"](run, row["frame"], row["image_sha256"])
                        assert image is not None and len(image) == row["image_bytes"]
                assert (len(originals), sum(r["image_bytes"] for r in originals)) == (
                    report["jpeg_input_turns"], report["jpeg_input_bytes"])
                card[label] = {k: report[k] for k in ("status", "matching_turns", "jpeg_input_turns", "jpeg_input_bytes")}
            missing = reports[board]["missing_first_board"]
            first_board = next(r for r in rows if REPLAY["has_recorded_scene"](r))
            assert missing["status"] == "unavailable_scene" and missing["notebook"] == ids[role]
            assert missing["requested_frame"] == missing["frame"] == first_board["frame"]
            assert missing["image"] == first_board["image_sha256"]
            assert (missing["matching_turns"] + 1) * 4 == first_board["frame"]
            card["stopped_without_first_board_at_frame"] = first_board["frame"]
            fork = shared_turn(board)
            if fork:
                frame = fork["frame"]
                report = reports[board]["shared_screen"]
                ours = "selected" if role == "parent" else "candidate"
                action = fork["actions"][ours]["action"]
                second = PAIRS["SHARED"]["roles"](board)[-1]
                assert report["notebook"] == ids[role] and report["requested_frame"] == frame
                if role == second:
                    assert report["status"] == "matched" and report["matching_turns"] == frame // 4
                else:
                    assert report["status"] == "different_action" and report["frame"] == frame
                    assert report["matching_turns"] == frame // 4 - 1 and report["replayed"] == action
                assert [rows[frame // 4 - 1]["tool"], rows[frame // 4 - 1]["params"]] == action
                card["shared_screen"] = dict(frame=frame, action=action, jpeg_sha256=fork["jpeg_sha256"])
            if role == "candidate":
                bypass = reports[board]["without_stair_override_on_installed"]
                with tarfile.open(HERE / f"{board}-parent.tar.xz") as archive:
                    control = list(map(json.loads, archive.extractfile("turns.jsonl")))
                matched = bypass["matching_turns"]
                assert bypass["notebook"] == ids[role]
                assert bypass["controls_sha256"] == transcript(control[:matched])
                if bypass["status"] == "matched":
                    assert matched == len(control) == 2999
                else:
                    assert bypass["status"] == "different_action" and bypass["frame"] == control[matched]["frame"]
                    assert bypass["recorded"] == [control[matched]["tool"], control[matched]["params"]]
                    assert bypass["replayed"] != bypass["recorded"]
                card["installed_turns_matched_without_stair_override"] = matched
                for event in bypass["different_proposals_on_matched_turns"]:
                    row = control[event["frame"] // 4 - 1]
                    assert row["image_sha256"] == event["image_sha256"] and row.get("hud") == event["hud"]
                    assert row["params"]["key"] == event["proposed"] != event["stairs"]
                card["stair_overrides_on_installed_controls"] = len(bypass["different_proposals_on_matched_turns"])
    for path, expected in ((REQUIRED, required), (EXTRA, all_openings - required)):
        seen = set()
        with tarfile.open(path, "r|xz") as archive:
            for member in archive:
                assert member.isfile()
                digest = sha256(archive.extractfile(member).read()).hexdigest()
                assert member.name == digest + ".jpg" and digest not in seen
                seen.add(digest)
        assert seen == expected
    return dict(games=result, required_archive_bytes=REQUIRED.stat().st_size,
                baseline_extra_archive_bytes=EXTRA.stat().st_size, required_distinct_jpegs=len(required),
                baseline_distinct_jpegs=len(all_openings))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    prepare = commands.add_parser("pictures")
    prepare.add_argument("work", type=Path)
    play = commands.add_parser("native")
    play.add_argument("role", choices=ROLES)
    play.add_argument("book", type=Path)
    play.add_argument("kit", type=Path)
    commands.add_parser("audit")
    args = parser.parse_args()
    if args.mode == "pictures":
        pack(args.work)
    elif args.mode == "native":
        print(json.dumps(native(args.role, args.book.resolve(), args.kit.resolve()), indent=2))
    else:
        print(json.dumps(audit(), indent=2))
