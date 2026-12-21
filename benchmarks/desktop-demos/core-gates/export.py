"""Extract the six public measurements from the retained Linux result files."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
GATES = HERE.parents[1] / "flood-input-recovery/gates.json"
FIELDS = (
    (
        "guest.wlroots",
        "snapshot_saved",
        "restored_render.disk",
        "restored_render.memory",
        "restored_render.frame_progress_markers",
        "restored_render.liveness_seconds",
    ),
    (
        "checks.geometry.display",
        "checks.geometry.packets",
        "checks.geometry.lifecycle_ids",
        "checks.idle.packets",
        "checks.idle.max_gap_ms",
        "checks.flat.region_count",
    ),
    (
        "checks.absolute.click.actual_events",
        "checks.absolute.click.endpoint_error",
        "checks.absolute.retry_no_duplicate",
        "checks.relative.click.actual_events",
        "checks.relative.click.endpoint_error",
        "checks.relative.retry_no_duplicate",
        "checks.keyboard.key_press.emitted_events",
        "checks.keyboard.type_text.emitted_events",
        "checks.keyboard.retry_no_duplicate",
    ),
    (
        "checks.main.profile",
        "checks.main.findings.0.kind",
        "checks.main.findings.1.kind",
        "checks.main.findings.2.kind",
        "checks.main.replay_matches",
        "checks.main.negative_control",
    ),
    (
        "checks.active.no_request_seconds",
        "checks.active.no_request_metrics",
        "checks.active.final_metrics.acquires",
        "checks.active.final_metrics.releases",
        "checks.active.max_frame_bytes",
        "checks.active.packets",
    ),
    (
        "main.call_count",
        "main.crop_count",
        "main.findings.0.kind",
        "main.findings.1.kind",
        "main.findings.2.kind",
        "main.replay_matches",
        "live_restore.report_survived_restore",
    ),
)


def field(source, path):
    for part in path.split("."):
        source = source[int(part) if isinstance(source, list) else part]
    return source


def collect(archive):
    expected = {row["sha256"]: row for row in json.loads(GATES.read_bytes())}
    receipts = {}
    for path in archive.glob("phase*/result.json"):
        raw = path.read_bytes()
        digest = sha256(raw).hexdigest()
        if digest in expected:
            receipts[expected[digest]["phase"]] = (digest, json.loads(raw))
    prior = []
    for phase, fields in enumerate(FIELDS, 1):
        if phase not in receipts:
            raise ValueError(
                f"No original receipt with the published digest for phase {phase}"
            )
        digest, data = receipts[phase]
        prerequisites = [
            (r["phase"], r["manifest_sha256"]) for r in data["prerequisites"]
        ]
        if (
            data["phase"] != phase
            or data["exit_code"] != 0
            or prerequisites != prior
            or data["profile"]["accelerator"] != "kvm"
            or data["profile"]["host_os"] != "Linux"
        ):
            raise ValueError(
                f"Unexpected runtime or predecessor receipts for phase {phase}"
            )
        yield dict(
            phase=phase,
            gate=f"tests/verify_phase_{phase}.sh",
            exit_code=data["exit_code"],
            source_sha256=data["source"]["sha256"],
            receipt_sha256=digest,
            prerequisite_receipts=[h for _, h in prior],
            accelerator=data["profile"]["accelerator"],
            graphics=data["profile"]["graphics"],
            measurements={k: field(data, k) for k in fields},
        )
        prior.append((phase, digest))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "archive",
        type=Path,
        help="Directory containing the six archived phase result directories",
    )
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    reports = list(collect(args.archive))
    for report in reports:
        path = HERE / f"phase-{report['phase']}.json"
        if args.check:
            if report != json.loads(path.read_bytes()):
                raise SystemExit(
                    f"Published measurements differ from the original receipt: {path.name}"
                )
        else:
            path.write_text(json.dumps(report, indent=2) + "\n")
    print(
        f"{len(reports)} Linux KVM scorecards {'verified' if args.check else 'written'}"
    )
