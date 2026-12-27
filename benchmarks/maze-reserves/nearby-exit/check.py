"""Verify the four-minute scorecards against the archived ledgers and pictured landings."""
from argparse import ArgumentParser
from collections import deque
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "repeated-walk"), str(HERE.parent / "visible-charge")]
from landings import check_steps
from outcomes import clean_receipt, read

MOVES = {"ArrowUp": -30, "ArrowDown": 30, "ArrowLeft": -1, "ArrowRight": 1}
ROLES = ("parent", "trial")


def neighbors(board, start):
    for key, offset in MOVES.items():
        end = start + offset
        if 0 <= end < len(board) and abs(start % 30 - end % 30) <= 1 and board[end] != "#":
            yield key, end


def clear_path(board, limit=None):
    """Independently bound the shortest path from the photographed player."""
    start = board.index("@")
    queue = deque([(start, [])])
    seen = {start}
    while queue:
        here, path = queue.popleft()
        if board[here] == ">":
            return path
        if len(path) == limit:
            continue
        for key, dest in neighbors(board, here):
            if board[dest] != "f" and dest not in seen:
                queue.append((dest, [*path, key]))
                seen.add(dest)
    return []


def empty_return(rows, index, proposed):
    """Confirm four alternating landings, ignoring still pictures."""
    history = []
    for i in range(index, -1, -1):
        cells, hud = rows[i]["maze_tiles"], rows[i].get("hud")
        if not cells or not hud or cells.count("@") != 1 or cells.count(">") != 1:
            break
        step = dict(position=cells.index("@"), stairs=cells.index(">"), charge=hud["battery"],
                    floor=hud["floor"], nutrients=hud["nutrients"])
        if not history or step != history[-1]:
            history.append(step)
        if len(history) == 4:
            break
    history.reverse()
    positions = [s["position"] for s in history]
    if len(positions) != 4 or positions[:2] != positions[2:] or history[-1]["charge"] <= 24:
        return None
    if any(a["charge"] - b["charge"] != 1 for a, b in zip(history, history[1:])):
        return None
    if len({(s["floor"], s["stairs"], s["nutrients"]) for s in history}) != 1:
        return None
    board = rows[index]["maze_tiles"]
    adjacent = dict(neighbors(board, positions[-1]))
    if adjacent.get(proposed) != positions[0] or board[positions[0]] != ".":
        return None
    if any(board[p] in "fb" for p in adjacent.values()):
        return None
    return history


def repeated_arrows(rows):
    """Count issued returns, including multiple replies during the same walk."""
    returns = []
    for index, row in enumerate(rows):
        if row["tool"] != "press_key":
            continue
        key = row["params"].get("key")
        if not empty_return(rows, index, key):
            continue
        path = clear_path(row["maze_tiles"])
        returns.append(dict(frame=row["frame"], floor=row["hud"]["floor"], key=key,
                            distance=len(path) or None, other_way=bool(path and path[0] != key)))
    return returns


def verify_turn(rows, event, observed):
    index = event["frame"] // 4 - 1
    history = empty_return(rows, index, event["proposed"])
    path = clear_path(rows[index]["maze_tiles"], limit=3)
    landing = observed.get("landing")
    confirmed = (history and history == event["history"] and history[-1]["position"] == event["position"]
                 and history[-1]["stairs"] == event["stairs"]
                 and path and path[0] == event["chosen"] != event["proposed"]
                 and observed["accepted"] and landing and landing["reached"])
    return dict(verified=bool(confirmed), clear_path=path, **observed)


def turns(files, role):
    with gzip.open(files.extractfile(role + "/turns.jsonl.gz")) as log:
        return [json.loads(s) for s in log]


def cross_host(mac, ubuntu):
    """Compare the actual moves and observed boards across two independent runs."""
    counts = {}
    with tarfile.open(mac) as left, tarfile.open(ubuntu) as right:
        for role in ROLES:
            pairs = list(zip(turns(left, role), turns(right, role), strict=True))
            assert all(a["frame"] == b["frame"] for a, b in pairs)
            counts[role] = dict(
                frames=len(pairs),
                same_jpeg=sum(a["image_sha256"] == b["image_sha256"] for a, b in pairs),
                same_board=sum(a.get("maze_tiles") == b.get("maze_tiles") for a, b in pairs),
                same_counters=sum(a.get("hud") == b.get("hud") for a, b in pairs),
                same_move=sum((a["tool"], a["params"]) == (b["tool"], b["params"]) for a, b in pairs),
            )
    return counts


