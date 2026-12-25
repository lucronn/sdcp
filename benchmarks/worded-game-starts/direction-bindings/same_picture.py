"""Replace only the control brief in one genuine request to the notebook server."""
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import sys

from play import BENCH, read
sys.path.insert(0, str(BENCH / "unfamiliar-paddle"))
from camera_replay import participant, camera_turns

DIRECTIONS = ("right", "down", "left", "up")
ARROWS = "Use the arrow keys to walk one square per press and push a crate in front of you."


def briefs():
    for alphabet in ("bunx", "2579"):
        for sequence in permutations(alphabet):
            mapping = dict(zip(DIRECTIONS, sequence, strict=True))
            key = "".join(sequence)
            yield "equals", "Walk one square: " + ", ".join(f"{d}={mapping[d]}" for d in DIRECTIONS)+".", mapping, key
            yield "parentheses", "Walk using " + ", ".join(f"{mapping[d]} ({d})" for d in DIRECTIONS[::-1])+".", mapping, key
            yield "for", "Walk one square with " + "; ".join(f"{mapping[d]} for {d}" for d in DIRECTIONS[2:]+DIRECTIONS[:2])+".", mapping, key
            if alphabet == "bunx":
                clauses = [f"press {mapping[d]} to go {d}" for d in DIRECTIONS]
                yield "sentences", "To walk, " + ", ".join(clauses) + ".", mapping, key
    for name, brief in (
        ("missing", "Walk: x=left, n=up, b=right."),
        ("same-key", "Walk: x=left, x=up, b=right, u=down."),
        ("same-direction", "Walk: x=left, n=left, b=right, u=down."),
        ("camera", "Move the camera: x=left, n=up, b=right, u=down."),
    ):
        yield "invalid", brief, None, name


def measure(game, package, kit, output, *, extended=False):
    sys.path[:0] = [str(kit), str(package/"installed")]
    from kaggle_evaluation.gga_gateway import _parse_action
    report = {"rows":[]}
    book = package/"sdcp-contest.ipynb"
    with participant(package/"installed", kit, book, output) as (client, identity):
        rows = camera_turns(game, read(game/"practice.json")["steps"], client.serialize_request)
        first, context, obs, tools, original = next(rows)
        assert first["frame"] == 4 and not obs["last_action"]
        def send(brief):
            info = dict(obs["info"], controls=brief)
            message = client.serialize_request("predict", {"observation":dict(obs,info=info),"tools":tools})
            reply = client.send("predict", message)
            assert not (reply.get("meta") or {}).get("error")
            return list(_parse_action(reply))
        reference = send(ARROWS)
        assert reference[0] == "press_key" and reference[1]["key"].startswith("Arrow")
        direction = reference[1]["key"].removeprefix("Arrow").lower()
        assert direction in DIRECTIONS
        report.update(notebook=identity, frame=first["frame"], picture=first["image_sha256"],
                      original_request=context["wire_sha256"], reference=reference)
        from itertools import chain
        from runpy import run_path
        variants = briefs()
        if extended:
            extra = run_path(str(BENCH / "worded-game-starts/direction-bindings/sentences/more_briefs.py"))
            variants = chain(variants, extra["additional"]())
        for style, brief, mapping, order in variants:
            expected = ["press_key", {"key":mapping[direction]}] if mapping else ["skip", {}]
            actual = send(brief)
            report["rows"].append(dict(style=style, permutation=order, controls=brief,
                                       expected=expected, actual=actual, correct=actual==expected))
        assert send(ARROWS) == reference
    report["outcomes"] = {}
    for style in sorted({r["style"] for r in report["rows"]}):
        sample = [r for r in report["rows"] if r["style"]==style]
        report["outcomes"][style] = {"total":len(sample),"matched":sum(r["correct"] for r in sample)}
    (output/"results.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report["outcomes"])


if __name__ == "__main__":
    from argparse import ArgumentParser
    cli = ArgumentParser(description=__doc__)
    for name in ("game", "package", "kit", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--extended", action="store_true")
    args = cli.parse_args()
    measure(args.game.resolve(), args.package.resolve(), args.kit.resolve(), args.output.resolve(), extended=args.extended)
