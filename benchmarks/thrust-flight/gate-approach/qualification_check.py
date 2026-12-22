"""Rescore the wider courses, packaged October repeat and complete stock roster."""

import json
import sys
import tarfile

from compare_approach import HERE, PINS, paired, compare_until
from referee import check
from records import restore_flights

sys.path.insert(0, str(HERE.parent.parent / "crate-pushing/goal-check"))
from roster import read_circuit, compare_circuits

Q = HERE / "qualification"
NAMES = tuple(
    case + "-" + role for case in "ACDF" for role in ("released", "trial")
) + ("repeat-B",)


def measure(games, original, sources):
    protocol = json.loads((Q / "protocol.json").read_bytes())
    courses = {c: paired(games, c, sources, protocol) for c in protocol["cases"]}
    old = original / "B-trial"
    new = games / "repeat-B"
    repeat = check(
        games, "B", "trial", PINS["trial"], folder=new, course=PINS["cases"]["B"]
    )
    again = compare_until(old, new, 896)
    confirmed = (
        repeat["clean"]
        and repeat["drawn"] == 900
        and again == {"controls": 224, "frames": 896}
    )
    stock = compare_circuits(
        read_circuit(
            HERE.parent / "retry-read-time/qualification/stock", PINS["released"]
        ),
        read_circuit(Q / "stock", PINS["trial"]),
    )
    clock = json.loads((Q / "stock/gga_run_details.json").read_bytes())[
        "per_game_results"
    ]
    clock_ok = len(clock) == 4 and all(
        r["elapsed_s"] == 30
        and r["picture_stats"]["drawn"] == 600
        and not any(
            r["render_stats"][k]
            for k in (
                "input_timeouts",
                "hangs",
                "relaunch_reasons",
                "reader_lost",
                "observer_failures",
                "wall_capped_s",
            )
        )
        for r in clock
    )
    holds = all(
        row["gate_gain"] >= 0
        and row["no_earlier_loss"]
        and all(s["complete"] for s in row["sides"].values())
        for row in courses.values()
    )
    eligible = (
        holds and confirmed and clock_ok and all(s["qualifies"] for s in stock.values())
    )
    return dict(
        courses=courses,
        repeat=dict(
            matched=again,
            confirmed=confirmed,
            first_life_gates=repeat["attempts_with_crossings"].get(1, 0),
        ),
        stock=stock,
        stock_clocks_clean=clock_ok,
        eligible=eligible,
    )


def verify_wider(fetch, cache, work, original, sources):
    archive = json.loads((Q / "archive.json").read_bytes())
    data = fetch(cache, "visible-gate-approach", archive["name"], archive["sha256"])
    games = work / "wider"
    restore_flights(data, games, names=NAMES)
    measured = measure(games, original, sources)
    assert json.loads(json.dumps(measured)) == json.loads(
        (Q / "results.json").read_bytes()
    )
    selection = json.loads((Q / "selection.json").read_bytes())
    assert selection["promoted"] == measured["eligible"]
    assert (
        selection["selected"] == PINS["trial" if measured["eligible"] else "released"]
    )
    if measured["eligible"]:
        book = fetch(
            cache, "visible-gate-approach", "sdcp-contest.ipynb", PINS["trial"]
        )
        assert book.read_bytes() == (work / "trial.ipynb").read_bytes()
        pkg = cache / "selected-source"
        pkg.mkdir(exist_ok=True)
        public = fetch(
            pkg,
            "visible-gate-approach",
            "practice-source.tar.gz",
            selection["practice_source"],
        )
        with (
            tarfile.open(public) as tar,
            tarfile.open(cache / "practice-source.tar.gz") as previous,
        ):
            assert set(tar.getnames()) == set(previous.getnames())
            for mem in tar.getmembers():
                if mem.isfile():
                    assert (
                        tar.extractfile(mem).read()
                        == (sources["trial"] / mem.name).read_bytes()
                    )
    print(
        "Wider courses",
        [
            (
                c,
                v["sides"]["released"]["first_life_gates"],
                v["sides"]["trial"]["first_life_gates"],
            )
            for c, v in measured["courses"].items()
        ],
    )
    print(
        "Packaged repeat",
        measured["repeat"],
        "four-game selection",
        selection["selected"],
    )
