"""Join both participants' original first pictures, actions and measured reply intervals."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median

from compare_openings import compare as compare_openings
from distant_step import compare as compare_clocks
from verify_clocked_april import timing


def compare(root):
    groups = []
    for number in range(1,4):
        games={role:root/f"opening-bounds-live-{number}-{role}" for role in ("previous","revised")}
        rows={}
        for role,game in games.items():
            with (game/"turns.jsonl").open() as stream:
                first=json.loads(stream.readline())
            score=json.loads((game/"practice.json").read_bytes())
            assert score["game_s"]==15 and score["agent_errors"]==0
            rows[role]={"notebook":score["notebook_sha256"],"first_image":first["image_sha256"],
                        "first_action":[first["tool"],first["params"]],"clock":timing(game)}
        a,b=rows.values()
        opening=compare_openings(*games.values())
        clocks=compare_clocks(*games.values())
        paired=(opening["same_seed"] and opening["same_opening_jpeg"] and a["first_image"]==b["first_image"]
                and a["first_action"]==b["first_action"] and a["clock"]["opening_frame"]==b["clock"]["opening_frame"])
        groups.append({"pair":number,"matched_opening":paired,"players":rows,"opening":opening,"clocks":clocks})
    eligible=[group for group in groups if group["matched_opening"]]
    summary={}
    if eligible:
        for role in ("previous","revised"):
            clocks=[game["players"][role]["clock"] for game in eligible]
            summary[role]={"first_reply_ms":median(c["first_round_trip_ms"] for c in clocks),
                           "player_cpu_ms":median(c["opening_player_thread_cpu_ms"] for c in clocks),
                           "player_wall_ms":median(c["opening_intervals_ms"]["agent"] for c in clocks),
                           "received_frame_8":sum(c["next_frame"]==8 for c in clocks)}
    return {"matched_pairs":len(eligible),"attempted_pairs":len(groups),"median_on_matched_openings":summary,"pairs":groups}


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    args=cli.parse_args()
    print(json.dumps(compare(args.root),indent=2))
