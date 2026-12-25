"""Recompute the practice selection checks from the independently scored recordings and saves."""
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
OPTICS = HERE.parent
SPELLING = OPTICS.parent


def read(path):
    return json.loads(path.read_bytes())


def cards(rows, role):
    positive = [r for r in rows if r["expected"] is not None]
    negative = [r for r in rows if r["expected"] is None]
    return dict(available=len(positive), found=sum(r[role]["correct"] for r in positive),
                negative=len(negative), withheld=sum(r[role]["point"] is None for r in negative),
                wrong=sum(not r[role]["correct"] and r[role]["point"] is not None for r in rows))


def result():
    release, pkg, hosted = [read(HERE/name) for name in ("release.json","package.json","hosted.json")]
    cold = read(OPTICS/"candidate.json")
    cells = read(HERE/"notebook-cells.json")
    panel = read(OPTICS/"fresh-panel.json")["cases"]
    fallback = read(OPTICS/"missing-engine.json")["cases"]
    private = read(OPTICS/"kaggle-pixels.json")
    request_rows = private["rows"]
    old, new = cards(panel,"previous"), cards(panel,"trial")
    gates = {
        "same_optical_code":cells["changed"]==["server"] and cells["before"]==cold["notebook"]
                            and cells["after"]==release["notebook"],
        "private_offline_save":hosted["release_notebook"]==pkg["notebook"]==release["notebook"]
                               and hosted["status"]=="COMPLETE" and hosted["is_private"] and not hosted["enable_internet"]
                               and not hosted["enable_gpu"] and hosted["source_cells"]==30
                               and pkg["native_helpers"]==hosted["compiled_helpers_in_output"] and pkg["installed_tests"]==891,
        "fresh_panel":old["available"]==new["available"]==12 and new["found"]>=old["found"]+3
                        and new["withheld"]==new["negative"]==12 and new["wrong"]==0,
        "absent_engine":len(fallback)==len(panel) and all(a["camera"]==b["camera"]
                        and a["trial"]==a["previous"]==b["previous"] for a,b in zip(fallback,panel,strict=True)),
        "kaggle_same_pixels":private["english_ready"] and private["notebook"]==cold["notebook"] and
                             len(request_rows)==len(panel) and all(r["camera"]==s["camera"] and
                             r["point"]==s["trial"]["point"] for r,s in zip(request_rows,panel,strict=True)),
    }
    known = [r for name in ("development.json","previous-panel.json","first-fresh-panel.json")
             for r in read(OPTICS/name)["cases"]]
    gates["recorded_controls"] = len(known)==55 and all(not r["previous"]["correct"] or r["trial"]["correct"] for r in known)
    startup = read(HERE/"mac-startup.json")
    delta = median(r["cold"]["first_reply_ms"]-r["prepared"]["first_reply_ms"] for r in startup["rows"])
    gates["first_reply"] = len(startup["rows"])==8 and delta>=30 and all(r["cold"]["wire"]==r["prepared"]["wire"]
                           and r["cold"]["point"]==r["prepared"]["point"] for r in startup["rows"])
    hosts = {}
    for host in ("mac","ubuntu"):
        games = read(HERE/(host+"-games.json"))
        played, dup = games["serif"]["trial"],games["serif-duplicate"]["trial"]
        first = (played["camera"].get("actions") or [{}])[0]
        gates[host+"_timed_game"] = (played["rounds"] is not None and played["rounds"]>=3 and first.get("requested")==4
                                   and first.get("applied",99)<=8 and first.get("target")=="Easy Mode" and
                                   all(games[k]["previous"]["opening"]==games[k]["trial"]["opening"] and
                                       games[k]["previous"]["seed"]==games[k]["trial"]["seed"] and
                                       games[k]["trial"]["pictures"]==596 and games[k]["trial"]["decisions"]==149 and
                                       not any(games[k]["trial"]["errors"].values()) for k in games))
        gates[host+"_duplicates"] = dup["clicks"]==0 and dup["rounds"]==0
        stock = read(HERE/(host+"-stock.json"))
        gates[host+"_stock"] = (stock["passed"] and stock["kit_files"]==102 and len(stock["games"])==4 and
                               all(r["matching_controls"]==r["matching_pictures"]==149 for r in stock["games"].values()))
        if host=="ubuntu":
            gates["offline_saves"] = stock["save_layouts"]==["flat","nested"]
        rehearsal = read(HERE/(host+"-boundaries.json"))
        gates[host+"_32_episodes"] = (rehearsal["status"]=="matched" and set(rehearsal["orders"])=={"forward","reverse"}
                                      and all(r["matches_fresh"]==r["matches_live"]==r["turns"]==6418
                                              and r["first_actions_matched"]==32 for r in rehearsal["orders"].values())
                                      and rehearsal["sensitivity"]["first_difference"]["frame"]==48)
        hosts[host] = dict(serif_rounds=played["rounds"],serif_first_reply_ms=played["first_reply_ms"],
                           first_control=played["first_reply"], first_point=played["first_point"],
                           first_camera_confirmation=first or None, missing_updates=played["camera"].get("missing_decisions", []),
                           duplicate_clicks=dup["clicks"],decisions=played["decisions"],pictures=played["pictures"])
    downloaded = read(HERE/"public-mac-game.json")["serif"]
    before, after = downloaded["previous"], downloaded["trial"]
    gates["new_public_download"] = (before["opening"]==after["opening"] and before["seed"]==after["seed"] and
                                    before["rounds"]==0 and after["rounds"] is not None and after["rounds"]>=3 and
                                    all(r["pictures"]==596 and r["decisions"]==149 for r in downloaded.values()))
    return dict(notebook=release["notebook"], eligible=all(gates.values()), gates=gates, hosts=hosts,
                first_reply_ms=startup["summary"], paired_first_reply_saving_ms=round(delta,3),
                fresh_controls={"previous":old,"with_desktop_reader":new}, known_controls=cards(known,"trial"),
                public_download_rounds=[before["rounds"],after["rounds"]])


if __name__=="__main__":
    print(json.dumps(result(),indent=2))
