from argparse import ArgumentParser
from pathlib import Path
import json

from compare_openings import compare as compare_openings
from distant_step import compare, inspect_april, journal

PARTS=("prepare_ns", "ready_to_agent_ns", "agent_ns", "agent_to_return_ns")


def timing(game):
    turns = [json.loads(line) for line in (game/"turns.jsonl").read_bytes().splitlines()]
    clocks = [json.loads(line) for line in (game/"decision-timings.jsonl").read_bytes().splitlines()]
    events = [json.loads(line) for line in (game/"notebook/agent-timings.jsonl").read_bytes().splitlines()]
    for turn,clock,event in zip(turns,clocks,events,strict=True):
        assert turn["frame"] == clock["frame"] == event["frame"]
        assert clock["ok"] and event["ok"] and clock["agent_clock"]==event["agent_clock"]
        local=turn["gateway_clock"];player=clock["agent_clock"]
        assert player["session"]==local["session"]
        points=(local["request_start_ns"],local["request_ready_ns"],player["start_ns"],player["end_ns"],local["reply_ns"])
        segments = tuple(b-a for a,b in zip(points,points[1:]))
        assert segments==tuple(clock["intervals"][name] for name in PARTS)
        assert min(segments)>=0 and sum(segments)==clock["intervals"]["elapsed_ns"]
        assert round(sum(segments)/1e6,3)==turn["relay_ms"]==clock["relay_ms"]
        assert clock["agent_thread_cpu_ns"]==event["agent_thread_cpu_ns"]
    first=clocks[0]
    info=json.loads((game/"pictures.json").read_bytes())[0]["info"]
    seconds=json.loads((game/"practice.json").read_bytes())["game_s"]
    grid=range(info["grid_frames"], round(seconds*info["fps"]), info["grid_frames"])
    return {"decisions":len(clocks),"opening_frame":first["frame"],"next_frame":clocks[1]["frame"],
            "first_round_trip_ms":first["relay_ms"],"opening_intervals_ms":{
                name.removesuffix("_ns"):round(first["intervals"][name]/1e6,3) for name in PARTS},
            "opening_player_thread_cpu_ms":round(first["agent_thread_cpu_ns"]/1e6,3),
            "missing_frames":sorted(set(grid)-{t["frame"] for t in turns})}


def compare_games(survey,distant):
    reference=json.loads((Path(__file__).with_name("distant-wall-results.json")).read_bytes())
    point=reference["replay_on_original_april"]
    result={"opening":compare_openings(survey,distant),"clocks":compare(survey,distant),
            "request_timings":{k:timing(g) for k,g in (("survey",survey),("distant",distant))}}
    evidence=reference["original_april_step"]
    samples={round(frame["seconds"]*20):frame["jpeg"] for frame in evidence["frames"]}
    prior=journal(survey);later=journal(distant)
    tick=round(point["seconds"]*20)
    old_action=(point["original"][0],point["original"][1])
    new_action=(point["new"][0],point["new"][1])
    coverage=all(prior[3].get(t)==later[3].get(t)==jpeg for t,jpeg in samples.items())
    split=result["clocks"]["controls"]["first_changed_seconds"]
    first_picture=result["clocks"]["pictures"]["first_changed_seconds"]
    on_time=all(t in prior[2] and t in later[2] for t in range(4,tick+1,4))
    resolved=bool(on_time and coverage and prior[3].get(tick)==later[3].get(tick)==point["picture"]
                  and prior[2][tick]==old_action and later[2][tick]==new_action
                  and split==point["seconds"] and first_picture is not None and first_picture>split)
    result["historical_walk"]={"same_walk_jpegs":coverage,"unbroken_decision_prefix":on_time,
                               "verified_live_route":resolved}
    if resolved:
        for name,game in (("survey",survey),("distant",distant)):
            result["historical_walk"][name]=inspect_april(game)
    return result


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("survey",type=Path)
    parser.add_argument("distant",type=Path)
    args=parser.parse_args()
    print(json.dumps(compare_games(args.survey,args.distant),indent=2))
