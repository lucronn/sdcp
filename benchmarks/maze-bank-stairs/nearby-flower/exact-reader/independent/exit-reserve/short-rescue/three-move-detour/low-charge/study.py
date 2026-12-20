"""Build one isolated charge cutoff and compare it to eight recorded maze trajectories."""
import argparse
from contextlib import contextmanager
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image

HERE = Path(__file__).resolve().parent
TRIAL = HERE.parent
KNOWN = TRIAL / "remaining-known"
FRESH = TRIAL / "fresh-boards"
CROSS = run_path(str(TRIAL / "cross_replay.py"))
REPLAY = CROSS["REPLAY"]
STUDY = run_path(str(FRESH / "replay.py"))
sys.path.insert(0, str(KNOWN))
RECOVERY = run_path(str(KNOWN / "recover.py"))
WALK = run_path(str(TRIAL.parents[6] / "maze-exits/maze_pixels.py"))["walking_distances"]
BOARDS = tuple(CROSS["OPENINGS"]) + ("july", "november", "june", "april-11", "june-08")


def build(parent, output, *, replacements=None):
    prior = json.loads((TRIAL / "identity.json").read_bytes())
    assert sha256(parent.read_bytes()).hexdigest() == prior["candidate"]
    book = json.loads(parent.read_bytes())
    agent, = [cell for cell in book["cells"] if cell["id"] == "agent"]
    magic, source = "".join(agent["source"]).split("\n", 1)
    assert sha256(source.encode()).hexdigest() == prior["agent_sha256"]
    if replacements is None:
        old = "if proposed not in DUNGEON_KEYS or not 2 <= charge <= 24:"
        replacements = [(old, old.replace("2 <=", "8 <="))]
    for old, new in replacements:
        if source.count(old) != 1:
            raise ValueError("Expected exactly one frozen source location")
        source = source.replace(old, new)
    compile(source, "agent.py", "exec")
    agent["source"] = (magic + "\n" + source).splitlines(keepends=True)
    payload = (json.dumps(book, indent=1) + "\n").encode()
    output.write_bytes(payload)
    return dict(parent=prior["candidate"], candidate=sha256(payload).hexdigest(),
                agent_sha256=sha256(source.encode()).hexdigest())


def archive_for(board):
    if board in CROSS["OPENINGS"]:
        return TRIAL / f"three-move-detour-{board}.tar.xz"
    if board in ("july", "november", "june"):
        return KNOWN / f"detour-{board}.tar.xz"
    role = "candidate" if board == "april-11" else "parent"
    return FRESH / f"{board}-{role}.tar.xz"


@contextmanager
def inputs(board):
    archive = archive_for(board)
    if board in CROSS["OPENINGS"]:
        with REPLAY["archived_inputs"](archive, CROSS["OPENINGS"][board], optical_opening=True) as root:
            yield root
    elif board in ("april-11", "june-08"):
        role = "candidate" if board == "april-11" else "parent"
        with STUDY["inputs"](board, role, True) as root:
            yield root
    else:
        _, _, _, _, pictures = RECOVERY["inputs_for"](board, KNOWN, with_trial=False)
        with TemporaryDirectory() as temp, tarfile.open(archive) as game:
            root = Path(temp)
            (root / "pictures").mkdir()
            for digest, picture in pictures.items():
                (root / "pictures" / (digest + ".jpg")).write_bytes(picture)
            for name in ("turns.jsonl", "served.json"):
                (root / name).write_bytes(game.extractfile(name).read())
            yield root


