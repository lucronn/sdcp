"""Check the last six scoring and idle paths and isolate figurative movement words."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


CAMERAS = "5c5ffd5689e26ec63fb4d69e73e9e31de261c9a8d68784d5843c52de5bf1bc7a"


def evaluate(args):
    rounds = args.benchmarks / "round-entry"
    helper = rounds / "visible-turns/replay.py"
    assert sha256(helper.read_bytes()).hexdigest() == CAMERAS
    cameras = run_path(str(helper))["Cameras"](args)
    read = cameras.live.read
    prior = rounds / "press-meaning"
    result = read(prior / "outcome.json", "0148c334c1b03ccf13a0e15a8923b0f925d3e8a6c67bd3058bcb251f44d3c93f")
    summary = read(prior / "summary.json", result["summary"])
    plan = read(prior / "registration.json", summary["registration"])
    from agent import Agent

    games = {}
    for name in plan["names"]:
        rows = cameras.rows(prior, name, summary, summary["players"]["candidate"])
        assert len(rows) == 299
        player = Agent()
        matched = 0
        first_difference = None
        for turn, packet, tools in rows:
            controls = packet["info"]["controls"]
            reply = cameras.opening.step(player, (packet, tools), controls)
            if reply != turn["action"]:
                first_difference = dict(frame=packet["frame"], recorded=turn["action"], proposed=reply)
                break
            matched += 1
        score = summary["games"][name]["live"]["candidate"]["points"]["60"]
        games[name] = dict(matched=matched, first_difference=first_difference, recorded_points=score)

    # Both headings name the same start. Gameplay comes only from the legend.
    language = rounds / "named-controls/language.py"
    assert cameras.live.digest(language) == "12d9843108f5892fc345933ae36e4d132bc38a07d73fa30c0c84cae19c3b2d50"
    inspect = run_path(str(language))["inspect"]
    tracks, _ = cameras.opening.cameras(args.benchmarks)
    first = tracks["once"][0]
    reference = read(rounds / "monochrome/words.json", "1d37273c6e29ff352b96f56b6ea4b37d6605a95f581be5497240e3cc8bb145ef")
    rows = []
    for form, legends in reference["forms"].items():
        for legend in legends:
            pair = {}
            for purpose in ("start", "jump right in"):
                text = cameras.opening.controls(f"Tap Space once to {purpose}.", legend)
                pair[purpose] = inspect(cameras.opening.step, first, text)
            assert pair["start"] == pair["jump right in"]
            assert pair["start"]["policy"] == "first"
            assert pair["start"]["jump"] == ("jump" in legend.lower())
            rows.append(dict(form=form, legend=legend, actions=pair))
    return dict(player=args.pin, summary=result["summary"], games=games, isolated=rows)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    options = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(evaluate(options), indent=2, allow_nan=False))
