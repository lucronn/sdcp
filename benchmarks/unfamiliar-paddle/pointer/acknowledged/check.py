"""Reconcile the two live mouse games, including every image and removed command."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from measure import linux_digits, measure
from boards import digits
from check_external import contents


def check(old_path, new_path, host="mac"):
    ids = json.loads((HERE / "identity.json").read_bytes())
    labels = linux_digits() if host == "linux" else digits()
    old, old_frames, old_actions = measure(old_path, "mouse", "baseline", labels, ids)
    new, new_frames, new_actions = measure(new_path, "mouse", "trial", labels, ids)
    old_log = contents(old_path)
    history = json.loads(old_log["pictures.json"])
    rows = [json.loads(line) for line in old_log["turns.jsonl"].splitlines()]
    removed = []
    for packet, row, before, after in zip(history, rows, old_actions, new_actions, strict=True):
        if before == after:
            continue
        frame, tool, params = before
        assert tool == "move" and after == [frame, "skip", {}]
        receipt = row["previous"]
        assert receipt["ok"] and receipt["tool"] == "move" and not receipt.get("replaced") and not receipt.get("dropped")
        assert packet["held"]["pointer"] == [params["x"], params["y"]]
        removed.append(dict(frame=frame, seconds=packet["seconds"], acknowledged_pointer=packet["held"]["pointer"]))
    checks = dict(same_seed=old["seed"] == new["seed"], same_opening=old["opening"] == new["opening"],
                  identical_pictures=old_frames == new_frames and len(old_frames)==596,
                  all_turns=old["turns"]==new["turns"]==149,
                  no_input_errors=not any(r[k] for r in (old,new) for k in ("dropped","refused","replaced")),
                  five_or_fewer_moves=new["tools"].get("move",0)<=5 and old["tools"].get("move")==8,
                  same_return=old["returns"]==new["returns"]==[20.6],
                  same_clear=old["clears"]==new["clears"]==[26.8] and old["lost"]==new["lost"]==[])
    return dict(host=host, parent=ids["parent"], candidate=ids["candidate"], checks=checks, passed=all(checks.values()),
                old_tools=old["tools"], new_tools=new["tools"], verified_pictures=len(new_frames), removed=removed)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", choices=("mac", "linux"), default="mac")
    host = parser.parse_args().host
    parent = HERE.parent / "qualified" / host / "trial-mouse.tar.xz"
    trial = HERE / ("linux/trial-mouse.tar.xz" if host == "linux" else "trial-mouse.tar.xz")
    print(json.dumps(check(parent, trial, host), indent=2))
