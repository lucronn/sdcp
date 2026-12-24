"""Restore the Mac camera logs using matching Ubuntu JPEGs and keep each different photo once."""

from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path
import os
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from measure import HERE, ROLES, audit, prepare, read, save, unpack_archive
from score import steering

ROAD = "corner2"
RECEIPTS = (
    "turns.jsonl",
    "packets.jsonl",
    "practice.json",
    "gga_run_details.json",
    "submission.parquet",
    "race-peak.jpg",
    "last-hud.json",
    "last-hud.jpg",
)


def digest(path):
    with path.open("rb") as src:
        return file_digest(src, "sha256").hexdigest()


def index(folder):
    return {
        p.stem: p
        for role in ROLES
        for p in (folder / (ROAD + "-" + role) / "pictures").glob("*.jpg")
    }


def pack(mac, linux, entry, dest):
    available = index(linux)
    with TemporaryDirectory(dir=dest.parent) as tmp:
        bundle = Path(tmp)
        extra = bundle / "extra"
        extra.mkdir()
        pictures = {}
        for name in ("host.json", "release-audit.json", "trial-audit.json"):
            (bundle / name).hardlink_to(mac / name)
        for role in ROLES:
            name = ROAD + "-" + role
            src = mac / name
            out = bundle / name
            out.mkdir()
            for filename in RECEIPTS:
                (out / filename).hardlink_to(src / filename)
            pictures[role] = []
            for photo in sorted((src / "pictures").glob("*.jpg")):
                k = photo.stem
                if digest(photo) != k or not re.fullmatch("[a-f0-9]{64}", k):
                    raise ValueError("Unverified Mac photograph")
                pictures[role].append(k)
                if k in available:
                    if available[k].read_bytes() != photo.read_bytes():
                        raise ValueError("Cross-host photo mismatch")
                elif not (extra / photo.name).exists():
                    (extra / photo.name).hardlink_to(photo)
        save(bundle / "pictures.json", pictures)
        save(bundle / "base.json", dict(sha256=entry["sha256"], asset=entry["asset"]))
        subprocess.run(
            ["tar", "--zstd", "-cf", dest, "-C", bundle, "."],
            check=True,
            env={**os.environ, "COPYFILE_DISABLE": "1"},
        )
    return dict(asset=dest.name, bytes=dest.stat().st_size, sha256=digest(dest))


def restore(mac, linux, entry):
    assert read(mac / "base.json") == dict(sha256=entry["sha256"], asset=entry["asset"])
    shared = index(linux)
    extra = {p.stem: p for p in (mac / "extra").glob("*.jpg")}
    assert not (shared.keys() & extra.keys())
    photos = read(mac / "pictures.json")
    assert set(photos) == set(ROLES)
    all_keys = set().union(*map(set, photos.values()))
    assert all_keys - shared.keys() == extra.keys()
    sources = {**shared, **extra}
    for key in all_keys:
        assert re.fullmatch("[a-f0-9]{64}", key) and digest(sources[key]) == key
    for role, names in photos.items():
        dest = mac / (ROAD + "-" + role) / "pictures"
        dest.mkdir()
        for key in names:
            (dest / (key + ".jpg")).hardlink_to(sources[key])
    return dict(
        unique_mac_jpegs=len(all_keys),
        shared_with_ubuntu=len(all_keys & shared.keys()),
        extra_jpegs=len(extra),
        unique_mac_jpeg_bytes=sum(sources[k].stat().st_size for k in all_keys),
        extra_jpeg_bytes=sum(p.stat().st_size for p in extra.values()),
    )


def check(archives, source, kit, mac=None):
    manifest = read(HERE / "archives.json")
    selected = "repeat" if ROAD in manifest.get("repeat", {}) else "first"
    baseline = manifest[selected][ROAD]
    published = HERE / "mac-evidence.json"
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        linux = root / "ubuntu"
        unpack_archive(baseline, archives / baseline["asset"], linux)
        assert all(read(linux / (role + "-audit.json"))["complete"] for role in ROLES)
        if mac is not None:
            item = pack(mac, linux, baseline, archives / "mac-corner2-delta.tar.zst")
        else:
            item = read(published)["archive"]
        restored = root / "mac"
        unpack_archive(item, archives / item["asset"], restored)
        storage = restore(restored, linux, baseline)
        host = read(restored / "host.json")
        assert (host["os"], host["machine"], host["order"]) == (
            "Darwin",
            "arm64",
            ["release", "trial"],
        )
        assert (
            host["stage"]["verified_files"] == 102
            and host["stage"]["notebook"] == read(HERE / "release.json")["notebook"]
        )
        players = root / "players"
        prepare(players, source, kit, study=HERE)
        audit(restored, ROAD, players, study=HERE)
        sys.path[:0] = [str(players / "release"), str(kit)]
        from swap_race_cameras import exchange

        swapped = exchange(
            linux / (ROAD + "-release"),
            restored / (ROAD + "-release"),
            players / "release",
        )
        from car_row_image import render

        render(
            swapped,
            linux / (ROAD + "-release"),
            restored / (ROAD + "-release"),
            HERE / "first-turn/eleven-pixels.png",
            mac is not None,
        )
        sys.path.insert(0, str(HERE / "first-turn"))
        from fractional_fill import evaluate

        fraction = evaluate(
            linux / (ROAD + "-release"),
            restored / (ROAD + "-release"),
            players / "release",
            kit,
        )
        if fraction != read(HERE / "first-turn/fractional-fill.json"):
            raise ValueError("Fractional fill or its replayed move changed")
        comparisons = {}
        for role in ROLES:
            race = ROAD + "-" + role
            row = read(restored / (role + "-audit.json"))
            assert row["book"] == read(HERE / "builds.json")[role]["notebook"]
            comparisons[role] = dict(
                audit=row, ubuntu_vs_mac=steering(linux / race, restored / race)
            )
        result = dict(
            archive=item,
            ubuntu=baseline["sha256"],
            host=host,
            storage=storage,
            roles=comparisons,
            mac_drivers=steering(
                restored / (ROAD + "-release"), restored / (ROAD + "-trial")
            ),
            pictured_reply_exchange=swapped,
        )
        if mac is not None:
            save(published, result)
        elif result != read(published):
            raise ValueError("Reconstructed cross-host measurement differs")
        return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("archives", "source", "kit"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--pack-mac", type=Path)
    args = cli.parse_args()
    result = check(
        args.archives.resolve(),
        args.source.resolve(),
        args.kit.resolve(),
        args.pack_mac,
    )
    print(
        result["storage"],
        {
            r: (v["audit"]["complete"], v["ubuntu_vs_mac"]["differing_pictures"])
            for r, v in result["roles"].items()
        },
    )