def check_game(archive, role, card, day, seconds, notebook):
    with tarfile.open(archive) as files:
        def load(name):
            return json.load(files.extractfile(role + "/" + name))
        meta = load("audit.json")
        native, = load("gga_run_details.json")["per_game_results"]
        rows = turns(files, role)
        peak = max((r for r in rows if r.get("hud")), key=lambda r: r["hud"]["score"])
        raw = files.extractfile(role + "/" + meta["peak_image"]).read()
    assert sha256(raw).hexdigest() == peak["image_sha256"]
    expected = dict(frame=peak["frame"], seconds=peak["seconds"], sha256=peak["image_sha256"], **peak["hud"])
    assert expected == meta["pictured_peak"] == card["pictured_peak"]
    assert all(r["hud"]["floor"] * r["hud"]["nutrients"] == r["hud"]["score"] for r in rows if r.get("hud"))
    assert meta["notebook"] == card["notebook"] == notebook
    assert meta["pictured_date"] == day and meta["seed"] == native["seed"] == card["seed"]
    assert max(r["hud"]["score"] for r in rows if r["seconds"] < 200 and r.get("hud")) == card["peak_200"]
    acknowledged = sum(clean_receipt(b, a) and b["previous"]["run_frame"] <=
                       b["previous"]["received_frame"] <= b["frame"] for a, b in zip(rows, rows[1:]))
    cadence = native["cadence_stats"]
    valid = (meta["role"] == role and meta["clock_complete"] and meta["clean_inputs"] and card["complete"]
             and meta["game_s"] == native["elapsed_s"] == seconds
             and [r["frame"] for r in rows] == list(range(4, 20 * seconds, 4))
             and card["matched_actions"] == meta["matched_actions"] == native["steps"] == len(rows)
             and acknowledged == card["clean_acknowledgments"] == len(rows) - 1
             and native["picture_stats"]["drawn"] == 20 * seconds and native["status"] == "ok"
             and not any(cadence[k] for k in ("replaced", "refused", "dropped", "relaunches", "reloads"))
             and not native["render_stats"]["input_timeouts"])
    return rows, meta["opening"], bool(valid)


def review(archive, report, case, config):
    date, order = config["days"][case]
    assert report["date"] == date and report["order"] == order
    players = report["players"]
    rows = {}
    openings = {}
    complete = report["eligible"] and players["parent"]["seed"] == players["trial"]["seed"]
    for role in ROLES:
        pin = read(HERE / config["pins"][role])
        rows[role], openings[role], valid = check_game(
            archive, role, players[role], date, config["seconds"], pin["notebook"])
        complete = complete and valid
    complete = complete and openings["parent"] == openings["trial"]
    steps = check_steps(report, archive)
    checks = [verify_turn(rows["trial"], ev, seen)
              for ev, seen in zip(report["interventions"], steps, strict=True)]
    paired = list(zip(rows["parent"], rows["trial"], strict=True))
    fork = next((a["frame"] for a, b in paired if (a["tool"], a["params"]) != (b["tool"], b["params"])), None)
    prefix = next((i for i, (a, b) in enumerate(paired) if a["image_sha256"] != b["image_sha256"]), len(paired))
    assert prefix == report["matching_picture_prefix"]
    if fork:
        evidence = report["first_diversion"]
        before = rows["parent"][fork // 4 - 1]
        complete = (complete and prefix >= fork // 4 and bool(checks) and checks[0]["frame"] == fork
                    and before["tool"] == "press_key" and before["params"] == {"key": checks[0]["proposed"]}
                    and bool(evidence) and evidence["confirmed"] and evidence["frame"] == fork)
    else:
        complete = complete and prefix == len(paired) and not checks
    early = [players[name]["peak_200"] for name in ROLES]
    final = [players[name]["pictured_peak"]["score"] for name in ROLES]
    return dict(passed=bool(complete and all(c["verified"] for c in checks)), peak_200=early,
                peak_full=final, delta=final[1] - final[0], turns_per_player=len(paired),
                shared_pictures=prefix, first_change=fork, steps=checks,
                repeated_arrows={role: repeated_arrows(rows[role]) for role in ROLES})


def assess(assets):
    config = read(HERE / "study.json")
    index = read(HERE / "archives.json")
    boards = {}
    for label, source in index["pairs"].items():
        host, case = label.split("-")
        name = source["practice-records.tar.gz"]
        archive = assets / name
        assert sha256(archive.read_bytes()).hexdigest() == index["files"][name]["sha256"]
        boards[label] = review(archive, read(HERE / f"{label}.json"), case, config)
    main = boards["ubuntu-nov13"]
    tests = dict(all_boards=set(boards) >= {"ubuntu-" + c for c in config["days"]},
                 evidence=all(s["passed"] for s in boards.values()),
                 primary_gain=bool(main["steps"]) and main["delta"] > 0,
                 no_regression=all(s["delta"] >= 0 for s in boards.values()),
                 fresh_gain=any(boards["ubuntu-" + c]["delta"] > 0 for c in ("nov25", "nov26")))
    primary = [assets / index["pairs"][label]["practice-records.tar.gz"]
               for label in ("mac-nov13", "ubuntu-nov13")]
    return dict(roles=ROLES, boards=boards, checks=tests, gameplay_passed=all(tests.values()),
                nov13_cross_host=cross_host(*primary))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("assets", type=Path)
    print(json.dumps(assess(cli.parse_args().assets), indent=2))
