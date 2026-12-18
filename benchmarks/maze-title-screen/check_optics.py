"""Check independent title pictures, ordinary board reads and both required pieces of lettering."""

import importlib.util
import json
import sys
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from PIL import Image, ImageDraw


def read_agent(path, project):
    sys.path.insert(0, str(project))
    spec = importlib.util.spec_from_file_location("title_subject", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def alter(data, edit, *, fmt="JPEG", **options):
    with Image.open(BytesIO(data)) as im:
        out = BytesIO()
        result = edit(im.copy())
        result.save(out, fmt, **options)
        return out.getvalue()


def cover(box):
    def remove(image):
        ImageDraw.Draw(image).rectangle(box, fill="black")
        return image

    return remove


def run(agent, project, official, runs, output):
    sys.path.insert(0, str(official))
    mod = read_agent(agent, project)
    fields = json.loads((official / "games.json").read_text())["games"]["blarglike"]
    info = {key: fields[key] for key in ("description", "controls")}
    info.update(width=1600, height=1000, grid_frames=4, fps=20)
    masks, boards, first = {}, set(), []
    for path in runs:
        for line in (path / "turns.jsonl").read_text().splitlines():
            row = json.loads(line)
            digest = row["image_sha256"]
            if row["frame"] == 4:
                jpg = (path / "opening/00004.jpg").read_bytes()
                assert sha256(jpg).hexdigest() == digest and mod.maze_start_prompt(jpg)
                assert row["tool"] == "press_key" and row["params"] == {"key": "Space"}
                first.append({"run": path.name, "picture": digest})
            if row.get("maze_tiles") and digest not in boards:
                jpg = (path / "pictures" / (digest + ".jpg")).read_bytes()
                assert sha256(jpg).hexdigest() == digest and not mod.maze_start_prompt(
                    jpg
                )
                boards.add(digest)
    jpeg = (runs[0] / "opening/00004.jpg").read_bytes()
    # Replace each required crop *after* decoding to leave the other crop identical.
    original_crop = Image.Image.crop
    for which, removed in [
        ("credit", (19, 1, 86, 7)),
        ("instruction", (246, 170, 305, 174)),
    ]:

        def crop(image, box, removed=removed):
            patch = original_crop(image, box)
            if box == removed:
                patch.paste(0, (0, 0, *patch.size))
            return patch

        with mock.patch.object(Image.Image, "crop", crop):
            assert not mod.maze_start_prompt(jpeg)
        masks[which] = "rejected"
    encoded = {}
    for label, data in [
        ("blank credit", alter(jpeg, cover((72, 0, 348, 30)))),
        ("blank prompt", alter(jpeg, cover((976, 674, 1230, 704)))),
        ("different size", alter(jpeg, lambda im: im.resize((800, 500)))),
        ("progressive", alter(jpeg, lambda im: im, progressive=True)),
        ("png", alter(jpeg, lambda im: im, fmt="PNG")),
        ("invalid", b"incomplete"),
    ]:
        assert not mod.maze_start_prompt(data), label
        encoded[label] = "rejected"

    class Fallback(Exception):
        pass

    for case in (
        "later frame",
        "uncertain brief",
        "require match",
        "existing reading",
        "prior start",
    ):
        nav = mod.DungeonNavigator()
        obs = SimpleNamespace(
            info=info.copy(), elapsed_s=0.2, frame=4, last_action={}, image=jpeg
        )
        if case == "later frame":
            obs.frame = 8
        if case == "uncertain brief":
            obs.info["description"] = "Move toward the exit"
        if case == "existing reading":
            nav.last_image = b"previous"
        if case == "prior start":
            nav.last_menu_key = 0.2
        with mock.patch.object(mod, "dungeon_scene", side_effect=Fallback):
            try:
                nav.step(obs, require_match=(case == "require match"))
            except Fallback:
                pass
            else:
                raise AssertionError(case)
    data = {
        "openings": first,
        "unique_playable_jpegs": len(boards),
        "board_digest": sha256("".join(sorted(boards)).encode()).hexdigest(),
        "independent_crop_removals": masks,
        "encoded_negatives": encoded,
        "fallbacks": 5,
    }
    output.write_text(json.dumps(data, indent=2) + "\n")
    print(len(first), "opening receipts,", len(boards), "distinct active boards")


if __name__ == "__main__":
    agent, project, official, out, *runs = map(Path, sys.argv[1:])
    run(agent, project, official, runs, out)
