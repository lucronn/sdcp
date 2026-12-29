"""Trace missed first replies on the frozen opening judge's original requests."""
from collections import Counter
from contextlib import chdir, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


def explain(obs, expected, trace):
    import agent

    # Probe the recorded target only after the player has returned its reply.
    tool, params = expected
    assert agent.entry_frames(obs) and all(jpeg == obs.image for _, jpeg in obs.frames)
    if tool == "press_key":
        eligible = agent.key_prompt(obs.image, params["key"])
    else:
        assert tool == "click"
        eligible = agent.opening_point(obs, agent.game_thumbnail(obs.image, 256), None) == params

    if not trace["families"]:
        stage = "family_filter"
        assert not trace["command"] and "unparsed" not in trace
    elif not trace["command"]:
        stage = "launch_grammar"
        assert trace["unparsed"]
    else:
        stage = "pointer_gameplay"
        assert trace["command"][0] == ("press_key", params["key"])
        assert trace["missing_pointer_controls"]
    return dict(stage=stage, expected=expected, camera_match=eligible, **trace)


def replay(judge, bench, kit, book, prompts):
    # Observe Python returns without replacing any reader or editing the judge.
    # Instrumented timings are discarded. Only the saved replies are compared.
    trace = {}
    misses = {}
    evaluate = judge["evaluate"].__code__

    def observe(frame, event, value):
        if event != "return":
            return
        if frame.f_code is evaluate:
            if value and not value["matched"]:
                assert frame.f_locals["support"] and value["actual"] == ("skip", {})
                caller = frame.f_back.f_locals
                case = f'{caller["family"]}-{len(caller["rows"]) + 1}'
                misses[case] = explain(frame.f_locals["obs"], value["expected"], trace)
            trace.clear()
        elif frame.f_globals.get("__name__") == "agent":
            name = frame.f_code.co_qualname
            if name == "launch_phrase" and value is None:
                trace["unparsed"] = frame.f_locals["clause"]
            elif name == "entry_brief":
                trace["families"] = [k for k in ("runner", "board", "mouse") if frame.f_locals.get(k)]
                trace["command"] = value and value[2]
                trace["entry_return_line"] = frame.f_lineno
            elif name == "PointerOpening.advance":
                trace["missing_pointer_controls"] = frame.f_locals["self"].controls is None
                trace["pointer_return_line"] = frame.f_lineno

    with TemporaryDirectory() as folder, chdir(folder), redirect_stdout(StringIO()):
        sys.setprofile(observe)
        try:
            result = judge["check"](bench, kit, book, prompts, Path.cwd())
        finally:
            sys.setprofile(None)
    return result, misses


def diagnose(bench, kit, book, reports):
    judge = run_path(str(Path(__file__).with_name("openings.py")))
    read, digest = judge["read"], judge["digest"]
    reference = read(reports / "reference-openings.json")
    trial = read(reports / "trial-openings.json")
    assert digest(book) == trial["notebook"]
    assert digest(Path(judge["__file__"])) == trial["judge"] == reference["judge"]
    result, misses = replay(judge, bench, kit, book, reports / "prompts")
    assert result["audit"] == trial["audit"] == reference["audit"]
    assert result["games"].keys() == trial["games"].keys() == reference["games"].keys()
    changes = {"gained": [], "lost": [], "retained": [], "both_missed": []}
    for family, game in result["games"].items():
        before, after = reference["games"][family], trial["games"][family]
        for key in ("sha256", "requests"):
            assert game[key] == before[key] == after[key]
        for kind in ("positive", "adverse"):
            rows = zip(before[kind], after[kind], game[kind], strict=True)
            for index, (old, new, replayed) in enumerate(rows, 1):
                assert old["expected"] == new["expected"] == list(replayed["expected"])
                assert new["actual"] == list(replayed["actual"])
                for row in (old, new):
                    assert row["matched"] == (row["actual"] == row["expected"])
                if kind == "adverse":
                    assert old["matched"] and new["matched"]
                    continue
                case = f"{family}-{index}"
                assert (case in misses) == (not new["matched"])
                if new["matched"]:
                    change = "retained" if old["matched"] else "gained"
                else:
                    change = "lost" if old["matched"] else "both_missed"
                changes[change].append(case)
    assert result["totals"] == trial["totals"]
    assert reference["totals"]["positive"] == len(changes["retained"]) + len(changes["lost"])
    assert reference["totals"]["adverse"] == trial["totals"]["adverse"]
    return dict(diagnostic=digest(Path(__file__)), reference=reference["notebook"],
                trial=trial["notebook"], judge=trial["judge"],
                reference_matches=reference["totals"], trial_matches=trial["totals"],
                positive=changes, stages=Counter(row["stage"] for row in misses.values()),
                camera_matches=Counter(row["expected"][0] for row in misses.values() if row["camera_match"]),
                misses=misses)


if __name__ == "__main__":
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode) or len(sys.argv) != 5:
        raise SystemExit("Use python -I -B diagnose.py BENCHMARKS KIT BOOK REPORTS")
    print(json.dumps(diagnose(*(Path(arg).resolve() for arg in sys.argv[1:])), indent=2))
