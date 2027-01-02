"""Reconcile and compare the screen-confirmed sliding player with private saves 13 and 14."""

from argparse import ArgumentParser
from datetime import UTC, datetime
from importlib.metadata import version
import os
from pathlib import Path
import platform
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
from experiments.kaggle_ranked_vision.owned_policy.numbered_controls import transfer as prior
from experiments.kaggle_ranked_vision.owned_policy.puzzle_ensemble.build import inherited_files, seal_participant
from experiments.kaggle_scoring.judge_schedule import digest, read, seed


WORK = ROOT / ".state/kaggle-owned-sliding-transfer-20270102"
REGISTRATION = WORK / "registration.json"
GAME = "glitched_15"
SECONDS = 60
ARMS = ("save-13", "save-14", "pictured-labels")
jam = prior.jam


def build():
    inherited, files = inherited_files(prior.CHILD)
    parent = inherited[0]
    private = read(prior.CHILD / "hosted/verified.json")
    if (private["version"], private["uploaded_notebook_sha256"], parent["gpu_notebook"]) != (
            14, prior.IDENTITIES["child"], prior.IDENTITIES["child"]):
        raise ValueError("The sliding follow-up must inherit exact private save 14")
    reader = HERE / "reader.py"
    proof = dict(parent_version=14, parent=private["uploaded_notebook_sha256"], reader=digest(reader),
                 installed_weights=parent["installed"]["sliding-tile-labels.npz"])
    output = WORK / "participant"
    if (output / "build.json").is_file():
        existing, _ = inherited_files(output)
        if existing[0]["sliding_transfer"] != proof:
            raise ValueError("The existing challenger has different source or weights")
        return existing[0]
    source = b"from sdcp_tile_board import FittedTilePuzzle, TileBoardPlayer"
    if files["agent.py"].count(source) != 1:
        raise ValueError("The save 14 sliding entry changed")
    files["agent.py"] = files["agent.py"].replace(
        source, b"from sdcp_tile_board import FittedTilePuzzle\nfrom sdcp_pictured_sliding import TileBoardPlayer")
    files["sdcp_pictured_sliding.py"] = reader.read_bytes()
    return seal_participant(output, inherited, files, {"sliding_transfer": proof}, compact_transport=True,
                            share_checksums=True, pack_diagnostics=True)


def verified_player(folder, number, identity):
    built = read(folder / "build.json")
    receipt_path = folder / "hosted/verified.json"
    receipt = read(receipt_path)
    if (receipt["version"], receipt["uploaded_notebook_sha256"], built["gpu_notebook"]) != (number, identity, identity):
        raise ValueError(f"Expected exact save {number}")
    returned = jam.bind(folder / "hosted/source" / built["code_file"], receipt["returned_notebook_sha256"])
    notebook = jam.bind(folder / "private" / built["code_file"], identity)
    def sources(path):
        return [(cell["cell_type"], "".join(cell["source"])) for cell in read(path)["cells"]]

    if sources(returned) != sources(notebook) or not receipt["private"] or receipt["internet"]:
        raise ValueError(f"The returned save {number} differs from its uploaded cells")
    return dict(path=str(notebook), sha256=identity, installed=built["installed"], save=number, receipt=digest(receipt_path))


def record_every_picture():
    release = Path(jam.REFEREE)
    excerpt = 'if not self.turns or frame // 100 > self.turns[-1]["frame"] // 100:'
    source = release.read_text()
    if source.count(excerpt) != 1:
        raise ValueError("The released picture recorder changed")
    referee = WORK / "dense-referee.py"
    dense = source.replace(excerpt, "if True:")
    if referee.is_file() and referee.read_text() != dense:
        raise ValueError("The pre-registered recorder changed")
    if not referee.is_file():
        referee.write_text(dense)
    return referee


