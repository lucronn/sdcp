"""Check both four-game circuits, frozen source identities and the stock Linux rehearsal."""

import argparse
import ast
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
PARENT = BENCH / "flood-input-recovery/startup"
GAMES = ("off_line", "blarglike", "cavebots", "asteroid_capitalist")


def read(path):
    if path.suffix == ".gz":
        return json.loads(gzip.decompress(path.read_bytes()))
    return json.loads(path.read_bytes())


def digest(value):
    return sha256(value).hexdigest()


def notebook_parts(path):
    cells = {c["id"]: "".join(c["source"]) for c in read(path)["cells"]}
    native = cells["native-helpers"]
    (call,) = (
        part
        for part in ast.walk(ast.parse(native))
        if isinstance(part, ast.Call)
        and isinstance(part.func, ast.Name)
        and part.func.id == "build_native_helpers"
    )
    libraries = ast.literal_eval(call.args[0])
    # Compare the full builder, excluding only the source dictionary argument.
    source = ast.get_source_segment(native, call.args[0])
    assert source and native.count(source) == 1
    cells["native-helpers"] = native.replace(source, "{}")
    return cells, libraries


def identity():
    ids = read(HERE / "identity.json")
    paths = [PARENT / "candidate.ipynb", HERE / "candidate.ipynb"]
    assert [digest(p.read_bytes()) for p in paths] == [ids["parent"], ids["candidate"]]
    (base, native_base), (trial, native_trial) = map(notebook_parts, paths)
    assert base.keys() == trial.keys() and native_base.keys() == native_trial.keys()
    changed = {k for k in base if base[k] != trial[k]}
    assert changed == {"agent", "mask-windows"}
    assert {k for k in native_base if native_base[k] != native_trial[k]} == {
        "mask_windows_v1.so"
    }
    for cells, code, agent_key, module_key, arm in (
        (base, native_base, "parent_agent", "parent_module", "parent"),
        (trial, native_trial, "agent", "module", "candidate"),
    ):
        for cell, key in (("agent", agent_key), ("mask-windows", module_key)):
            assert digest(cells[cell].partition("\n")[2].encode()) == ids[key]
        assert (
            digest(code["mask_windows_v1.so"].encode())
            == ids["supporting_sources"]["mask_windows.c"][arm]
        )
    return ids


def compare(data, baseline, ids):
    receipt = data["receipt"]
    assert baseline["notebook"] == ids["parent"]
    assert data["served"] == receipt["notebook_sha256"] == ids["candidate"]
    assert data["source"]["agent.py"] == receipt["source_sha256"] == ids["agent"]
    assert data["source"]["mask_windows.py"] == ids["module"]
    assert data["source"]["shield_reader_symbol"] == "sdcp_shield_centers_v1"
    assert receipt["practice_date"] == baseline["date"]
    assert tuple(receipt["game_order"]) == tuple(baseline["order"]) == GAMES
    assert tuple(data["turns"]) == GAMES
    outcomes, turns_checked, exact, complete = {}, 0, {}, True
    for game, episode, official in zip(
        GAMES, receipt["episodes"], data["official"]["per_game_results"], strict=True
    ):
        old = baseline["games"][game]
        previous, rows = old["turns"], data["turns"][game]
        old_receipt = old["receipt"]
        assert game == episode["game"] == old_receipt["game"] == official["game_id"]
        assert (
            episode["source_sha256"] == ids["agent"]
            and episode["notebook_sha256"] == ids["candidate"]
        )
        assert episode["seed"] == old_receipt["seed"] == official["seed"]
        assert (
            len(rows) == episode["steps"] == episode["decision_grid"]["observed_points"]
        )
        assert (
            sum(r["image_bytes"] for r in rows) == episode["frame_hashes"]["jpeg_bytes"]
        )
        assert all(re.fullmatch(r"[0-9a-f]{64}", r["image_sha256"]) for r in rows)
        accepted = all(
            r["previous"]["ok"]
            and not r["previous"]["error"]
            and not r["previous"]["dropped"]
            for r in rows[1:]
        )
        complete &= (
            len(rows)
            == official["steps"]
            == official["cadence_stats"]["replies"]
            == 149
            and [r["frame"] for r in rows] == list(range(4, 597, 4))
            and accepted
            and episode["decision_grid"]["unobserved_points"]
            == episode["agent_errors"]
            == episode["refused"]
            == episode["dropped"]
            == official["action_errors"]
            == official["dropped"]
            == official["cadence_stats"]["refused"]
            == 0
            and official["status"] == "ok"
            and episode["wall_capped_s"] is None
            and official["elapsed_s"] == episode["game_s"] == 30
        )
        originals = {r["frame"]: r for r in previous}
        paired = [(originals[r["frame"]], r) for r in rows if r["frame"] in originals]
        exact[game] = dict(
            aligned=len(paired),
            pictures=sum(a["image_sha256"] == b["image_sha256"] for a, b in paired),
            requests=sum(
                (a["tool"], a["params"]) == (b["tool"], b["params"]) for a, b in paired
            ),
        )
        if "practice_score" in old_receipt:
            old_value = old_receipt["practice_score"]["value"]
        else:
            # The earlier Debian recorder kept the measured HUD fields without a scorecard.
            fields = {
                "off_line": ("racing", "best_visible"),
                "blarglike": ("displayed_peak", "score"),
                "cavebots": ("cave_survival", "best_battle_hud_interval", "duration_s"),
                "asteroid_capitalist": ("flight_earnings", "confirmed_dollars"),
            }
            old_value = old_receipt
            for key in fields[game]:
                old_value = old_value[key]
        values = [old_value, episode["practice_score"]["value"]]
        assert all(v is not None for v in values)
        outcomes[game] = values
        turns_checked += len(rows)
    return outcomes, turns_checked, bool(complete), exact