def play(book, kit, role, *, folder=HERE):
    identity = json.loads(((TRIAL if role == "previous" else folder) / "identity.json").read_bytes())
    expected = STUDY["PAIRS"]["identities"]()
    results = {}
    with TemporaryDirectory() as temp:
        runtime = Path(temp) / "notebook"
        REPLAY["build_runtime"](book, runtime, expected=identity)
        assert sha256((runtime / "agent.py").read_bytes()).hexdigest() == identity["agent_sha256"]
        for board in BOARDS:
            with inputs(board) as run:
                recorded = "parent" if board == "june-08" else "candidate"
                served = json.loads((run / "served.json").read_bytes())
                assert (served["notebook"], served["agent"]) == (expected[recorded], expected[recorded + "_agent"])
                agent = REPLAY["LOAD_PLAYER"](book, kit, runtime)
                results[board] = REPLAY["replay_decisions"](agent, identity["candidate"], run, kit, 11996,
                                                           optical_opening=True)
    return results


def audit(*, folder=HERE, challenger="cutoff"):
    trials = {"previous": json.loads((HERE / "previous.json").read_bytes()),
              challenger: json.loads((folder / (challenger + ".json")).read_bytes())}
    tested = {role: json.loads(((TRIAL if role == "previous" else folder) / "identity.json").read_bytes())["candidate"]
              for role in trials}
    assert tested["previous"] == json.loads((folder / "identity.json").read_bytes())["parent"]
    assert all(set(reports) == set(BOARDS) for reports in trials.values())
    recorded_ids = STUDY["PAIRS"]["identities"]()
    scores = {}
    for board in BOARDS:
        with tarfile.open(archive_for(board)) as game:
            rows = list(map(json.loads, game.extractfile("turns.jsonl")))
            practice = json.load(game.extractfile("practice.json"))
            served = json.load(game.extractfile("served.json"))
            peak = practice["practice_score"]["picture"]
            jpeg = game.extractfile(peak["image"]).read()
        assert [r["frame"] for r in rows] == list(range(4, 12000, 4))
        recorded = "parent" if board == "june-08" else "candidate"
        assert recorded_ids[recorded] == served["notebook"] == practice["notebook_sha256"]
        assert recorded_ids[recorded + "_agent"] == served["agent"] == practice["source_sha256"]
        assert sha256(jpeg).hexdigest() == rows[peak["frame"] // 4 - 1]["image_sha256"] == peak["sha256"]
        with Image.open(BytesIO(jpeg)) as image:
            hud = RECOVERY["POINTS"]["counters"](image.convert("RGB"))
        assert hud["score"] == practice["practice_score"]["value"] == peak["score"]
        result = dict(date=practice["practice_date"], recorded_score=peak["score"], peak_sha256=peak["sha256"])
        for role, reports in trials.items():
            report = reports[board]
            assert report["notebook"] == tested[role]
            count = report["matching_turns"]
            assert report["controls_sha256"] == STUDY["transcript"](rows[:count])
            result[role] = dict(status=report["status"], matching_turns=count)
            if report["status"] == "matched":
                assert count == len(rows)
            else:
                row = rows[count]
                assert report["frame"] == row["frame"]
                result[role].update(frame=row["frame"], image_sha256=row["image_sha256"], hud=row.get("hud"))
                if row.get("maze_tiles"):
                    result[role]["steps_on_recorded_board"] = WALK(row["maze_tiles"])
                if report["status"] == "different_action":
                    assert report["recorded"] == [row["tool"], row["params"]] != report["replayed"]
                    result[role].update(recorded=report["recorded"], replayed=report["replayed"])
                else:
                    assert report["status"] in ("unavailable_scene", "unavailable_jpeg", "missing_delivery")
        scores[board] = result
    return dict(notebooks=tested, games=scores,
                eligible_for_live_qualification=all(r[challenger]["status"] == "matched" for r in scores.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    make = commands.add_parser("build")
    make.add_argument("parent", type=Path)
    make.add_argument("output", type=Path)
    run = commands.add_parser("run")
    run.add_argument("role", choices=("previous", "cutoff"))
    run.add_argument("book", type=Path)
    run.add_argument("kit", type=Path)
    commands.add_parser("audit")
    args = parser.parse_args()
    if args.mode == "build":
        report = build(args.parent, args.output)
    elif args.mode == "run":
        report = play(args.book.resolve(), args.kit.resolve(), args.role)
    else:
        report = audit()
    print(json.dumps(report, indent=2))
