"""Reconstruct the player's reachable map from photographed walks and closures in time order."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path

from survey_route import trace

DIRECTIONS = ((0,1), (1,0), (0,-1), (-1,0))


def summarize(route, closures):
    point = (0,0)
    events = defaultdict(list)
    for record in route["positions"]:
        destination = tuple(record["local_position"])
        events[record["seconds"]].append(("walk",point,destination,record["picture"]))
        point = destination
    for record in closures:
        a,b = map(tuple, record["edge"])
        events[record["seconds"]].append(("closed",a,b,record["image"]))
    position = (0,0)
    visits = Counter()
    known = {position}
    walls = set()
    exhaustion = None
    contradictions = []
    for seconds, changes in sorted(events.items()):
        for action,a,b,image in changes:
            edge = tuple(sorted((a,b)))
            if action == "walk":
                visits[edge] += 1
                known.add(b)
                position = b
            else:
                if visits[edge]:
                    contradictions.append({"seconds":seconds,"walked_edge":edge,"earlier_traversals":visits[edge],"jpeg":image})
                walls.add(edge)
        reachable = {position}
        pending = [position]
        while pending:
            x,y = pending.pop()
            for dx,dy in DIRECTIONS:
                neighbor = x+dx,y+dy
                edge = tuple(sorted(((x,y),neighbor)))
                if neighbor not in reachable and edge not in walls and visits[edge]:
                    reachable.add(neighbor)
                    pending.append(neighbor)
        uninspected = []
        for x,y in known:
            for dx,dy in DIRECTIONS:
                edge = tuple(sorted(((x,y),(x+dx,y+dy))))
                if not visits[edge] and edge not in walls:
                    uninspected.append(((x,y),(dx,dy)))
        if any(point in reachable for point,_ in uninspected):
            exhaustion = None
        elif exhaustion is None:
            exhaustion = {"seconds":seconds,"all_locations":len(known),"reachable_locations":len(reachable),
                          "uninspected_directions":len(uninspected),"reachable_uninspected_directions":0,
                          "accepted_walks_so_far":sum(visits.values())}
    total = sum(visits.values())
    assert len(known)==route["distinct_estimated_positions"] and total==route["accepted_forward_intervals"]
    return {"recorded_notebook":route["notebook"],"decisions_reproduced":route["matching_decisions"],
            "total_accepted_walks":total,"locations":len(known),"closed_after_traversal":contradictions,
            "last_period_without_a_reachable_frontier":exhaustion,
            "accepted_walks_after_exhaustion":total-exhaustion["accepted_walks_so_far"] if exhaustion else None}


def trace_recovery(source, notebook, game):
    """Observe the candidate's actual handoff while replaying every recorded control."""
    from unittest.mock import patch
    import sys
    sys.path.insert(0,str(source.resolve()))
    from corridor import MazeSurvey
    original=MazeSurvey.reachable_untried_direction
    explore=MazeSurvey.explore
    calls=[]
    current=None

    def check(survey):
        result=original(survey)
        if not result:
            calls.append({"seconds":current.elapsed_s,"frame":current.frame,"point":list(survey.point),
                          "visited_links":len(survey.visits),"closed_links":len(survey.closed)})
        return result

    def observe(survey, obs, sight):
        nonlocal current
        current=obs
        return explore(survey,obs,sight)

    closures=[]
    with patch.object(MazeSurvey,"reachable_untried_direction",check),patch.object(MazeSurvey,"explore",observe):
        route=trace(source,notebook,game,closed_views=closures)
    assert len(calls)<=1
    if calls:
        phase=next(event for event in route["phases"] if event["seconds"]==calls[0]["seconds"] and event["phase"]=="fallback")
        calls[0]["jpeg"]=phase["picture"]
    return {"route":summarize(route,closures),"map_handoffs":calls,"phases":route["phases"]}


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    for name in ("source","notebook","game"):
        parser.add_argument(name,type=lambda p:Path(p).resolve())
    parser.add_argument("--recovery",action="store_true")
    args=parser.parse_args()
    if args.recovery:
        result=trace_recovery(args.source,args.notebook,args.game)
    else:
        closures=[]
        route=trace(args.source,args.notebook,args.game,closed_views=closures)
        result=summarize(route,closures)
    print(json.dumps(result,indent=2))
