"""Reproduce every camera count from the publicly released game archives."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from urllib.request import Request, urlopen

from common import CASES, HERE, OPTICS, PAIRED, SHORT, games, read

STUDIES = {
    "desktop": (OPTICS, ["mac-desktop-games", "ubuntu-desktop-games"]),
    "prepared": (OPTICS / "prepared", ["mac-prepared-games", "ubuntu-prepared-games"]),
    "serial": (
        SHORT,
        ["mac-games", "ubuntu-games", "repeat-a", "repeat-b", "repeat-c"],
    ),
    "paired": (
        PAIRED,
        ["mac-games", "serif", "serif-duplicate", "repeat-a", "repeat-b", "repeat-c"],
    ),
}


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def audit(root, kit):
    manifest = read(
        HERE.parents[1] / "submission-output/public-roster/hosted-linux/inputs.json"
    )
    for name, digest in manifest["files"].items():
        if sha256((kit / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Organizer source differs for {name}")
    sys.path.insert(0, str(kit))
    from kaggle_evaluation.core.relay import Client
    from camera_replay import verified_pictures

    serialize = Client().serialize_request
    report = []
    for family, (study, names) in STUDIES.items():
        pins = {
            role: read(path / "candidate.json")
            for role, path in (("previous", study.parent), ("trial", study))
        }
        release = read(study / "release.json")["release"]
        assets = read(study / "archives.json")
        if "assets" in assets:
            assets = {a["name"]: a for a in assets["assets"]}
        for name in names:
            base = root / family / name
            base.mkdir(parents=True, exist_ok=True)
            file = name + ".tar.gz"
            archive = base / file
            if not archive.exists():
                url = f"https://github.com/lucronn/sdcp/releases/download/{release}/{file}"
                with urlopen(
                    Request(url, headers={"User-Agent": "SDCP practice camera audit"}),
                    timeout=90,
                ) as response:
                    raw = response.read()
                if sha256(raw).hexdigest() != assets[file]["sha256"]:
                    raise ValueError(f"Unexpected bytes in {file}")
                archive.write_bytes(raw)
            assert sha256(archive.read_bytes()).hexdigest() == assets[file]["sha256"]
            records = base / "records"
            with tarfile.open(archive) as bundle:
                bundle.extractall(records, filter="data")
            cases = {k: v for k, v in CASES.items() if (records / k).is_dir()}
            assert cases
            games.score(
                records,
                base / "scored.json",
                fixtures=cases,
                builds=pins,
                headings=read(OPTICS / "headings.json"),
                kit=kit,
            )
            scores = read(base / "scored.json")
            for case in cases:
                for role, score in scores[case].items():
                    folder = records / case / role
                    seen = verified_pictures(folder, 20, serialize)
                    packets = read(folder / "pictures.json")
                    recent = {
                        round(s * 20) for packet in packets for s, _ in packet["recent"]
                    }
                    decisions = [p["frame"] for p in packets]
                    missing = sorted(set(range(1, 597)) - seen.keys())
                    assert score["pictures"] == len(seen) and score["decisions"] == len(
                        decisions
                    )
                    assert score["camera"].get("missing_frames", []) == missing
                    delayed = [
                        dict(frame=f, received=row["received"], jpeg=row["jpeg"])
                        for f, row in seen.items()
                        if f not in recent
                    ]
                    assert delayed == score["camera"].get("history_only", [])
                    rounds = [
                        dict(
                            level=r["level"],
                            cue=[[p["first"], p["last"], p["pads"]] for p in r["cues"]],
                            applied=[q["applied"] for q in r["answers"]],
                            echo=r["echo_frames"],
                        )
                        for r in score["camera"]["rounds"]
                        if r["completed"]
                    ]
                    report.append(
                        dict(
                            family=family,
                            archive=name,
                            case=case,
                            role=role,
                            source=assets[file]["sha256"],
                            wire_requests=len(packets),
                            recent=len(recent),
                            frames=len(seen),
                            history_only=delayed,
                            missing_frames=missing,
                            missing_decisions=sorted(
                                set(range(4, 597, 4)) - set(decisions)
                            ),
                            first_ms=score["first_reply_ms"],
                            first_point=score["first_point"],
                            next_decision=decisions[1],
                            rounds=score["rounds"],
                            clicks=score["clicks"],
                            witnesses=rounds,
                        )
                    )
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("work", "kit", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    save(args.output, audit(args.work.resolve(), args.kit.resolve()))
