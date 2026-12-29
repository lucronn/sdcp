"""Trace which regions the frozen player accepted as keys on its first runner picture."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image


def inspect_frame(lab, modules, kit, photo):
    folder = lab / "pairs/runner-trial"
    report = json.loads((lab / "results.json").read_bytes())
    card = report["games"]["runner"]["players"]["trial"]
    ledger = (folder / "turns.jsonl").read_bytes()
    assert sha256(ledger).hexdigest() == card["evidence"]["turns.jsonl"]
    assert sha256((modules / "agent.py").read_bytes()).hexdigest() == card["agent"]
    row = json.loads(ledger.splitlines()[0])
    assert row["frame"] == 4 and row["tool"] == "skip"
    jpeg = (folder / "pictures" / (row["image_sha256"] + ".jpg")).read_bytes()
    assert sha256(jpeg).hexdigest() == row["image_sha256"]
    sys.path[:0] = [str(modules), str(kit)]
    import agent

    with Image.open(BytesIO(jpeg)) as image:
        width, height = image.size
    candidates = []

    def record(frame, event, result):
        if event != "return" or frame.f_code is not agent.print_match.__code__:
            return
        caller = frame.f_back
        if caller.f_code is not agent.key_prompt.__code__:
            return
        state = caller.f_locals
        error, _, separated, _ = result
        limit = .36 if separated else .33
        if error < limit:
            w, h = state["gray"].size
            box = [round(state[k] * scale) for k, scale in zip("ltrb", (width/w, height/h) * 2)]
            candidates.append(dict(word=state["word"], box=box, error=round(float(error), 6), limit=limit))

    sys.setprofile(record)
    try:
        accepted = agent.key_prompt(jpeg, "Space")
    finally:
        sys.setprofile(None)
    assert not accepted and {item["word"] for item in candidates} == {"Space", "Enter"}
    with photo.open("xb") as output:
        output.write(jpeg)
    return dict(camera=row["image_sha256"], frame=row["frame"], agent=card["agent"],
                space_accepted=accepted, matches=candidates)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("lab", "modules", "kit", "photo"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions")
    print(json.dumps(inspect_frame(**vars(args)), indent=2))