def register():
    if REGISTRATION.exists():
        plan = read(REGISTRATION)
        for path, identity in plan["sources"].items():
            jam.bind(Path(path), identity)
        for name, identity in plan["sdk_files"].items():
            jam.bind(jam.KIT / name, identity)
        return plan
    challenger = build()
    parent_players, sdk_files, mount, provenance = prior.participants()
    earlier = read(prior.PLAN)
    events = (prior.PLAN, jam.RANKED / "open-jam-plan.json",
              prior.OWNED / "held-out-open-jam/registration.json",
              jam.STATE / "kaggle-owned-declared-controls-20270101/registration.json")
    used = {case["seed"] for case in earlier["cases"] if case["game"] == GAME}
    used.update(read(path)["seeds"].get(GAME) for path in events[1:])
    cases = {}
    for label, order in (("a", ARMS), ("b", ARMS[::-1])):
        salt = f"sdcp-owned-sliding-transfer-20270102-{label}"
        number = seed(GAME, salt)
        if number in used:
            raise ValueError("A registered board seed repeats an earlier case")
        used.add(number)
        cases[label] = dict(salt=salt, seed=number, order=list(order))
    old = verified_player(prior.PARENT, 13, parent_players["parent"]["sha256"])
    newer = verified_player(prior.CHILD, 14, parent_players["child"]["sha256"])
    proposed = WORK / "participant/private" / challenger["code_file"]
    candidate = dict(path=str(jam.bind(proposed, challenger["gpu_notebook"])), sha256=challenger["gpu_notebook"],
                     installed=challenger["installed"], save=None, build=digest(WORK / "participant/build.json"))
    browser, = jam.BROWSERS.glob("chromium_headless_shell-*/*/chrome-headless-shell")
    referee = record_every_picture()
    witnesses = [WORK / "diagnosis.json", WORK / "break-frames.jpg"]
    sources = (Path(__file__), HERE / "reader.py", jam.REFEREE, referee, jam.RUNNER, browser, jam.GATES,
               prior.PARENT / "hosted/verified.json", prior.CHILD / "hosted/verified.json", *provenance, *events, *witnesses)
    required = zip(range(1, 7), [line for line in jam.GATES.read_text().splitlines()
                                 if line.split() and line.split()[0] in set("123456")], strict=True)
    if any(fields.split()[0] != str(phase) or fields.split()[-1] != "0" for phase, fields in required):
        raise ValueError("An ordered runtime gate is incomplete")
    jam.bind(jam.DATASET_ZIP, earlier["zip_sha256"])
    plan = dict(registered_utc=datetime.now(UTC).isoformat(), dataset=earlier["dataset"], zip_sha256=earlier["zip_sha256"],
                files=earlier["files"], sdk_files=sdk_files, clock_ms=earlier["clock_ms"], seconds=SECONDS,
                viewport=next(row["viewport"] for row in earlier["cases"] if row["game"] == GAME), cases=cases,
                players=dict(zip(ARMS, (old, newer, candidate), strict=True)),
                weight_mount=str(mount), referee=str(referee), sources={str(path): digest(path) for path in sources},
                runtime=dict(system=platform.platform(), python=platform.python_version(), playwright=version("playwright"),
                             browser=digest(browser)),
                criterion="Require identical opening JPEGs, full clocks and every available delivery. Report each raw score, "
                          "the pictured board and the acknowledged action trace. An improvement must beat both controls on "
                          "at least one fresh seed without regressing against either control on the other.")
    jam.seal(REGISTRATION, plan)
    print("Registered", digest(REGISTRATION), cases, challenger["gpu_notebook"], flush=True)
    return plan


def episode(plan, label):
    case = plan["cases"][label]
    return plan | dict(games=[GAME], seeds={GAME: case["seed"]}, salt=case["salt"])


def capture(plan, label):
    trial = episode(plan, label)
    jam.REFEREE = Path(plan["referee"])
    for arm in plan["cases"][label]["order"]:
        folder = WORK / "capture" / label / arm
        if (folder / "receipt.json").exists():
            continue
        if folder.exists():
            stamp = datetime.now(UTC).strftime("%H%M%S%f")
            folder.rename(folder.with_name(f"{arm}-partial-{stamp}"))
        if arm == ARMS[0]:
            os.environ.pop("SDCP_OWNED_WEIGHTS_ROOT", None)
        else:
            os.environ["SDCP_OWNED_WEIGHTS_ROOT"] = plan["weight_mount"]
        jam.capture(folder, trial, digest(REGISTRATION), GAME, arm)


def audit(plan):
    sys.path.insert(0, str(jam.KIT))
    from gga.protocol import validate

    cases = {}
    for label, case in plan["cases"].items():
        rows = {}
        for arm in ARMS:
            folder = WORK / "capture" / label / arm
            row, turns = jam.grade(folder, episode(plan, label), digest(REGISTRATION), GAME, arm)
            route = []
            for t in turns:
                action = t["reply"]
                validate(action["tool"], action["params"], *plan["viewport"])
            for t, following in zip(turns, turns[1:]):
                action, ack = t["reply"], following["previous"]
                if (ack.get("ok") is True and ack.get("tool") == action["tool"] and not ack.get("dropped") and not ack.get("error")
                        and ack.get("frame") == following["frame"] and type(ack.get("received_frame")) is int
                        and t["frame"] <= ack["received_frame"] < following["frame"] and action.get("meta", {}).get("sliding_board")):
                    route.append(dict(frame=t["frame"], params=action["params"], camera=t["jpeg"],
                                      known_slides=action["meta"].get("confirmed_slides"), received_frame=ack["received_frame"]))
            rows[arm] = row | dict(acknowledged_sliding_inputs=len(route), route=route,
                                   retained_frames=len(list((folder / "episodes" / GAME).glob("frame-*.jpg"))))
        complete = len({row["opening"] for row in rows.values()}) == 1 and all(
            not row["problem"] and not row["missed_slots"] and row["latency_ms"] < 200 for row in rows.values())
        best = max(rows[arm]["raw"] for arm in ARMS[:-1])
        cases[label] = dict(seed=case["seed"], seconds=plan["seconds"], arms=rows, complete=complete,
                            raw_margin=rows[ARMS[-1]]["raw"] - best if complete else None)
        print(label, [rows[arm]["raw"] for arm in ARMS], [rows[arm]["acknowledged_sliding_inputs"] for arm in ARMS],
              complete, flush=True)
    margins = [row["raw_margin"] for row in cases.values()]
    result = dict(registration=digest(REGISTRATION), players={arm: row["sha256"] for arm, row in plan["players"].items()},
                  cases=cases, gain=None not in margins and min(margins) >= 0 and max(margins) > 0)
    jam.seal(WORK / "comparison.json", result)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("build", "register", "play", "audit"))
    parser.add_argument("labels", nargs="*", choices=("a", "b"))
    args = parser.parse_args()
    if args.operation == "build":
        manifest = build()
        print(manifest["gpu_notebook"], manifest["wire"], flush=True)
    else:
        plan = register()
        if args.operation == "play":
            for label in args.labels or plan["cases"]:
                capture(plan, label)
        if args.operation == "audit":
            audit(plan)
