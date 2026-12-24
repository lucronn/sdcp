"""Compare actual new live controls and cameras with the previous independent crash-free races."""

from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from range_results import HERE, read, save
from road_results import prepare, steering, unpack_archive
from camera_prefix import prefix
from mac_evidence import restore

OLDER = HERE.parent / "break-the-five-crash-loop"
ROAD = "corner2"


def pair(archives, prior_archives, source, kit):
    earlier = read(OLDER / "first-turn/measured-turn.json")["selected_attempts"][
        "mac-turn"
    ]
    intervention = read(OLDER / "first-turn/archives.json")[earlier.split("-", 1)[0]][
        "mac-turn"
    ]

    def primary(study):
        group = read(study / "measurements.json")["qualification"]["chosen"][ROAD]
        return read(study / "archives.json")[group][ROAD]

    current = primary(HERE)
    old = primary(OLDER)
    mac_now = read(HERE / "mac.json")["archive"]
    mac_old = read(OLDER / "mac-evidence.json")["archive"]
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for item, folder, src in (
            (old, "old-linux", prior_archives),
            (mac_old, "old-mac", prior_archives),
            (current, "linux", archives),
            (mac_now, "mac", archives),
            (intervention, "one-move", prior_archives),
        ):
            unpack_archive(item, src / item["asset"], tmp / folder)
        restore(tmp / "old-mac", tmp / "old-linux", old)
        restore(tmp / "mac", tmp / "linux", current)
        players = tmp / "players"
        prepare(players, source, kit, study=HERE)
        sys.path[:0] = [str(players / "trial"), str(kit)]
        archived = {
            "ubuntu_control": prefix(tmp / "old-linux" / (ROAD + "-release")),
            "ubuntu_clean": prefix(tmp / "one-move" / (ROAD + "-player")),
            "mac_clean": prefix(tmp / "old-mac" / (ROAD + "-release")),
        }
        if archived != read(HERE / "prior-cameras.json"):
            raise ValueError(
                "The registered candidate changed its earlier camera replies"
            )
        return dict(
            ubuntu_ordinary_vs_one_changed_move=steering(
                tmp / "linux" / (ROAD + "-trial"), tmp / "one-move" / (ROAD + "-player")
            ),
            mac_ordinary_vs_earlier_clean=steering(
                tmp / "mac" / (ROAD + "-trial"), tmp / "old-mac" / (ROAD + "-release")
            ),
            ubuntu_controls=steering(
                tmp / "linux" / (ROAD + "-release"),
                tmp / "old-linux" / (ROAD + "-release"),
            ),
            mac_controls=steering(
                tmp / "mac" / (ROAD + "-release"), tmp / "old-mac" / (ROAD + "-release")
            ),
            source_archives={
                row["asset"]: row["sha256"] for row in (intervention, mac_now, mac_old)
            },
            ubuntu_base_sha256=current["sha256"],
            prior_ubuntu_base_sha256=old["sha256"],
        )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("archives", type=Path)
    cli.add_argument("prior_archives", type=Path)
    cli.add_argument("source", type=Path)
    cli.add_argument("kit", type=Path)
    cli.add_argument("--write", action="store_true")
    a = cli.parse_args()
    result = pair(
        a.archives.resolve(),
        a.prior_archives.resolve(),
        a.source.resolve(),
        a.kit.resolve(),
    )
    if a.write:
        save(HERE / "related-cameras.json", result)
    elif result != read(HERE / "related-cameras.json"):
        raise ValueError("The cameras differ from the published comparison")
    for name, r in result.items():
        if isinstance(r, dict) and "differing_requests" in r:
            print(name, r["differing_requests"], r["differing_pictures"])
