"""Check each alternate arrow against its archived outgoing action, receipt and next pictures."""
import gzip
import json
from pathlib import Path
import tarfile

from qualify import OFFSETS


def check_steps(report, archive):
    with tarfile.open(archive) as source, gzip.open(source.extractfile("trial/turns.jsonl.gz"), "rt") as log:
        rows = list(map(json.loads, log))
    indices = {row["frame"]: i for i, row in enumerate(rows)}
    result = []
    for step in report["interventions"]:
        i = indices[step["frame"]]
        sent = rows[i]
        following = rows[i + 1]
        start = step["position"]
        target = start + OFFSETS[step["chosen"]]
        receipt = following["previous"]
        accepted = (sent["tool"] == "press_key" and sent["params"] == {"key": step["chosen"]}
                    and (sent.get("maze_tiles") or "").find("@") == start
                    and (sent.get("hud") or {}).get("battery") == step["charge"]
                    and receipt["ok"] is True and receipt["tool"] == sent["tool"]
                    and sent["frame"] < receipt["run_frame"] <= receipt["received_frame"] <= following["frame"]
                    and not any(receipt.get(k) for k in ("error", "notice", "replaced", "refused", "dropped")))
        landing = None
        for row in rows[i + 1:]:
            hud = row.get("hud")
            pos = (row.get("maze_tiles") or "").find("@")
            if hud and pos >= 0 and (pos != start or hud["floor"] != sent["hud"]["floor"]):
                reached = (target == pos and hud["floor"] == sent["hud"]["floor"]
                           or target == step["stairs"] and hud["floor"] == sent["hud"]["floor"] + 1)
                landing = dict(frame=row["frame"], seconds=row["seconds"], position=pos, reached=reached,
                               jpeg=row["image_sha256"], hud=hud)
                break
            if row["tool"] != "skip":
                break
        result.append(dict(frame=sent["frame"], seconds=sent["seconds"], proposed=step["proposed"],
                           chosen=step["chosen"], start=start, target=target, accepted=accepted,
                           jpeg=sent["image_sha256"], receipt=receipt, landing=landing))
    return result


if __name__ == "__main__":
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("score", type=Path)
    cli.add_argument("records", type=Path)
    args = cli.parse_args()
    print(json.dumps(check_steps(json.loads(args.score.read_bytes()), args.records), indent=2))
