"""Play and score the unchanged four-pad game with a newly typeset menu."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "word-shapes"))
import games
from pack_games import pack

GEORGIA = (1512, 982, "2029-11-10", "desktop-printed-controls")
CASES = {"serif": (("Amber Coast Mode", "Ashen Field Mode"), GEORGIA),
         "serif-duplicate": (("Amber Coast Mode", "Amber Coast Mode"), GEORGIA)}


def typography(board):
    game = games.read(board / "games.json")["games"]["memory"]
    page = board / "assets" / game["entry"]
    html = page.read_text()
    assert html.count("</head>") == 1
    page.write_text(html.replace("</head>", '<style>button{font:400 19px Georgia,serif !important}</style></head>'))


def pins(prepared):
    before, after = (HERE, HERE/"prepared") if prepared else (HERE.parent, HERE)
    return {"previous":games.read(before / "candidate.json"), "trial":games.read(after / "candidate.json")}


def play(root, kit, previous, trial, case=None, offline=None, *, prepared=False):
    games.run(root, kit, previous, trial, offline, only=case, fixtures=CASES, builds=pins(prepared), prepare_board=typography)


def audit(root, output, *, prepared=False):
    games.score(root, output, fixtures=CASES, builds=pins(prepared), headings=games.read(HERE / "headings.json"))


def hosted(mode, root, *, prepared=False):
    evidence = root / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    installed = root / "prepared"
    parent = HERE / "release.json" if prepared else HERE.parent.parent / "word-shapes/other-button/per-word/release.json"
    stage = run_path(str(games.BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    stage(installed, notebook_release=games.read(parent), keep_source_archive=True)
    previous, trial, kit = root / "previous", root / "trial", installed / "kit"
    if prepared:
        previous = installed
        stages = [(HERE/"prepared", "build_prepared.py", previous, trial)]
    else:
        stages = [(HERE.parent, "build.py", installed, previous), (HERE, "build.py", previous, trial)]
    for study, script, source, package in stages:
        result = run_path(str(study / script))["build"](source / "practice-source.tar.gz", kit, package)
        assert result == games.read(study / "package.json")
    sys.path.insert(0, str(trial / "installed"))
    from ocr_client import LocalOCR
    worker = LocalOCR()
    try:
        worker.prepare()
        assert worker.process is not None and worker.process.poll() is None and not worker.unavailable
    finally:
        worker.close()
    if mode == "stock":
        run_path(str(games.REFERENCE / "qualify.py"))["standard"]("ubuntu", root / "stock", kit, trial,
                                                                 evidence, study=study, reference=games.SELECTED)
        return
    if mode not in CASES:
        raise ValueError(mode)
    recordings = root / "games"
    try:
        play(recordings, kit, previous, trial, mode, prepared=prepared)
        print(pack(recordings, evidence / (mode + ".tar.gz"), [mode]))
    finally:
        for role in ("previous", "trial"):
            log = recordings / mode / (role + ".log")
            if log.exists():
                shutil.copyfile(log, evidence / log.name)
            server = recordings / mode / role / "notebook/server.log"
            if server.exists():
                shutil.copyfile(server,evidence / (role+"-server.log"))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    live = commands.add_parser("play")
    for name in ("root", "kit", "previous", "trial"):
        live.add_argument(name, type=Path)
    live.add_argument("--offline", type=Path)
    score = commands.add_parser("score")
    score.add_argument("root", type=Path)
    score.add_argument("output", type=Path)
    native = commands.add_parser("hosted")
    native.add_argument("mode", choices=[*CASES, "stock"])
    native.add_argument("root", type=Path)
    for command in (live, score, native):
        command.add_argument("--prepared", action="store_true")
    args = parser.parse_args()
    if args.command == "play":
        play(args.root.resolve(), args.kit.resolve(), args.previous.resolve(), args.trial.resolve(), offline=args.offline,
             prepared=args.prepared)
    elif args.command == "score":
        audit(args.root.resolve(), args.output.resolve(), prepared=args.prepared)
    else:
        hosted(args.mode, args.root.resolve(), prepared=args.prepared)
