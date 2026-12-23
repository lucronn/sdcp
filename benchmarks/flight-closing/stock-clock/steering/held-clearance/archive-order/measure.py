"""Compare first appearance with digest order on the published camera archives."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
HELD = HERE.parent
STEERING = HELD.parent
sys.path.insert(0, str(HELD))
sys.path.insert(0, str(STEERING.parents[1]))
from pack import GAMES, RECEIPTS, verify_extracted, write_archive
from verify import digest, fetch

COHORTS = {
    "calibration-ef": GAMES,
    "clearance-cd": ("fresh-c-released", "fresh-c-clearance", "fresh-d-released", "fresh-d-clearance"),
    "earlier-turn": ("stock-released", "stock-turn", "fresh-released", "fresh-turn"),
}
ASSETS = (
    (HELD / "downloads.json", "held-clearance-cameras.tar.zst", GAMES),
    (STEERING / "clearance/downloads.json", "live-clearance-cameras.tar.zst", COHORTS["clearance-cd"]),
    (STEERING / "downloads.json", "flight-steering-cameras.tar.zst", ("stock-released",)),
    (STEERING / "reserves/loss-downloads.json", "reserve-loss-cameras.tar.zst", ("fresh-released",)),
    (STEERING / "before-loss/downloads.json", "before-loss-cameras.tar.zst", ("stock-turn", "fresh-turn")),
)


def measure(root, work, games):
    source = {}
    for game in games:
        folder = root / game
        for path in [*(folder / "decision-pictures").iterdir(), *(folder / name for name in RECEIPTS)]:
            source[path.relative_to(root).as_posix()] = digest(path)

    sizes = {}
    for order in ("digest", "time"):
        with TemporaryDirectory(dir=work) as directory:
            scratch = Path(directory)
            archive = scratch / "cameras.tar.zst"
            stats = write_archive(root, archive, True, games, order)
            restored = scratch / "restored"
            restored.mkdir()
            subprocess.run(["tar", "-xf", archive, "-C", restored], check=True)
            files = {f.relative_to(restored).as_posix(): digest(f) for f in restored.rglob("*") if f.is_file()}
            if files != source:
                raise ValueError(f"Restored paths or bytes differ in {order} order on {games}")
            verify_extracted(restored, stats, games)
            sizes[order] = stats["compressed_bytes"]

    saved = sizes["digest"] - sizes["time"]
    manifest = json.dumps(sorted(source.items()), separators=(",", ":")).encode()
    return {
        "camera_paths": stats["camera_paths"],
        "unique_pictures": stats["unique_pictures"],
        "receipt_paths": len(games) * len(RECEIPTS),
        "verified_path_manifest_sha256": sha256(manifest).hexdigest(),
        "digest_order_bytes": sizes["digest"],
        "time_order_bytes": sizes["time"],
        "saved_bytes": saved,
        "saving_percent": round(100 * saved / sizes["digest"], 3),
        "meets_three_percent": 100 * saved >= 3 * sizes["digest"],
    }


def study(cache):
    cache.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=cache) as temp:
        root = Path(temp)
        for manifest, name, members in ASSETS:
            expected = json.loads(manifest.read_bytes())[name]["sha256"]
            asset = fetch(cache, "flight-visible-position-trials", name, expected)
            subprocess.run(["tar", "-xf", asset, "-C", root, *members], check=True)
        cohorts = {name: measure(root, root, games) for name, games in COHORTS.items()}
    return {
        "system": platform.system(),
        "python": platform.python_version(),
        "zstd": subprocess.check_output(["zstd", "--version"], text=True).strip(),
        "cohorts": cohorts,
        "accept_time_order": all(cohorts[name]["meets_three_percent"] for name in ("clearance-cd", "earlier-turn")),
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--check", type=Path, help="Verify a recorded study across zstd versions")
    args = parser.parse_args()
    result = study(args.cache.resolve())
    print(json.dumps(result, indent=2), flush=True)
    if args.check:
        reference = json.loads(args.check.read_bytes())
        for name, row in result["cohorts"].items():
            for field in ("camera_paths", "unique_pictures", "receipt_paths", "verified_path_manifest_sha256", "meets_three_percent"):
                if row[field] != reference["cohorts"][name][field]:
                    raise ValueError(f"{name} did not reproduce {field}")
        if result["accept_time_order"] != reference["accept_time_order"]:
            raise ValueError("The acceptance decision changed")
