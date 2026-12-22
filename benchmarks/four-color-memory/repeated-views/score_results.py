"""Recompute the paired CPU, pictured Simon rounds, and stock-game comparisons."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "sequences"
sys.path.insert(0, str(PREVIOUS))
from score import GAMES, clock_clean, compare_circuits, read_circuit, score
sys.path.remove(str(PREVIOUS))


def read(path):
    return json.loads(path.read_bytes())


def cpu_times(root):
    order = read(root/"order.json")
    expected_order = []
    boards = {}
    for index, case in enumerate("abc"):
        for rep in range(10):
            roles = ("release", "trial") if (index+rep) % 2 == 0 else ("trial", "release")
            expected_order.extend(f"{case}-{rep}-{role}" for role in roles)
        stats = {}
        traces = {}
        for role in ("release", "trial"):
            traces[role] = read(root/f"{case}-0-{role}.json")
            assert len(traces[role]["controls"]) == 149 and len(traces[role]["lights"]) == 596
            totals = []
            for rep in range(1, 10):
                raw = read(root/f"{case}-{rep}-{role}.json")
                times = raw["turn_cpu_ns"]
                assert len(times) == 149 and all(type(v) is int and v >= 0 for v in times)
                assert sum(times) == raw["total_cpu_ns"] > 0
                totals.append(sum(times))
            stats[role] = dict(decodes=traces[role]["thumbnail_decodes"], median_cpu_ns=median(totals),
                               paired_episode_cpu_ns=totals)
        old, new = stats["release"], stats["trial"]
        identical = all(traces["release"][key] == traces["trial"][key] for key in ("controls", "lights"))
        boards[case] = {**stats, "identical":identical, "passed":identical
                        and new["decodes"]*100 <= old["decodes"]*70 and new["median_cpu_ns"] <= old["median_cpu_ns"]}
    assert order == expected_order
    totals = {role:sum(row[role]["median_cpu_ns"] for row in boards.values()) for role in ("release","trial")}
    return {"boards":boards,"sum_medians_ns":totals,
            "passed":all(row["passed"] for row in boards.values()) and totals["trial"]*100 <= totals["release"]*80}


def fresh_pair(root, ids):
    labels = read(PREVIOUS/"digits.json")
    scores, feeds, actions = {}, {}, {}
    for role in ids:
        episode = root/("fresh-"+role)
        assert read(episode/"notebook/listening.json")["notebook_sha256"] == ids[role]["notebook"]
        practice = read(episode/"practice.json")
        assert (practice["practice_date"], practice["practice_seed_salt"]) == ("2027-03-16","quiet-lights-march16")
        scores[role], feeds[role] = score(episode, labels, ids[role]["notebook"])
        turns = [json.loads(line) for line in (episode/"turns.jsonl").read_bytes().splitlines()]
        actions[role] = [(row["frame"],row["tool"],row["params"]) for row in turns]
    valid = all(row["clean"] and row["pictured_peak"] == 7 and len(row["rounds"]) == 7
                and all(seq["matches"] for seq in row["rounds"]) for row in scores.values())
    controls = actions["release"] == actions["trial"] and len(actions["trial"]) == 149
    same_cues = scores["release"]["rounds"] == scores["trial"]["rounds"]
    assert scores["release"]["seed"] == scores["trial"]["seed"]
    earlier_boards = read(PREVIOUS/"results.json")["games"]
    assert scores["trial"]["seed"] not in {board["trial"]["seed"] for board in earlier_boards.values()}
    return {**scores, "same_cues_and_clicks":same_cues, "same_controls":controls,
            "matching_camera_frames":sum(a==b for a,b in zip(feeds["release"],feeds["trial"],strict=True)),
            "passed":valid and same_cues and controls}


def public_roster(root, ids):
    circuits = {}
    for role, identity in ids.items():
        folder = root/("stock-"+role)
        assert read(folder/"notebook/listening.json")["notebook_sha256"] == identity["notebook"]
        circuits[role] = read_circuit(folder,identity["notebook"],raw=True)
        for game in read(folder/"gga_run_details.json")["per_game_results"]:
            score_row = circuits[role][game["game_id"]][1]
            score_row["clean"] &= clock_clean(game) and game["picture_stats"]["drawn"] == 600
    games = compare_circuits(circuits["release"],circuits["trial"])
    return {"games":games,"passed":all(games[g]["qualifies"] for g in GAMES)}


def measure(root):
    ids = read(HERE/"builds.json")
    pins = read(HERE.parents[1]/"submission-output/public-roster/hosted-linux/inputs.json")
    machines = {}
    for case in ("cpu", "fresh", "stock"):
        h = read(root/case/"host.json")
        assert (h["os"],h["arch"],h["case"],h["notebooks"],h["kit"]) == ("Linux","x86_64",case,ids,pins["commit"])
        machines[case] = h
        for role, count in (("release",575), ("trial",579)):
            suite = (root/case/(role+"-tests.log")).read_text()
            assert f"Ran {count} tests" in suite and "skipped" not in suite and suite.rstrip().endswith("OK")
    assert len({host["run"] for host in machines.values()}) == 1
    assert len({host["revision"] for host in machines.values()}) == 1
    cpu = cpu_times(root/"cpu/measurements")
    fresh = fresh_pair(root/"fresh", ids)
    stock = public_roster(root/"stock", ids)
    return {"hosts":machines,"cpu":cpu,"fresh":fresh,"stock":stock,
            "passed":cpu["passed"] and fresh["passed"] and stock["passed"]}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("results", type=Path)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    result = measure(args.games)
    if args.record:
        args.results.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    else:
        assert read(args.results) == result
    print("Selection criteria met:", result["passed"])
