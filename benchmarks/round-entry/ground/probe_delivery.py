"""Post-run sensitivity check on three recorded requests, ending at the first change."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import sys

from PIL import ImageChops


def probe(packets, observed, brighter, shorter):
    from agent import hue_mask

    def bright_mask(hsv, name):
        value = hsv.getchannel("V").point([0] * 160 + [255] * 96)
        return ImageChops.darker(hue_mask(hsv, name), value)

    stream = deepcopy(packets)
    if shorter:
        for obs in stream:
            first, separator, rest = obs.info["description"].partition(". ")
            assert first and separator and rest
            obs.info["description"] = rest
    try:
        if brighter:
            agent.hue_mask = bright_mask
        pair = replay["endpoints"](stream[-1].image)
        player = agent.Agent()
        for index, obs in enumerate(stream):
            action = player.step(obs, tools(obs.info["width"], obs.info["height"]))
            reference = observed[index]
            if (action.tool, action.params) != (reference["tool"], reference["params"]):
                assert index == 2 and brighter and shorter
                break
        assert obs.frame == 12
        return dict(brightness_floor=brighter, omit_first_sentence=shorter,
                    endpoints=pair, tool=action.tool, params=action.params)
    finally:
        agent.hue_mask = hue_mask


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    import directed
    from gga.protocol import Observation, tools

    root = Path(__file__).resolve().parent
    expected = json.loads((args.modules.parent / "build.json").read_bytes())
    for name, digest in expected["files"].items():
        assert sha256((args.modules / name).read_bytes()).hexdigest() == digest
    score = json.loads((args.lab / "results.json").read_bytes())["games"]["drag"]["players"]["trial"]
    assert score["notebook"] == expected["notebook"]
    folder = args.lab / "pairs/drag-trial"
    for name in ("pictures.json", "turns.jsonl", "camera-requests.jsonl"):
        assert sha256((folder / name).read_bytes()).hexdigest() == score["evidence"][name]
    turns = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()[:3]]
    replay = run_path(str(root.parent / "visible/test_drop.py"), init_globals=dict(
        args=args, Observation=Observation, agent=agent, directed=directed, tools=tools))
    packets = replay["opening"]("trial", 3)
    assert [sha256(p.image).hexdigest() for p in packets] == [r["image_sha256"] for r in turns]
    rows = [probe(packets, turns, bright, short) for bright, short in product((False, True), repeat=2)]
    assert [r["tool"] for r in rows] == ["skip", "skip", "skip", "drag"]
    print(json.dumps(dict(notebook=expected["notebook"], frame=12, probes=rows), indent=2))
