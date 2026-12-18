"""Re-read labeled organizer pictures with the public pixel reader and optional actual notebook runtime."""

import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
sys.path.insert(0, str(BENCH / "cave-three-nine"))
from optics import field_mask, read_number

COLUMNS = {"energy": 123, "iron": 416, "stone": 749}


def samples():
    study = BENCH / "cave-three-nine"
    for item in json.loads((study / "fresh-labels.json").read_bytes()):
        yield (
            "iron",
            study.parents[1] / item["path"],
            item["x"],
            item["source"],
            item["printed"],
            item["mask"],
        )
    for name, folder, key in (
        ("touching", BENCH / "cavebots/touching-digits/labels", "printed"),
        ("linux", BENCH / "cavebots/reconciliation/digit-check", "label"),
    ):
        for item in json.loads((folder / "labels.json").read_bytes()):
            digest = item.get("source", item.get("source_sha256"))
            x = item.get("left") or COLUMNS[item["resource"]]
            yield (
                name,
                folder / "sources" / (digest + ".jpg"),
                x,
                digest,
                item[key],
                item.get("mask"),
            )
    selected = study / "selection"
    files = json.loads((selected / "games/mac-candidate/source.json").read_bytes())[
        "pictures"
    ]
    for name, number in (
        ("cave_build_offer-608.jpg", 18),
        ("cave_build_spend-616.jpg", 12),
    ):
        photo = selected / "pictures" / files[name]
        yield ("purchase", photo, 749, photo.stem, number, None)


def grade(actual=None, role=None):
    rows = []
    for group, path, x, source, printed, expected_mask in samples():
        data = path.read_bytes()
        assert sha256(data).hexdigest() == source
        ink = field_mask(path, x)
        key = sha256(ink.tobytes()).hexdigest()
        assert expected_mask is None or key == expected_mask
        old, new = (read_number(ink, 0, practice=t) for t in (False, True))
        if actual:
            board = actual.cave_image(data, bands=True, resource_first=True)
            hud = actual.cave_ink(board.crop((0, 498, 960, 526)))
            assert (
                sha256(hud.crop((x, 0, x + 80, hud.height)).tobytes()).hexdigest()
                == key
            )
            assert actual.cave_number(hud, x) == (old if role == "parent" else new)
        rows.append(
            {
                "group": group,
                "source": source,
                "x": x,
                "mask": key,
                "printed": printed,
                "parent": old,
                "candidate": new,
            }
        )
    assert len([r for r in rows if r["group"] == "iron"]) == 104
    assert all(
        r["candidate"] == r["printed"] for r in rows if r["parent"] == r["printed"]
    )
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path)
    parser.add_argument("--role", choices=("parent", "candidate"))
    args = parser.parse_args()
    if args.runtime:
        sys.path.insert(0, str(args.runtime.resolve()))
        import agent

        ids = json.loads((HERE / "identity.json").read_bytes())
        assert (
            sha256(Path(agent.__file__).read_bytes()).hexdigest()
            == ids[args.role + "_agent"]
        )
    else:
        agent = None
    print(json.dumps(grade(agent, args.role), separators=(",", ":")))
