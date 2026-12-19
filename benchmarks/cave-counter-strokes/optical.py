"""Grade frozen notebook readers on distinct labeled fields and ordinary game pictures."""

import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
STUDY = BENCH / "cave-three-nine"
UNCOVER = BENCH / "cave-recipe/energy/uncover"
fields = run_path(str(BENCH / "cave-building-spend/fields.py"))
from optics import archive_labels, cave_ink, glyphs

COLUMNS = (123, 416, 749)
FIELD_NAMES = ("energy", "iron", "stone")


def load(path):
    return json.loads(path.read_bytes())


def hud(raw):
    with Image.open(BytesIO(raw)) as image:
        assert image.size == (1600, 900)
        image.draft("RGB", (480, 270))
        board = image.convert("RGB").resize((960, 540), Image.Resampling.BILINEAR)
    return cave_ink(board.crop((0, 498, 960, 526)))


def field(raw, x):
    return hud(raw).crop((x, 0, x + 80, 28))


def readers():
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "agent.py"
        path.write_bytes((HERE / "parent_reader.py").read_bytes())
        parent = run_path(str(path))["cave_number"]
        patch = (HERE / "strokes.patch").read_bytes()
        assert sha256(patch).hexdigest() == load(HERE / "identity.json")["patch"]
        subprocess.run(["git", "apply", "-"], cwd=tmp, input=patch, check=True)
        trial = run_path(str(path))["cave_number"]
    return parent, trial


def development():
    labeled_five = load(STUDY / "labels.json")[12]
    assert labeled_five["printed"] == 53
    return [
        (
            UNCOVER
            / "pictures/2701da125c2fa5bba05acd3ca01593cc7ade37248e55cc4846def2597a009d38.jpg",
            416,
            26,
            1,
        ),
        (
            UNCOVER
            / "pictures/575158ef40594fa7e775e4e2c7a326e95b65e58823e744833079bdda633c5787.jpg",
            749,
            28,
            1,
        ),
        (
            UNCOVER.parent
            / "full-battles/pictures/6088eee160f28ffc4aa636b71aa24aca5a0cdca31a8a8efd62c85d5bf7a64bd7.jpg",
            416,
            30,
            1,
        ),
        (BENCH.parent / labeled_five["path"], labeled_five["x"], 53, 0),
    ]


def archived():
    for group, path, x, digest, printed, expected in fields["samples"]():
        raw = path.read_bytes()
        assert sha256(raw).hexdigest() == digest
        mask = field(raw, x)
        assert not expected or sha256(mask.tobytes()).hexdigest() == expected
        yield mask, printed, group
    for row in load(STUDY / "labels.json"):
        raw = (BENCH.parent / row["path"]).read_bytes()
        assert sha256(raw).hexdigest() == row["source"]
        mask = field(raw, row["x"])
        assert sha256(mask.tobytes()).hexdigest() == row["mask"]
        yield mask, row["printed"], "earlier"
    labels = archive_labels()
    seen = set()
    for name in ("base", "split", "confirm", "digit"):
        with ZipFile(
            BENCH / "cavebots/touching-digits" / name / "field-masks.zip"
        ) as bank:
            for entry in bank.namelist():
                raw = bank.read(entry)
                key = sha256(raw).hexdigest()
                if key in labels and key not in seen:
                    seen.add(key)
                    yield (
                        Image.frombytes("L", (80, 28), raw),
                        labels[key],
                        "printed archive",
                    )
    assert seen == labels.keys()


def grade(runtime=None):
    before, after = readers()
    actual = role = None
    if runtime:
        sys.path.insert(0, str(runtime.resolve()))
        import agent

        actual = agent.cave_number
        ids = load(HERE / "identity.json")
        digest = sha256(Path(agent.__file__).read_bytes()).hexdigest()
        role = next(k for k in ("parent", "candidate") if ids[k + "_agent"] == digest)

    known = set()
    examples = []
    for path, x, label, index in development():
        raw = path.read_bytes()
        mask = field(raw, x)
        known.add(glyphs(mask)[index])
        examples.append(
            dict(
                source=sha256(raw).hexdigest(),
                resource=FIELD_NAMES[COLUMNS.index(x)],
                printed=label,
                parent=before(mask, 0),
                trial=after(mask, 0),
            )
        )
        if actual:
            assert actual(mask, 0) == (before if role == "parent" else after)(mask, 0)
    assert len(known) == 4
    counts = Counter()
    changed = []
    remaining = []
    unique = {}
    outside = set()
    for mask, printed, group in archived():
        key = sha256(mask.tobytes()).hexdigest()
        if key in unique:
            assert unique[key] == printed
            continue
        unique[key] = printed
        old, new = before(mask, 0), after(mask, 0)
        if actual:
            assert actual(mask, 0) == (old if role == "parent" else new)
        counts["fields"] += 1
        counts["parent_correct"] += old == printed
        counts["trial_correct"] += new == printed
        if new != printed:
            remaining.append(
                dict(mask=key, group=group, printed=printed, parent=old, trial=new)
            )
        if old != new:
            keys = glyphs(mask)
            digits = (
                [k for k, a, b in zip(keys, str(old), str(new)) if a != b]
                if len(keys) == len(str(old)) == len(str(new))
                else []
            )
            if new == printed:
                outside.update(set(digits) - known)
            changed.append(
                dict(
                    mask=key,
                    group=group,
                    printed=printed,
                    parent=old,
                    trial=new,
                    changed_glyphs=digits,
                )
            )
    protected = {}
    card = load(UNCOVER.parent / "full-battles/card-text.json")["image"]
    for name, path in (
        (
            "covered",
            UNCOVER
            / "pictures/74dac96a5a652f8ff77dd8dd8bc7f9eaff3d14bdcf5beb8bff19bde450b5d2f6.jpg",
        ),
        ("defeat", UNCOVER.parent / "full-battles/pictures" / (card + ".jpg")),
    ):
        raw = path.read_bytes()
        assert sha256(raw).hexdigest() == path.stem
        ink = hud(raw)
        labels = [
            ink.crop((x, 0, x + 62, ink.height)).histogram()[255]
            for x in (14, 337, 656)
        ]
        assert min(labels) < 90
        if actual:
            board = agent.cave_image(raw, bands=True, resource_first=True)
            assert agent.CaveManager().read_balances(board) is None
        protected[name] = dict(image=path.stem, label_pixels=labels)
    return dict(
        development=examples,
        protected=protected,
        archived=dict(counts),
        changed=changed,
        remaining=remaining,
        corrected_distinct_glyphs_outside_development=len(outside),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runtime", type=Path)
    print(json.dumps(grade(p.parse_args().runtime), indent=2))
