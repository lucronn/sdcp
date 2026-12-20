"""Apply the registered timing, startup and gameplay criteria to both hosts."""

import json
import re
import sys
from statistics import median

from records import BENCH, HERE, circuit, first_call, read

sys.path.insert(0, str(BENCH / "growing-trail/long-games"))
from ordinary_outcomes import weak


def runs(folder, protocol, identity):
    jobs = read(folder / "jobs.json")
    file_times = read(HERE / (folder.name + "-startup-files.json"))
    samples = {"parent": [], "trial": []}
    for pair, order in enumerate(protocol["pair_order"], 1):
        for role in order:
            tag = f"{pair:02}-{role}"
            job = jobs[tag]
            key = "parent" if role == "parent" else "candidate"
            row = first_call(
                folder / (tag + ".tar.xz"),
                identity[key],
                folder / (job["first_jpeg"] + ".jpg"),
            )
            assert (
                job["tag"],
                job["role"],
                job["exit"],
                job["games"],
                job["seconds"],
            ) == (tag, role, 0, "off_line", 6)
            assert (job["notebook"], job["session"]) == (
                row["notebook"],
                row["session"],
            )
            assert row["agent"] == identity[key + "_agent"]
            assert (
                job["start_unix_ns"] < job["ready_file_unix_ns"] <= job["end_unix_ns"]
            )
            row["startup_ms"] = (job["ready_file_unix_ns"] - job["start_unix_ns"]) / 1e6
            row["startup_plus_reply_ms"] = row["startup_ms"] + row["gateway_ms"]
            files = file_times[tag]
            assert files["agent.py"]["sha256"] == row["agent"]
            native = [
                v["mtime_unix_ns"] for n, v in files.items() if n.endswith("_v1.so")
            ]
            assert len(native) == 6
            log_created = files["server.log"]["birth_unix_ns"]
            written = files["agent.py"]["mtime_unix_ns"]
            ready = files["listening.json"]["mtime_unix_ns"]
            assert (
                job["start_unix_ns"]
                <= log_created
                <= written
                <= min(native)
                <= max(native)
                <= ready
                == job["ready_file_unix_ns"]
            )
            row["until_agent_file_ms"] = (written - job["start_unix_ns"]) / 1e6
            row["launch_to_server_log_ms"] = (log_created - job["start_unix_ns"]) / 1e6
            row["server_log_to_agent_file_ms"] = (written - log_created) / 1e6
            row["agent_file_to_last_library_ms"] = (max(native) - written) / 1e6
            row["last_library_to_ready_ms"] = (ready - max(native)) / 1e6
            samples[role].append(dict(tag=tag, **row))
    assert len({row["session"] for values in samples.values() for row in values}) == 4
    assert len({row["seed"] for values in samples.values() for row in values}) == 1
    return samples


def timing(host, rows):
    old, new = rows["parent"], rows["trial"]
    names = (
        "gateway_ms",
        "callback_ms",
        "thread_ms",
        "startup_ms",
        "startup_plus_reply_ms",
    )
    medians = {
        role: {k: median(row[k] for row in values) for k in names}
        for role, values in rows.items()
    }
    a, b = medians["parent"], medians["trial"]
    checks = {
        "identical_title_and_action": all(
            x["jpeg"] == y["jpeg"]
            and x["action"] == y["action"] == ["press_key", {"key": "Space"}]
            for x, y in zip(old, new, strict=True)
        ),
        "paired_scores": all(
            y["score"] >= x["score"] for x, y in zip(old, new, strict=True)
        ),
        "actions": all(r["control_errors"] == 0 for r in old + new),
        "startup": b["startup_plus_reply_ms"] <= 1.1 * a["startup_plus_reply_ms"] + 100,
    }
    if host == "linux":
        checks.update(
            callback_elapsed=b["callback_ms"] <= 0.70 * a["callback_ms"],
            callback_cpu=b["thread_ms"] <= 0.80 * a["thread_ms"],
            on_time=all(r["gateway_ms"] <= 150 and r["next_frame"] == 8 for r in new),
        )
    else:
        checks["callback_cpu"] = b["thread_ms"] <= a["thread_ms"]
    return {
        role: {k: round(v, 3) for k, v in group.items()}
        for role, group in medians.items()
    }, checks


def ordinary(host, folder, ids):
    reference = BENCH / "falling-blocks/placement/rotation" / (host + "-trial.tar.xz")
    before, _ = circuit(reference, ids["parent"])
    after, _ = circuit(folder / "ordinary.tar.xz", ids["candidate"])
    assert (
        before["served"]["agent"] == ids["parent_agent"]
        and after["served"]["agent"] == ids["candidate_agent"]
    )
    assert all(
        before["served"][k] == after["served"][k]
        for k in ("paddle", "growing_trail", "falling_blocks")
    )
    assert list(before["games"]) == list(after["games"])
    values, checks = {}, {}
    for game, new in after["games"].items():
        old = before["games"][game]
        assert new["seed"] == old["seed"]
        passed = not weak(game, new["outcome"], old["outcome"])
        values[game] = {
            "control": old["outcome"],
            "trial": new["outcome"],
            "turns": [old["turns"], new["turns"]],
            "score_held": passed,
        }
        checks[game] = passed and not any(
            new[k] for k in ("errors", "refused", "dropped")
        )
    checks["all_turns"] = after["turns"] == 596
    return {"turns": [before["turns"], after["turns"]], "games": values}, checks


def compare():
    p = read(HERE / "protocol.json")
    ids = read(HERE / "mac-build.json")
    assert ids == read(HERE / "linux-build.json") and ids["changed"] == ["agent"]
    assert all(ids[k] == p[k] for k in ("parent", "candidate"))
    hosts = {}
    for host in ("mac", "linux"):
        folder = HERE / host
        rows = runs(folder, p, ids)
        medians, checks = timing(host, rows)
        outcomes, ordinary_checks = ordinary(host, folder, ids)
        suite = (HERE / (host + "-suite.txt")).read_text()
        tests = re.search(r"^Ran (\d+) tests in [\d.]+s\s+OK\s*\Z", suite, re.MULTILINE)
        assert tests and int(tests[1]) >= 350
        hosts[host] = {
            "tests": int(tests[1]),
            "starts": rows,
            "medians_ms": medians,
            "opening_criteria": checks,
            "circuit": outcomes,
            "circuit_criteria": ordinary_checks,
        }
    passed = all(
        value
        for host in hosts.values()
        for group in ("opening_criteria", "circuit_criteria")
        for value in host[group].values()
    )
    return {
        "parent": ids["parent"],
        "candidate": ids["candidate"],
        "initial_screen_passed": passed,
        "hosts": hosts,
    }


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
