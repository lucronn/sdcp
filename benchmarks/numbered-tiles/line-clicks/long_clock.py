"""Score the two 80-second repeats using the original camera oracle."""
from pathlib import Path
from runpy import run_path
import sys
from measure import BASE,HERE,expected_line,read,save,score


def compare_completed_routes(old,new):
    """Count contiguous straight strokes in the independently observed previous game."""
    groups=[]
    direction=None
    for event in old:
        delta=event["board"].index(0)-event["from_board"].index(0)
        assert event["tiles"]==1
        if delta!=direction:
            groups.append([])
        groups[-1].append(event)
        direction=delta
    for group in groups:
        after,length=expected_line(group[0]["from_board"],group[-1]["clicked"],4)
        assert after==group[-1]["board"] and length==len(group)
    prefix=0
    for group,event in zip(groups,new):
        if group[-1]["board"]!=event["board"]:
            break
        prefix+=1
    report=dict(previous_unit_clicks=len(old),previous_combined=len(groups),trial_clicks=len(new),
                common_clicks=prefix,previous_combined_remaining=len(groups)-prefix,
                trial_remaining=len(new)-prefix)
    if prefix:
        report.update(shared_board=new[prefix-1]["board"],previous_seconds=groups[prefix-1][-1]["seconds"],
                      trial_seconds=new[prefix-1]["seconds"])
    return report


def run(live, longer, refs, sdk, source, output, event_dir=None):
    sys.path[:0]=[str(sdk),str(source)]
    reader=run_path(str(HERE.parent/"portable-digits/browser-regular/original_fixture.py"))
    glyphs=run_path(str(BASE/"measure.py"))["template"](refs,4,reader)
    rows={}
    events={}
    if event_dir is not None:
        event_dir.mkdir(exist_ok=True)
    for role in ("previous","trial"):
        key="fresh-four-"+role
        old,first=score(live/key/"game","fresh-four",role,glyphs,reader)
        new,second=score(longer/key/"game","fresh-four",role,glyphs,reader,clock_seconds=80)
        assert old["initial"]==new["initial"]
        new["original_prefix_matches"] = [m["clicked"] for m in first]==[m["clicked"] for m in second[:len(first)]]
        rows[role]=new
        events[role]=second
        if event_dir is not None:
            save(event_dir/(key+".json"),second)
    result=dict(games=rows,complete=all(r["won_s"] and not r["faults"] and not r["refused"] and not r["dropped"]
                                       for r in rows.values()))
    if result["complete"]:
        result["camera_route_comparison"]=compare_completed_routes(events["previous"],events["trial"])
    save(output,result)
    return result


if __name__=="__main__":
    result=run(*(Path(a).resolve() for a in sys.argv[1:]))
    print({k:(v["won_s"],v["clicks"],v["original_prefix_matches"]) for k,v in result["games"].items()})
