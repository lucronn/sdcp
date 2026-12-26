"""Replay a Mac practice notebook's own camera and verify its accepted battery steps."""

from argparse import ArgumentParser
from pathlib import Path
import sys

from outcomes import HERE, QUAL, TEN_MINUTES, pickups, read, save


def check(folder, package, kit, audit_dir, output, *, previous=False):
    sys.path[:0] = [str(TEN_MINUTES), str(QUAL), str(package / "installed"), str(kit)]
    from audit import audit
    from opening_evidence import opening_after_first_arrow

    # The older camera replay imports its own measure.py from shared-arrow.
    sys.modules.pop("measure", None)
    manifest = package / "package.json"
    build = read(manifest)
    if previous:
        assert build["notebook"] == read(HERE / "release.json")["notebook"]
    clock = read(folder / "practice.json")["minutes"] * 60
    assert int(clock) == clock
    audit(
        "parent" if previous else "trial",
        package / "installed",
        kit,
        folder,
        audit_dir,
        expected_seconds=int(clock),
        day="2035-11-12",
        pins=build,
        opening_reader=opening_after_first_arrow,
    )
    a = read(audit_dir / "audit.json")
    events = [] if previous else pickups(folder, package, kit, manifest_path=manifest)
    save(
        output,
        dict(
            notebook=build["notebook"],
            source=build["source"],
            seconds=a["game_s"],
            decisions=a["delivered"],
            matched=a["matched_actions"],
            complete=a["clock_complete"],
            clean=a["clean_inputs"],
            opening=a["opening"],
            peak=a["pictured_peak"],
            events=events,
        ),
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("folder", "package", "kit", "audit_dir", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--previous", action="store_true")
    a = cli.parse_args()
    check(
        *(v.resolve() for v in (a.folder, a.package, a.kit, a.audit_dir, a.output)),
        previous=a.previous,
    )