def measure():
    ids = identity()
    selected = read(PARENT / "qualification.json")
    assert selected["selection_supported"] and selected["candidate"] == ids["parent"]
    hosts, criteria = {}, {}
    for host in ("mac", "linux"):
        timing = read(HERE / f"{host}-timing.json")
        assert timing["notebooks"] == {
            "installed": ids["parent"],
            "direct": ids["candidate"],
        }
        assert timing["frames"] == 449 and timing["exact"] and timing["portable_exact"]
        criteria[host + "_replay_and_cpu"] = timing["passed"] and all(
            timing["gates"].values()
        )
        tests = re.search(
            r"Ran (\d+) tests in [\d.]+s\n\nOK\s*$",
            (HERE / f"{host}-tests.log").read_text(),
        )
        criteria[host + "_source_tests"] = bool(tests and int(tests[1]) == 410)
        baseline = read(PARENT / (host + "-public") / "circuit.json.gz")
        outcomes, turns, complete, exact = compare(
            read(HERE / f"{host}-circuit.json.gz"), baseline, ids
        )
        assert all(
            pair[0] == selected["hosts"][host]["outcomes"][game][1]
            for game, pair in outcomes.items()
        )
        criteria[host + "_delivery"] = complete and turns == 596
        criteria[host + "_outcomes"] = all(a == b for a, b in outcomes.values())
        hosts[host] = dict(
            tests=int(tests[1]) if tests else None,
            all_game_turns=[
                sum(len(g["turns"]) for g in baseline["games"].values()),
                turns,
            ],
            outcomes=outcomes,
            aligned_turns=exact,
        )
    sys.path.insert(0, str(BENCH / "flood-input-recovery"))
    stock = runpy.run_path(str(BENCH / "flood-input-recovery/audit.py"))["stock"](
        HERE / "candidate.ipynb", study=HERE
    )
    criteria["stock_sdk"] = stock["clean_participant"] and stock["replies"] == 29
    return dict(
        parent=ids["parent"],
        candidate=ids["candidate"],
        criteria=criteria,
        hosts=hosts,
        stock=stock,
        selection_supported=all(criteria.values()),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = measure()
    if args.check:
        assert result == read(HERE / "qualification.json")
        for host in ("mac", "linux"):
            receipt = read(HERE / f"{host}-installed.json")
            assert receipt["host"] == host and receipt["previous"] == result["parent"]
            assert receipt["notebook"] == result["candidate"]
            assert receipt["qualification_sha256"] == digest(
                (HERE / "qualification.json").read_bytes()
            )
            assert (
                receipt["qualified_sample_turns"] == 596
                and receipt["project_tests"] == 410
            )
    print(json.dumps(result, indent=2))
