"""Check one genuine two-witness approach and its reserve limits in the frozen notebook."""

from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import sys


def check(runtime, ledger, earlier):
    ids = json.loads((Path(__file__).parent / "identity.json").read_bytes())
    assert (
        sha256((runtime / "agent.py").read_bytes()).hexdigest()
        == ids["candidate_agent"]
    )
    sys.path[:0] = [str(runtime), str(earlier)]
    from agent import MazeRoomMemory
    from replay import replay

    def seen(missing=None):
        _, memory = replay(MazeRoomMemory, ledger, missing=missing, stop=8760)
        return memory.arrivals

    measurements = {}
    for reserve in (None, 28, 29, 30, 31, 32, 34):
        flowers = seen()
        board = flowers.landing.now.board
        key = flowers.route(board, "ArrowUp", reserve)
        if reserve in (30, 31):
            assert flowers.reserve_offer[3:5] == (31, 29)
            assert flowers.reserve_offer[5:] == (39, reserve)
        else:
            assert flowers.reserve_offer is None
        assert (key == "ArrowRight") == (reserve is None or reserve <= 31)
        measurements[str(reserve)] = key

    flowers = seen()
    board = flowers.landing.now.board
    frame = flowers.landing.now.frame
    assert flowers.route(board, "ArrowUp", 31) == "ArrowRight"
    flowers.issued(frame, "ArrowUp")
    assert not flowers.reserve_attempts
    assert flowers.route(board, "ArrowUp", 31) == "ArrowRight"
    flowers.issued(frame - 4, "ArrowRight")
    assert not flowers.reserve_attempts
    assert flowers.route(board, "ArrowUp", 31) == "ArrowRight"
    flowers.issued(frame, "ArrowRight")
    assert len(flowers.reserve_attempts) == 1
    assert flowers.route(board, "ArrowUp", 31) is None
    assert flowers.route(board, "ArrowUp", 29) == "ArrowRight"

    capped = seen()
    capped.landing = capped.landing._replace(now=capped.landing.now._replace(charge=48))
    assert capped.route(board, "ArrowUp", 46) is None
    stranded = seen()
    stranded.landing = stranded.landing._replace(
        now=stranded.landing.now._replace(charge=2)
    )
    assert stranded.route(board, "ArrowUp", 1) is None
    for missing in (1604, 1608, 1612, 6148, 6152, 6156, 8756, 8760):
        tracker = seen(missing)
        assert tracker.route(board, "ArrowUp", 31) is None
    ambiguous = seen()
    ident = ambiguous.identity("ArrowUp")
    a, b = ambiguous.history[ident]
    for wrong in ((a[0], b[1], b[2]), (b[0], b[1], None), (b[0], b[1], "ArrowLeft")):
        ambiguous.history[ident] = deque((a, wrong), maxlen=2)
        assert ambiguous.route(board, "ArrowUp", 31) is None
    full = seen()
    full.reserve_attempts.update(range(32))
    assert full.route(board, "ArrowUp", 31) is None
    return dict(
        frame=frame,
        witnesses=[a[1], b[1]],
        ordinary_exit=31,
        miss_exit=29,
        conditional_exit=39,
        choices_by_reserve=measurements,
        missing_receipts_tested=8,
        cap_checked=True,
        one_matching_issued_attempt=True,
    )


if __name__ == "__main__":
    print(json.dumps(check(*(Path(p).resolve() for p in sys.argv[1:])), indent=2))
