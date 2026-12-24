"""Measure the extra compressed storage for each native Mac recording with its public base retained."""

from argparse import ArgumentParser
import json

from qualification import HERE, read


def measure(study=HERE):
    before = read(study.parent / "january-repeats.json")
    base_sha = before["camera_archives"][0]
    selection = read(study / "qualification.json")
    audited = read(study / "reconstruction.json")
    entries = {}
    for attempt in selection["attempts"]["january"]:
        path = study / "native" / attempt / "january"
        host = read(path / "host.json")
        full = read(path / "archive.json")
        receipt = read(path / "receipt.json")
        audit = audited[attempt + "/january"]
        delta = host["delta"]
        if not (
            host["os"] == "Darwin"
            and host["reference"] == base_sha
            and full["sha256"] == audit["sha256"] == receipt["sha256"]
            and audit["checked_reads"] == 2
            and audit["scores_match"]
            and receipt["delta_asset"]
            and receipt["release_asset"]
            and delta["bytes"] > 0
            and full["bytes"] == full["compressed_bytes"]
        ):
            raise ValueError("Missing verified native recording or reference")
        reused = sum(role["reused_pictures"] for role in host["cameras"].values())
        changed = sum(role["new_pictures"] for role in host["cameras"].values())
        if reused + changed != full["camera_paths"]:
            raise ValueError("Unaccounted original camera files")
        entries[attempt] = {
            "independent_recording": {
                "bytes": full["bytes"],
                "sha256": full["sha256"],
                "asset": full["asset"],
            },
            "incremental_recording": delta,
            "reused_picture_paths": reused,
            "new_picture_paths": changed,
            "incremental_bytes_saved": full["bytes"] - delta["bytes"],
            "incremental_reduction_percent": round(
                100 * (1 - delta["bytes"] / full["bytes"]), 3
            ),
        }
    return {"required_base_sha256": base_sha, "attempts": entries}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    result = measure()
    out = HERE / "camera-storage.json"
    if args.write:
        out.write_text(json.dumps(result, indent=2) + "\n")
    elif read(out) != result:
        raise ValueError("The storage comparison differs")
    print(json.dumps(result, indent=2))
