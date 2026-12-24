"""Run the same target pair on the Mac in reverse order using the pinned local kit and source."""

from argparse import ArgumentParser
from hashlib import sha256
import os
from pathlib import Path
import platform

from measure import HERE, HEALTH, prepare, read, save
from pair import capture


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("root", "source", "kit"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--study", type=Path, default=HERE)
    args = cli.parse_args()
    study = args.study.resolve()
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise ValueError("This replication is for the native Apple Silicon runtime")
    kit_pins = read(
        HEALTH.parent / "submission-output/public-roster/hosted-linux/inputs.json"
    )
    os.environ["SDCP_CLEARANCE_STUDY"] = study.name

    def build(root, study):
        prepare(root, args.source.resolve(), args.kit.resolve(), study=study)
        save(
            root / "stage.json",
            dict(
                sdk_commit=kit_pins["commit"],
                verified_files=len(kit_pins["files"]),
                game_assets=sum(k.startswith("assets/") for k in kit_pins["files"]),
                source=sha256(args.source.read_bytes()).hexdigest(),
                notebook=sha256((root / "release.ipynb").read_bytes()).hexdigest(),
                agent=sha256((root / "release/agent.py").read_bytes()).hexdigest(),
            ),
        )

    capture(
        args.root.resolve(),
        "corner2",
        study=study,
        courses={"corner2": (523103, 120, "release")},
        runner=HEALTH / "racing-side-clearance/courses.py",
        audit=True,
        builder=build,
        order=["release", "trial"],
    )
