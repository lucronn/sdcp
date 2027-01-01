"""Reconcile the recorded policy confirmations with original pictures and inputs."""

from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile


def reconcile(bundle, identity, output):
    sys.path.insert(0,str(bundle))
    from gpu_common import digest, pin, read, seal
    from panel import audit_pennants, flags, selection
    from score import ledger

    registration = read(pin(bundle/"registration.json",identity))
    for name, checksum in registration["bundle"].items():
        pin(bundle/name,checksum)
    source = output/"comparison.json"
    first = read(source)
    if first["registration"] != identity:
        raise ValueError("The original game set has a different fingerprint")
    result = {}
    for trial in registration["conditions"]:
        label = trial["label"]
        results = {}
        for arm in trial["order"]:
            folder = output/label/f"attempt-{first['matched_attempts'][label]}"/arm
            for file, expected in read(folder/"receipt.json")["files"].items():
                pin(folder/file,expected)
            old = first["games"][label][arm]
            original = audit_pennants(folder)
            if any(old[k] != v for k,v in original.items()):
                raise ValueError("The frozen original auditor disagrees with the existing result")
            turns = ledger(folder/"turns.jsonl")
            frames = read(folder/"frames.json")
            hints = original["hints"]
            if any(t["reply"].get("meta",{}).get("observed_pennant") for t in turns):
                raise ValueError("Passive report present. Reconcile the observer channels together.")
            with ZipFile(folder/"cameras.zip") as original_cameras:
                used = set()
                for j, event in enumerate(hints):
                    effective, expires = event["effective"], event["issue"]+16
                    stop = min(expires, hints[j+1]["issue"]) if j+1 < len(hints) else expires
                    possible = [row for row in turns if effective+2 <= row["frame"] <= stop]
                    for row in possible:
                        meta = row["reply"].get("meta",{})
                        proof = meta.get("pictured_pennant")
                        reason = meta.get("puzzle_transfer",{}).get("outcome")
                        if arm == "base" and reason in ("subset","frontier-proof","hint","no-proof","clear"):
                            claimed = None
                            channel = "left verified-hint wait before its timeout"
                        elif proof is not None:
                            if proof["acknowledgment_camera_frame"] != row["frame"]:
                                raise ValueError("The production metadata refers to a different camera")
                            claimed = set(proof["confirmed"])
                            channel = "production callback confirmation"
                        else:
                            continue
                        at = row["frame"]
                        photo = frames[str(at)]
                        jpeg = original_cameras.read(photo+".jpg")
                        if photo != row["camera"] or sha256(jpeg).hexdigest() != photo:
                            raise ValueError("A confirmation camera differs from the delivered picture")
                        hits = flags(jpeg) - set(event["before_flags"])
                        if len(hits) != 1 or (claimed is not None and claimed != hits):
                            if claimed is not None:
                                raise ValueError("An attached confirmation differs from the original pennant")
                            continue
                        event["confirmed"] = dict(frame=at,jpeg=photo,cell=min(hits),channel=channel)
                        used.add(at)
                        break
                emitted = {t["frame"] for t in turns if t["reply"].get("meta",{}).get("pictured_pennant")}
                if emitted - used:
                    raise ValueError("An emitted confirmation could not be matched to a verified hint")
            evidence = dict(original,hints=hints,verified_hints=sum("confirmed" in h for h in hints),
                            first_hint_confirmed=bool(hints and "confirmed" in hints[0]))
            results[arm] = old | evidence
            print(label,arm,old["raw"],evidence["verified_hints"],evidence["pictured_hints"],flush=True)
        result[label] = results
    reconciled = dict(first,games=result,selection=selection(result,registration["players"]),
                      original_comparison=digest(source),reconciler=digest(Path(__file__)),
                      correction="The optional observer was attached after the organizer server had captured its predict "
                                 "callback. Recheck production confirmations against original frames and delivered "
                                 "hint programs. For the exact base, use the normal post-hint branch within its "
                                 "unexpired confirmation window and verify the newly pictured flag independently.")
    seal(output/"comparison-reconciled.json",reconciled)
    print(reconciled["selection"],flush=True)


if __name__ == "__main__":
    directory, expected, result = sys.argv[1:]
    reconcile(Path(directory).resolve(),expected,Path(result).resolve())
