"""Score the two 80-second repeats using the original camera oracle."""
from pathlib import Path
from runpy import run_path
import sys
from measure import BASE,HERE,read,save,score


def run(live, longer, refs, sdk, source, output, event_dir=None):
    sys.path[:0]=[str(sdk),str(source)]
    reader=run_path(str(HERE.parent/"portable-digits/browser-regular/original_fixture.py"))
    glyphs=run_path(str(BASE/"measure.py"))["template"](refs,4,reader)
    rows={}
    if event_dir is not None:
        event_dir.mkdir(exist_ok=True)
    for role in ("previous","trial"):
        key="fresh-four-"+role
        old,first=score(live/key/"game","fresh-four",role,glyphs,reader)
        new,second=score(longer/key/"game","fresh-four",role,glyphs,reader,clock_seconds=80)
        assert old["initial"]==new["initial"]
        new["original_prefix_matches"] = [m["clicked"] for m in first]==[m["clicked"] for m in second[:len(first)]]
        rows[role]=new
        if event_dir is not None:
            save(event_dir/(key+".json"),second)
    result=dict(games=rows,complete=all(r["won_s"] and not r["faults"] and not r["refused"] and not r["dropped"]
                                       for r in rows.values()))
    save(output,result)
    return result


if __name__=="__main__":
    result=run(*(Path(a).resolve() for a in sys.argv[1:]))
    print({k:(v["won_s"],v["clicks"],v["original_prefix_matches"]) for k,v in result["games"].items()})
