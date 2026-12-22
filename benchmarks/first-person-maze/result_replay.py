"""Replay an ordinary notebook and count its actions before and after a verified completion frame."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"moving-lanes/transfer/multiple-frogs"))
from replay import replay


def measure(source, notebook, kit, game, card):
    first = card["first_of_three_result_frames"]["seconds"]
    assert card["verified_finish"]
    cells = {x["id"]:"".join(x["source"]) for x in json.loads(notebook.read_bytes())["cells"]}
    for module in ("agent","corridor","moving_lanes"):
        assert cells[module.replace("_","-")] == f"%%writefile {module}.py\n" + (source/(module+".py")).read_text()
    times,choices=[],[]
    result=replay(source,kit,game,decision_times=times,choices=choices)
    turns=[json.loads(row) for row in (game/"turns.jsonl").read_bytes().splitlines()]
    cutoff=next(i for i,t in enumerate(turns) if t["seconds"]>=first)
    first_choices=choices[:cutoff]
    unchanged=sum(c==[t["tool"],t["params"]] for c,t in zip(first_choices,turns[:cutoff],strict=True))
    return {"notebook":sha256(notebook.read_bytes()).hexdigest(),"original_camera":sha256((game/"pictures.json").read_bytes()).hexdigest(),
            "first_result_seconds":first,"decisions_before_result":cutoff,"matching_before_result":unchanged,
            "decisions_after_result":len(choices)-cutoff,"remaining_controls":dict(sorted(Counter(c[0] for c in choices[cutoff:]).items())),
            "after_result_cpu_ms":sum(times[cutoff:])/1e6,"all_decision_cpu_ms":sum(times)/1e6,"recorded_controls":result}


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for label in ("source","notebook","kit","game","card"):cli.add_argument(label,type=lambda p:Path(p).resolve())
    a=cli.parse_args();print(json.dumps(measure(a.source,a.notebook,a.kit,a.game,json.loads(a.card.read_bytes())),indent=2))
