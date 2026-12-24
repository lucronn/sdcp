"""Read the original final-five-second camera windows without expanding entire game archives."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from pack_pair import digest, zstd_members


def window(archive, expected, games, pictures, frames=range(11900, 12000, 4)):
    from agent import dungeon_scene

    if digest(archive) != expected:
        raise ValueError(f"Camera archive differs from its published digest: {archive}")
    names = {game + "/turns.jsonl": game for game in games}
    frames = tuple(frames)
    windows = {}
    with zstd_members(archive) as stream:
        for item in stream:
            name = item.name.removeprefix("./")
            if name not in names:
                continue
            data = stream.extractfile(item)
            rows = [row for row in map(json.loads, data) if row["frame"] in frames]
            if [row["frame"] for row in rows] != list(frames):
                raise ValueError(f"Incomplete or out-of-order final decisions in {name}")
            windows[names[name]] = rows
    if windows.keys() != set(games):
        raise ValueError("Missing original action log")

    requested = {(game, row["image_sha256"]) for game, rows in windows.items() for row in rows}
    keys = {key for _, key in requested}
    found = set()
    originals = set()
    pictures.mkdir(parents=True, exist_ok=True)
    with zstd_members(archive) as stream:
        for item in stream:
            path = Path(item.name)
            if len(path.parts) != 3 or path.parts[1] != "decision-pictures" or path.suffix != ".jpg":
                continue
            key = path.stem
            if key not in keys:
                continue
            if item.islnk():
                if Path(item.linkname).name != path.name:
                    raise ValueError(f"Archive link points at a different picture: {item.name}")
            elif item.isfile():
                data = stream.extractfile(item).read()
                if sha256(data).hexdigest() != key:
                    raise ValueError(f"Damaged archived JPEG: {key}")
                originals.add(key)
                dest = pictures / path.name
                if not dest.exists():
                    dest.write_bytes(data)
            else:
                raise ValueError(f"Unexpected picture member: {item.name}")
            found.add((path.parts[0], key))
    if requested - found or originals != keys:
        raise ValueError("An action refers to a missing picture")
    hud = {}
    for key in keys:
        raw = (pictures / (key + ".jpg")).read_bytes()
        if sha256(raw).hexdigest() != key:
            raise ValueError("The stored picture differs from the recorded turn")
        hud[key] = dungeon_scene(raw)[1]
    for game, rows in windows.items():
        for row in rows:
            picture = row["image_sha256"]
            measured = hud[picture]
            fields = ("floor", "nutrients", "score")
            if any(measured.get(k) != (row.get("hud") or {}).get(k) for k in fields):
                raise ValueError(f"Pictured counters differ from the action log at {game} frame {row['frame']}")
    return {game: [{"frame": r["frame"], "picture": r["image_sha256"], "tool": r["tool"],
                    "params": r["params"], "hud": hud[r["image_sha256"]]} for r in rows]
            for game, rows in windows.items()}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("source", "archive", "receipt", "pictures", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("games", nargs="+")
    a = p.parse_args()
    sys.path.insert(0, str(a.source.resolve()))
    manifest = json.loads(a.receipt.read_bytes())
    expected = manifest.get(a.archive.name, manifest)["sha256"]
    result = window(a.archive, expected, a.games, a.pictures)
    a.output.write_text(json.dumps(result, indent=2) + "\n")
