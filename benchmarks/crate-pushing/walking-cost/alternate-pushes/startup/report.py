"""Re-score both cameras and every clock from the archived pairs, including incomplete turns."""
import argparse
from hashlib import sha256
from pathlib import Path
from statistics import median
import tarfile
from tempfile import TemporaryDirectory

from run import PAIRS, ROLES, TARGETS, lines, measure_pair, read_json, write


def clock_medians(rows):
    return {role:{metric:median(pair["runs"][role]["first"][metric] for pair in rows)
                  for metric in ("cpu_ms", "agent_wall_ms", "reply_ms")} for role in ROLES}


def first_different_key(root, pair):
    case = pair.split("-")[0]
    pressed = []
    for role in ROLES:
        turns = lines(root / f"{case}-{role}" / "turns.jsonl")
        pressed.append([{"key": row["key"], "frame": row["frame"], "picture": row["image_sha256"],
                         "preceding_picture": turns[i-1]["image_sha256"] if i else None,
                         "preceding_receipt": row["previous"]} for i,row in enumerate(turns) if row["key"]])
    for i in range(max(map(len, pressed))):
        rows = [seq[i] if i < len(seq) else None for seq in pressed]
        if any(row is None for row in rows) or rows[0]["key"] != rows[1]["key"]:
            return {"press_number": i+1, **dict(zip(ROLES, rows))}
    return None


def summarize(archives, host):
    pairs = PAIRS if host == "ubuntu" else [name for name in PAIRS if name.endswith("-1")]
    comparisons = {}
    prep = {role:[] for role in ROLES}
    for pair in pairs:
        raw = archives / (pair + ".tar.gz")
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with tarfile.open(raw) as packed:
                packed.extractall(root,filter="data")
            measured = measure_pair(root, pair)
            saved = read_json(root / "result.json")
            order = saved.pop("order")
            assert saved == measured and sorted(order) == sorted(ROLES)
            difference = first_different_key(root, pair)
            assert measured["matching_keys"] == (difference is None)
            measured["first_different_key"] = difference
            clocks = read_json(root / "startup-clocks.json")
            for role in ROLES:
                samples = clocks[role]
                assert len(samples) == 3 and all(row["construction"]["cpu_ms"] > 0 for row in samples)
                prep[role].extend(samples)
            measured.update(order=order, archive_sha256=sha256(raw.read_bytes()).hexdigest())
            comparisons[pair] = measured
    boards = {}
    for case in (*TARGETS, "153", "mirrored"):
        rows = [r for p,r in comparisons.items() if p.split("-")[0] == case]
        timing = clock_medians(rows)
        cpu_gain = 1 - timing["candidate"]["cpu_ms"] / timing["previous"]["cpu_ms"]
        full = {role:sum(r["runs"][role]["replies"] == 149 and r["runs"][role]["frames"] == 596
                         and not r["runs"][role]["missing_frames"] for r in rows) for role in ROLES}
        wins = {role:sum(bool(r["runs"][role]["win"]) for r in rows) for role in ROLES}
        matched = sum(r["matching_keys"] for r in rows)
        recovered = [r["pair"] for r in rows if r["runs"]["previous"]["missing_frames"]
                     and not r["runs"]["candidate"]["missing_frames"] and r["matching_keys"]
                     and r["runs"]["candidate"]["win"]]
        boards[case] = dict(pairs=len(rows), medians=timing, cpu_reduction=cpu_gain, complete_grids=full,
                            wins=wins, matching_key_sequences=matched, recovered_pairs=recovered,
                            registered_target_met=all(r["runs"][role]["first"]["frame"] == 4 for r in rows for role in ROLES)
                            and cpu_gain >= .25 and full["candidate"] == wins["candidate"] == matched == len(rows))
    startup = {role:{part:{metric:median(r[part][metric] for r in samples) for metric in ("cpu_ms", "wall_ms")}
                     for part in ("import", "construction")} for role,samples in prep.items()}
    return dict(host=host, pairs=comparisons, boards=boards, startup_medians=startup,
                target_thresholds_met=all(boards[c]["registered_target_met"] for c in TARGETS))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", choices=["mac", "ubuntu"])
    parser.add_argument("archives", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = summarize(args.archives,args.host)
    write(args.output, report)
    for case,b in report["boards"].items():
        print(case, b["medians"], b["complete_grids"], b["recovered_pairs"])
