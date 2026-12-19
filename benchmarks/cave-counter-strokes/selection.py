"""Check the two installed practice readers and the retained contestant against the trials."""

from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median

from observer import reader_pair
from optical import COLUMNS, hud

HERE = Path(__file__).resolve().parent


def load(name):
    return json.loads((HERE / name).read_bytes())


def verify():
    study = load("observer-results.json")
    ids = load("identity.json")
    installation = load("selection.json")
    old, new = reader_pair()
    for dataset in ("archived", "scheduled"):
        counts = study[dataset]["counts"]
        assert counts["previously_correct_became_wrong"] == 0
        assert counts["revised_correct"] > counts["previous_correct"]
    march = load("results.json")["mac-march"]
    assert march["trial"]["digs"] < march["installed"]["digs"]
    assert march["trial"]["buildings"] < march["installed"]["buildings"]
    assert installation["retained_contestant"] == ids["parent"]
    for host in ("mac", "linux"):
        receipt = installation[host]
        before, after = receipt["before"], receipt["after"]
        assert before["notebook"] == after["notebook"] == ids["parent"]
        assert (
            before["observer"] == ids["practice_reader"]
            and after["observer"] == ids["trial_observer"]
        )
        assert before["jpeg"] == after["jpeg"]
        original = (
            HERE.parent
            / "cave-recipe/energy/uncover/pictures"
            / (before["jpeg"] + ".jpg")
        ).read_bytes()
        assert sha256(original).hexdigest() == before["jpeg"]
        mask = hud(original)
        assert old(mask, COLUMNS[1]) == before["iron"] == 25
        assert new(mask, COLUMNS[1]) == after["iron"] == 26
        assert study[host]["revised"]["errors"] == 0
        assert study[host]["revised"]["observed"] > 0
        for suffix in (f"{host}-suite.txt", f"observer-suite-{host}.txt"):
            log = (HERE / suffix).read_text()
            assert re.search(
                r"Ran 350 tests in [\d.]+s", log
            ) and log.rstrip().endswith("OK")
        timing = load(f"{host}-timing.json")
        assert timing["fields"] == study["archived"]["counts"]["graded"] == 191
        for key, times in timing["samples_ns"].items():
            assert len(times) == 10 and min(times) > 0
            assert (
                round(median(times) / 191 / 1000, 2)
                == timing["median_us_per_field"][key]
            )
    print(
        "Verified both practice installations, same contestant, and the pictured iron counter."
    )


if __name__ == "__main__":
    verify()
