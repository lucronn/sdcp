"""Compare one maze reply and its organizer acknowledgement across four Linux games."""
import gzip
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CIRCUITS = (
    ("4,266-point trial", "maze-intercept-exit/linux-circuit"),
    ("previous flower trial, one renderer thread", "maze-flower-rescue/linux-one-thread"),
    ("score-strip trial", "maze-startup-strip/linux-circuit"),
    ("selected notebook", "maze-next-refill/linux-control"),
)


def compare():
    picture = sha256((HERE / "linux-frame-512.jpg").read_bytes()).hexdigest()
    histories = []
    outcomes = []
    for title, directory in CIRCUITS:
        archive = HERE.parent / directory / "circuit.json.gz"
        circuit = json.loads(gzip.decompress(archive.read_bytes()))
        game = circuit["games"]["blarglike"]
        receipt = game["receipt"]
        turns = game["turns"]
        assert circuit["date"] == receipt["practice_date"] == "2026-07-23"
        index = next(i for i, turn in enumerate(turns) if turn["frame"] == 512)
        move, following = turns[index:index + 2]
        assert move["image_sha256"] == picture and move["image_bytes"] == (HERE / "linux-frame-512.jpg").stat().st_size
        assert (move["tool"], move["params"]) == ("press_key", {"key": "ArrowRight"})
        ack = following["previous"]
        assert ack["ok"] and ack["tool"] == move["tool"] and ack["run_frame"] == 514
        assert ack["frame"] == following["frame"]
        assert abs(ack["wall_latency_s"] * 1000 - move["relay_ms"]) <= 0.501
        gaps = [g for g in receipt["decision_grid"]["gap_receipts"] if g["issued_frame"] == 512]
        missing = list(range(516, following["frame"], 4))
        if missing:
            assert len(gaps) == 1
            gap = gaps[0]
            assert gap["next_frame"] == following["frame"] and gap["received_frame"] == ack["received_frame"]
            assert gap["wall_clock_only"] == len(missing) and gap["already_rendered"] == gap["unresolved"] == 0
            assert gap["wall_limit_ms_range"] == [150.0, 150.0]
        else:
            assert not gaps
        histories.append([(r["frame"], r["image_sha256"], r["tool"], r["params"]) for r in turns])
        outcomes.append(dict(circuit=title, notebook=circuit["notebook"], decisions=len(turns),
                             relay_ms=move["relay_ms"], received_frame=ack["received_frame"],
                             next_frame=following["frame"], missing_after=missing))
    assert histories[0] == histories[1] and len(histories[0]) == 148
    return dict(frame=512, jpeg=picture, action={"press_key": "ArrowRight"},
                matching_pictures_and_actions_in_first_two_games=len(histories[0]), outcomes=outcomes)


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
