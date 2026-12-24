"""Score the packaged maze contestant and verify its ordinary stock games and saves."""

from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from stock_pair import execute, measure, read

sys.path.insert(0, str(HERE.parents[3] / "headless-mesa"))
from camera import read_panel, score_panel


def check(evidence, *, participant, study=HERE):
    source = participant / "source"
    if (
        sha256((source / "agent.py").read_bytes()).hexdigest()
        != read(study / "builds.json")["release"]["agent"]
    ):
        raise ValueError("The score reader differs from the registered release")
    sys.path[:0] = [str(source), str(participant / "kit")]
    result = measure(evidence, study=study)
    for game in result["games"].values():
        game["flower_and_stairs"] = game.pop("early_reader")
    maze = result["games"]["blarglike"]
    peaks = {}
    for role in ("release", "trial"):
        (episode,) = [
            s
            for s in read(evidence / role / "practice.json")["episodes"]
            if s["game"] == "blarglike"
        ]
        peak = episode["practice_score"]["picture"]
        picture = evidence / role / episode["evidence_directory"] / peak["image"]
        raw = picture.read_bytes()
        assert sha256(raw).hexdigest() == peak["sha256"]
        observed = read_panel(score_panel(raw))
        assert (
            observed
            and observed["score"] == episode["practice_score"]["value"] == peak["score"]
        )
        peaks[role] = dict(
            frame=peak["frame"], picture=peak["sha256"], score=observed["score"]
        )
    maze["pictured_scores"] = peaks
    result["compatible"] = (
        set(result["saves"]) == {"flat", "nested"}
        and all(g["complete"] for g in result["games"].values())
        and all(
            g["matching_controls"] == 149
            for n, g in result["games"].items()
            if n != "blarglike"
        )
        and peaks["trial"]["score"] >= peaks["release"]["score"]
    )
    return result


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("evidence", type=Path)
    p.add_argument("--work", type=Path)
    p.add_argument(
        "--participant",
        type=Path,
        help="Installed player stage when checking an existing receipt",
    )
    a = p.parse_args()
    if not a.work and not a.participant:
        p.error("--participant is required to check the original displayed scores")
    stage = (a.work / "released" if a.work else a.participant).resolve()
    assess = partial(check, participant=stage)
    if a.work:
        execute(
            a.work.resolve(),
            a.evidence.resolve(),
            study=HERE,
            control=HERE / "control.json",
            assessor=assess,
        )
    else:
        assert assess(a.evidence.resolve()) == read(a.evidence / "comparison.json")
        print(json.dumps(read(a.evidence / "comparison.json")["compatible"]))
