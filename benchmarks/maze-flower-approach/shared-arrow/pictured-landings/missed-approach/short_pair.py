"""Summarize the targeted pickup control and pack the original camera files."""

import itertools
import json
import platform
import tarfile
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path

from short_control import DAY, SECONDS, ledger


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()


def confirm(trace):
    pictures = {p["frame"]: p for p in trace["pictures"]}
    for move in trace["allowed_approaches"]:
        start = pictures.get(move["frame"])
        if (
            not start
            or not move["pictured_terrain"]
            or len(start["flowers"]) != 1
            or start["key"] != move["key"]
        ):
            continue
        chain = [start]
        for frame in range(start["frame"] + 4, int(SECONDS * 20), 4):
            now = pictures.get(frame)
            if not now or now["floor"] != start["floor"]:
                break
            chain.append(now)
            if now["nutrients"] != start["nutrients"]:
                break
        gain = chain[-1]
        if gain["nutrients"] != start["nutrients"] + 1:
            continue
        flowers = [p["flowers"] for p in chain[:-1]]
        if not all(len(f) == 1 for f in flowers):
            continue
        coords = [divmod(f[0], 30) for f in flowers]
        shifts = [abs(a - c) + abs(b - d) for (a, b), (c, d) in itertools.pairwise(coords)]
        if not shifts or max(shifts) != 1:
            continue
        ascent = next(
            (
                p
                for p in trace["pictures"]
                if p["frame"] > gain["frame"] and p["floor"] != start["floor"]
            ),
            None,
        )
        if ascent and ascent["floor"] == start["floor"] + 1 and ascent["nutrients"] >= gain["nutrients"]:
            return {
                "approach": start,
                "flower_positions": [[p["seconds"], p["flowers"][0]] for p in chain[:-1]],
                "pickup": gain,
                "ascent": ascent,
            }
    return None


def measure(root, public):
    from pack import pack

    sides = {}
    openings = []
    inputs = []
    for role in ("parent", "trial"):
        audit = read(root / "records" / role / "audit.json")
        trace = read(root / (role + "-trace.json"))
        rows = ledger(root / "games" / role)
        assert audit["notebook"] == trace["archive_notebook"] and audit["pictured_date"] == DAY
        assert audit["clock_complete"] and audit["clean_inputs"] and audit["game_s"] == SECONDS
        assert audit["matched_actions"] == trace["matched_decisions"] == len(rows) == 69
        assert [r["frame"] for r in rows] == list(range(4, 280, 4))
        openings.append(audit["opening"])
        inputs.append([(r["tool"], r["params"], r["image_sha256"]) for r in rows])
        sides[role] = {
            "notebook": audit["notebook"],
            "seed": audit["seed"],
            "matched_decisions": len(rows),
            "peak": audit["pictured_peak"],
            "confirmed": confirm(trace),
            "allowed_approaches": trace["allowed_approaches"],
        }
    assert openings[0] == openings[1] and sides["parent"]["seed"] == sides["trial"]["seed"]
    score_ok = sides["trial"]["peak"]["score"] >= sides["parent"]["peak"]["score"]
    result = {
        "platform": platform.platform(),
        "python": platform.python_version(),
        "date": DAY,
        "seconds": SECONDS,
        "same_opening": True,
        "opening": openings[0],
        "same_actions_and_pictures": inputs[0] == inputs[1],
        "sides": sides,
        "qualified": score_ok and all(s["confirmed"] is not None for s in sides.values()),
    }
    bundle = root / "packed"
    pack(root / "games", root / "records", bundle)
    dest = root / "mac-14s-flower.tar.gz"
    with tarfile.open(dest, "x:gz") as archive:
        for p in sorted(bundle.iterdir()):
            info = archive.gettarinfo(p, arcname=p.name)
            if p.name == "trial-decisions.zst" and digest(p) == digest(bundle / "parent-decisions.zst"):
                info.type = tarfile.LNKTYPE
                info.linkname = "parent-decisions.zst"
                info.size = 0
                archive.addfile(info)
            else:
                with p.open("rb") as data:
                    archive.addfile(info, data)
        for role in sides:
            p = root / (role + "-trace.json")
            archive.add(p, arcname=p.name)
    result["archive"] = {"file": dest.name, "bytes": dest.stat().st_size, "sha256": digest(dest)}
    public.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    measure(a.root.resolve(), a.output)
