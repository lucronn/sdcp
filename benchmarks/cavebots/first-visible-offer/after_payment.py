"""Read the actual dig targets chosen after the first April payment."""
import json
from pathlib import Path
import sys


def orders(folder):
    run = json.loads((folder/"practice.json").read_bytes())
    paid = run["cave_builds"]["verified"]
    first,second = paid[:2]
    turns = list(map(json.loads,(folder/"turns.jsonl").read_text().splitlines()))
    by_click = {row["dig_outcome"]["click_frame"]:row["dig_outcome"] for row in turns if "dig_outcome" in row}
    digs=[]
    for row in turns:
        if first["observed_frame"] <= row["frame"] <= second["observed_frame"] and "dig_click" in row:
            witness = by_click.get(row["frame"],{})
            digs.append({"frame":row["frame"],"seconds":row["seconds"],"kind":row["dig_click"]["kind"],
                         "point":row["dig_click"]["point"],"stone":row["dig_click"]["stone"],"outcome":witness.get("outcome"),
                         "decision_picture":row["image_sha256"]})
    return {"first_payment":first["observed_frame"],"second_payment":second["observed_frame"],
            "seconds_between_payments":(second["observed_frame"]-first["observed_frame"])/20,
            "second_recipe":second["recipe"],"second_site":second["point"],"dig_clicks_between_payments":digs}


if __name__=="__main__":
    root=Path(sys.argv[1])
    print(json.dumps({r:orders(root/r) for r in ("selected","trial")},indent=2))
