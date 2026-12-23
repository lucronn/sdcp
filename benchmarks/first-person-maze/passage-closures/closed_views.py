"""Measure every newly closed direction on the original released May camera."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import ModuleType
from unittest.mock import patch

from inspect_game import HERE, floor_runs, overlap, read
from survey_route import trace


def closures(release_source, release_book, trial_book, game):
    pins = read(HERE / "builds.json")
    if sha256(trial_book.read_bytes()).hexdigest() != pins["trial"]["notebook"]:
        raise ValueError("The trial notebook differs from its registered identity")
    if sha256(release_book.read_bytes()).hexdigest() != pins["release"]["notebook"]:
        raise ValueError("The baseline notebook differs from the selected release")
    cell, = (c for c in read(trial_book)["cells"] if c["id"] == "corridor")
    header, source = "".join(cell["source"]).split("\n", 1)
    if header != "%%writefile corridor.py":
        raise ValueError("Expected corridor module in candidate notebook")
    candidate = ModuleType("trial_corridor")
    exec(compile(source, "trial/corridor.py", "exec"), candidate.__dict__)
    sys.path.insert(0,str(release_source))
    from corridor import MazeSurvey
    original = MazeSurvey.explore
    decisions = []

    def observe(survey, obs, sight):
        previous = survey.closed.copy()
        facing = survey.facing
        action = original(survey, obs, sight)
        for edge in sorted(survey.closed - previous):
            jpeg = sha256(obs.image).hexdigest()
            row = {"seconds":obs.elapsed_s, "frame":obs.frame, "jpeg":jpeg,
                   "edge":edge, "facing":facing, "point":survey.point}
            opening = candidate.off_center_opening(sight, survey.pitch)
            if opening is not None:
                key, span = opening
                native, center, _, _ = floor_runs(game, jpeg, key, survey.pitch)
                predicted = tuple(round(x*600/41) for x in span)
                matched = max(native,key=lambda pair: overlap(predicted, pair),default=(0,0))
                row["off_center_floor"] = {"key":key, "sample_span":span, "samples":span[1]-span[0],
                                           "native_span_from_side":matched, "columns":matched[1]-matched[0],
                                           "center_clear":center}
            decisions.append(row)
        return action

    with patch.object(MazeSurvey, "explore", observe):
        recorded = trace(release_source, release_book, game)
    return {"notebook":recorded["notebook"], "decisions_reproduced":recorded["matching_decisions"],
            "closed":len(decisions), "eligible":sum("off_center_floor" in d for d in decisions),
            "closures":decisions}


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("release_source","release_book","trial_book","game","output"):
        cli.add_argument(name,type=lambda value:Path(value).resolve())
    args=cli.parse_args()
    args.output.write_text(json.dumps(closures(args.release_source,args.release_book,args.trial_book,args.game),
                                      indent=2)+"\n")
