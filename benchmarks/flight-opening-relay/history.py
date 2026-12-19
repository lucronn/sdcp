"""Read the opening cash-game click and its next organizer receipt from archived circuits."""
import gzip
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAME = "asteroid_capitalist"
CASES = [
    ("Linux", "maze-flower-rescue/linux-circuit"),
    ("Linux", "maze-flower-rescue/linux-one-thread"),
    ("Linux", "maze-flower-rescue/scheduled-circuit"),
    ("Linux", "maze-next-refill/linux-circuit"),
    ("Linux", "maze-next-refill/linux-control"),
    ("Linux", "maze-startup-strip/linux-circuit"),
    ("Mac", "maze-flower-rescue/mac-circuit"),
    ("Mac", "maze-startup-strip/mac-circuit"),
]


def opening(rows, receipt, official):
    first, following = rows[:2]
    assert official["game_id"] == receipt["game"] == GAME
    assert official["status"] == "ok" and official["seed"] == receipt["seed"]
    assert official["steps"] == receipt["steps"] == len(rows)
    assert official["elapsed_s"] == receipt["game_s"] == 30
    assert receipt["practice_date"] == "2026-07-23"
    assert first["frame"] == first["grid_frames"] == 4 and first["fps"] == 20
    assert first["seconds"] == .2
    sent = following["previous"]
    assert sent["ok"] and sent["tool"] == first["tool"] and sent["frame"] == following["frame"]
    assert not any(sent.get(k) for k in ("error", "replaced", "dropped", "notice"))
    assert first["frame"] < sent["run_frame"] <= sent["received_frame"] <= following["frame"]
    # The two clocks are rounded independently and span slightly different code.
    assert abs(sent["wall_latency_s"] * 1000 - first["relay_ms"]) < 10
    missing = list(range(8, following["frame"], 4))
    gaps = [g for g in receipt["decision_grid"]["gap_receipts"] if g["issued_frame"] == 4]
    assert bool(missing) == bool(gaps) and len(gaps) <= 1
    if gaps:
        gap = gaps[0]
        assert gap["next_frame"] == following["frame"]
        assert gap["run_frame"] == sent["run_frame"] and gap["received_frame"] == sent["received_frame"]
        assert sum(gap[k] for k in ("already_rendered", "wall_clock_only", "unresolved")) == len(missing)
    grid = set(range(4, 600, 4))
    frames = [r["frame"] for r in rows]
    assert frames == sorted(set(frames)) and set(frames) <= grid
    return dict(seed=receipt["seed"], opening_sha256=first["image_sha256"], menu_seen=first.get("menu", False),
                tool=first["tool"], params=first["params"],
                relay_ms=first["relay_ms"], run_frame=sent["run_frame"], received_frame=sent["received_frame"],
                next_frame=following["frame"], missed_after_first_click=missing,
                grid_accounting=gaps[0] if gaps else None, delivered=len(rows),
                missing_in_game=sorted(grid.difference(frames)))


def compare():
    hashes = {host: sha256((HERE / (host.lower() + "-opening.jpg")).read_bytes()).hexdigest()
              for host in ("Mac", "Linux")}
    evidence = []
    for host, case in CASES:
        data = json.loads(gzip.decompress((HERE.parent / case / "circuit.json.gz").read_bytes()))
        assert data["date"] == "2026-07-23" and data["order"] == ["off_line", "blarglike", "cavebots", GAME]
        item = data["games"][GAME]
        summary = opening(item["turns"], item["receipt"], next(g for g in data["official"] if g["game_id"] == GAME))
        assert summary["opening_sha256"] == hashes[host] and summary["menu_seen"]
        assert (summary["tool"], summary["params"]) == ("click", {"x": 796, "y": 628})
        evidence.append(dict(host=host, circuit=case, notebook=data["notebook"], **summary))
    slow = next(r for r in evidence if r["circuit"] == "maze-startup-strip/linux-circuit")
    assert slow["missing_in_game"] == slow["missed_after_first_click"] == list(range(8, 156, 4))
    return evidence


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
