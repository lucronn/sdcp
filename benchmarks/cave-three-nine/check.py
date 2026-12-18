"""Recompute the optical changes, replies, externally observed actions and four-game practice checks."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from zipfile import ZipFile

from PIL import Image

from optics import (HERE, PUBLIC, FIELDS, archive_labels, baseline, compressed, corrected_positions,
                    design_glyphs, field_mask, grade, load, past, read_number)

GAMES = {"blarglike", "asteroid_capitalist", "off_line", "cavebots"}


def lines(path):
    return [json.loads(line) for line in gzip.decompress(path.read_bytes()).splitlines()]


def qualifiers():
    samples=load(HERE/"fresh-labels.json")
    grade_result=grade(samples,root=PUBLIC,designs=design_glyphs())
    labels=archive_labels()
    for past_label in [*load(HERE/"labels.json"),*samples]:
        value=labels.setdefault(past_label["mask"],past_label["printed"])
        assert value==past_label["printed"]
    earlier=past()
    for key,record in earlier["masks"].items():
        for old,new in (("old","new"),("old_practice","new_practice")):
            if record[old]!=record[new]:
                corrected_positions(record[old],record[new],labels[key])
    return labels,samples,grade_result


def measured_game(name, labels, samples, frozen):
    folder=HERE/name
    record=load(folder/"practice.json")
    rows=compressed(folder/"turns.json.gz")
    live_trial=name in ("mac-full","mac-extra")
    host="linux" if name=="linux-base" else "mac"
    limit={"linux-base":60,"mac-base":120,"mac-extra":120,"mac-full":600}[name]
    assert record["game_s"]==limit and record["wall_capped_s"] is None
    assert record["steps"]==len(rows) and [r["frame"] for r in rows]==list(range(4,limit*20,4))
    assert not any(record[k] for k in ("dropped","agent_errors","refused"))
    side="trial" if live_trial else "base"
    assert record["notebook_sha256"]==frozen["notebook"][side] and record["source_sha256"]==frozen["agent.py"][side]
    masks={}
    with ZipFile(folder/"masks.zip") as bank:
        for key in bank.namelist():
            data=bank.read(key)
            assert sha256(data).hexdigest()==key
            mask=Image.frombytes("L",(80,28),data)
            masks[key]=(baseline(mask,0,corrected=False),read_number(mask,0))
    by_frame={r["frame"]:r for r in rows}
    controls={}
    for sample in samples:
        for origin in sample["origins"]:
            if origin["run"]!=name:continue
            row=by_frame[origin["frame"]]
            path=PUBLIC/origin["path"]
            assert sha256(path.read_bytes()).hexdigest()==origin["source"]==row["sha"]
            mask=field_mask(path,origin["x"])
            assert sha256(mask.tobytes()).hexdigest()==sample["mask"]==row["masks"][FIELDS.index(origin["field"])]
            controls[origin["field"],sample["mask"]]=origin
    cases=load(folder/"cases.json")
    assert set(controls)=={(c["field"],c["mask"]) for c in cases}
    differing_fields=Counter()
    still_wrong=Counter()
    changed_calls=0
    changed_moves=[]
    for row in rows:
        assert row["issued"]==row[side]
        if row["base"]!=row["trial"]:
            changed_moves.append(row["frame"])
        if not row["masks"]:continue
        assert len(row["masks"])==3 and row["scene"]=="battle"
        old=[masks[k][0] for k in row["masks"]]
        new=[masks[k][1] for k in row["masks"]]
        assert all(r==old for r in row["base_reads"]) and all(r==new for r in row["trial_reads"])
        if row["base_reads"]!=row["trial_reads"]:
            changed_calls+=1
        for field,key,a,b in zip(FIELDS,row["masks"],old,new):
            if a!=b:
                assert (field,key) in controls
                corrected_positions(a,b,labels[key])
                differing_fields[field]+=1
                if b!=labels[key]:
                    still_wrong[field]+=1
    earlier_root=HERE.parent/"cave-practice-readback"/host
    reference=lines(earlier_root/"turns.jsonl.gz")
    if name=="mac-extra":
        reference=compressed(HERE/"holdout/before-turns.json.gz")
    compared=list(zip(rows,reference))
    same_moves=sum(r["issued"]==[p["tool"],p["params"]] for r,p in compared)
    same_images=sum(r["sha"]==p["image_sha256"] for r,p in compared)
    assert all(r["frame"]==p["frame"] for r,p in compared)
    if name=="mac-full":
        earlier_game=load(earlier_root/"practice.json")["practice"]
        assert earlier_game["seed"]==record["seed"]
        assert record["cave_digs"]["excavated"]>=earlier_game["cave_digs"]["excavated"]
        assert len(record["cave_builds"]["verified"])>=len(earlier_game["cave_builds"]["verified"])
    return dict(observations=len(rows),changed_fields=dict(differing_fields),partially_corrected_fields=dict(still_wrong),changed_balance_calls=changed_calls,
                changed_replayed_moves=changed_moves,earlier_live_turns_compared=len(compared),same_live_moves=same_moves,
                identical_jpegs=same_images,digs=record["cave_digs"]["excavated"],buildings=len(record["cave_builds"]["verified"]),
                pictured_battle_s=record["cave_survival"]["best_battle_hud_interval"]["duration_s"])


def second_seed(game, frozen):
    from zlib import crc32
    protocol=load(HERE/"holdout/protocol.json")
    before=load(HERE/"holdout/before-practice.json")
    after=load(HERE/"mac-extra/practice.json")
    rows=compressed(HERE/"holdout/before-turns.json.gz")
    normal=compressed(HERE/"mac-base/turns.json.gz")
    seed=crc32((protocol["practice_only_seed_salt"]+":cavebots").encode()) & 0xffffffff
    assert before["seed"]==after["seed"]==seed and seed!=load(HERE/"mac-base/practice.json")["seed"]
    assert before["steps"]==after["steps"]==len(rows)==599 and before["game_s"]==120
    assert before["wall_capped_s"] is None and not any(before[k] for k in ("dropped","agent_errors","refused"))
    assert before["notebook_sha256"]==protocol["base_notebook"]==frozen["notebook"]["base"]
    assert after["notebook_sha256"]==protocol["trial_notebook"]==frozen["notebook"]["trial"]
    different=[a["frame"] for a,b in zip(rows,normal,strict=True) if a["image_sha256"]!=b["sha"]]
    return dict(seed=seed,different_pictures_from_default=len(different),first_different_frame=next(iter(different),None),
                baseline_digs=before["cave_digs"]["excavated"],candidate_digs=game["digs"],
                baseline_buildings=len(before["cave_builds"]["verified"]),candidate_buildings=game["buildings"],
                baseline_gateway_score=before["gateway_row"]["score"],candidate_gateway_score=load(HERE/"holdout/after-score.json")["score"])


def circuits(host, frozen):
    archived=compressed(HERE.parent/"cave-counter-reuse"/host/"circuit.json.gz")
    previous={e["practice"]["game"]:e for e in archived["episodes"]}
    fresh=compressed(HERE/(host+"-circuit.json.gz"))
    assert set(fresh)==set(previous)==GAMES
    results={}
    for game,episode in fresh.items():
        r,turns=episode["receipt"],episode["turns"]
        assert r["notebook_sha256"]==frozen["notebook"]["trial"] and r["source_sha256"]==frozen["agent.py"]["trial"]
        assert len(turns)==r["steps"]==149 and r["game_s"]==30
        assert r["wall_capped_s"] is None and not any(r[k] for k in ("refused","dropped","agent_errors"))
        before=previous[game]["turns"]
        assert [t["frame"] for t in turns]==[t["frame"] for t in before]
        results[game]=dict(steps=len(turns),
                           same_moves=sum((a["tool"],a["params"])==(b["tool"],b["params"]) for a,b in zip(turns,before)),
                           same_pictures=sum(a["image_sha256"]==b["image_sha256"] for a,b in zip(turns,before)),
                           gateway_score=r["gateway_row"]["score"])
    return results


def first_candidate():
    before=lines(HERE.parent/"cave-practice-readback/mac/turns.jsonl.gz")
    rows=compressed(HERE/"first-run/turns.json.gz")
    run=load(HERE/"first-run/practice.json")
    frozen=load(HERE/"first-candidate.json")
    assert run["notebook_sha256"]==frozen["notebook"]["trial"] and run["source_sha256"]==frozen["agent.py"]["trial"]
    assert run["game_s"]==600 and run["wall_capped_s"] is None
    assert not any(run[k] for k in ("refused","dropped","agent_errors"))
    assert [r["frame"] for r in rows]==list(range(4,12000,4))
    assert len(rows)==run["steps"]==len(before)
    for prior,r in zip(before,rows,strict=True):
        assert r["sha"]==prior["image_sha256"] and r["frame"]==prior["frame"]
        assert r["base"]==r["trial"]==r["issued"]==[prior["tool"],prior["params"]]
    return dict(observations=len(rows),identical_moves=len(rows),
                changed_balance_calls=sum(r["base_reads"]!=r["trial_reads"] for r in rows),
                digs=run["cave_digs"]["excavated"],buildings=len(run["cave_builds"]["verified"]))


def first_linux_attempts():
    failed=load(HERE/"linux-gap.json")
    race=failed["racing"]
    assert race["turns"]==146 and race["missing"]==[164,168,172]
    calls={r["row"]["frame"]:r for r in race["timed_calls"]}
    source,timer=calls[160]["row"],calls[160]["participant"]
    ack=calls[176]["row"]["previous"]
    assert timer["frame"]==source["frame"] and timer["seconds"]==source["seconds"] and timer["ok"]
    assert ack["tool"]==source["tool"] and ack["ok"] and ack["run_frame"]==161 and ack["received_frame"]==172
    cave=failed["cave"]
    assert cave["turns"]==298 and cave["missing"]==[420]
    isolated=load(HERE/"linux-isolated-gap.json")
    assert isolated["missing"]==[524] and isolated["turns"]==148
    timed={r["row"]["frame"]:r for r in isolated["calls"]}
    delayed=timed[520]
    assert delayed["participant"]["frame"]==520 and delayed["participant"]["ok"] and timed[528]["row"]["previous"]["ok"]
    clean=compressed(HERE/"first-run/linux-circuit.json.gz")
    assert set(clean)==GAMES
    first=load(HERE/"first-candidate.json")["notebook"]["trial"]
    for game,episode in clean.items():
        assert episode["receipt"]["notebook_sha256"]==first
        assert [r["frame"] for r in episode["turns"]]==list(range(4,600,4))
    return dict(racing_missing=race["missing"],racing_relay_ms=source["relay_ms"],
                participant_wall_ms=timer["agent_wall_ns"]/1e6,
                participant_thread_cpu_ms=timer["agent_thread_cpu_ns"]/1e6,cave_missing=cave["missing"],
                isolated_racing_missing=isolated["missing"],isolated_relay_ms=delayed["row"]["relay_ms"],
                isolated_participant_wall_ms=delayed["participant"]["agent_wall_ns"]/1e6,
                first_candidate_two_renderer_threads={g:len(e["turns"]) for g,e in clean.items()})


def additional_linux_attempts():
    reports=load(HERE/"linux-additional-attempts.json")
    output={}
    for report in reports:
        name=report["run"]
        expected=299 if name=="base-repeat" else 149
        missing=[]
        for gap in report["gaps"]:
            before,after=gap["before"],gap["after"]
            missing.extend(range(before["frame"]+4,after["frame"],4))
            assert after["previous"]["ok"] and after["previous"]["tool"]==before["tool"]
            if gap["participant"]:
                r=gap["participant"]
                assert r["frame"]==before["frame"] and r["ok"] and r["relay_ms"]==before["relay_ms"]
                assert 0<=r["agent_wall_ns"]<=int(1e6*r["relay_ms"])+500
        assert missing==report["missing"] and expected==report["observations"]+len(missing)
        output[name]=missing
    expected_runs = {"lower-circuit/" + game for game in GAMES}
    expected_runs.add("base-repeat")
    assert set(output) == expected_runs
    return output


def check(*, qualified=False):
    from profile_readers import summarize
    from stage_timings import stages
    profile=load(HERE/"reader-times.json")
    assert profile["fields"]==687 and len(profile["rounds"])==14
    assert summarize(profile["rounds"],profile["fields"])==(profile["median_us_per_field"],profile["median_paired_change_us_per_field"])
    frozen=load(HERE/"frozen.json")
    labels,samples,grades=qualifiers()
    games={name:measured_game(name,labels,samples,frozen) for name in ("mac-base","linux-base","mac-full","mac-extra")}
    full=games["mac-full"]
    circuit={"mac":circuits("mac",frozen)}
    stage_inputs = {"mac-relay": 299, "linux-baseline-relay": 299}
    if qualified:
        circuit["linux"]=circuits("linux",frozen)
        stage_inputs["linux-circuit-relay"]=596
    timing = {name: stages(HERE / (name + ".json.gz"), expected=steps) for name, steps in stage_inputs.items()}
    assert full["changed_balance_calls"]>0 and not full["changed_replayed_moves"]
    assert full["identical_jpegs"]==full["same_live_moves"]==full["observations"]==2999
    retained=grades["retained_correct_glyphs_outside_development"]
    assert retained["8"]>=1 and retained["9"]>=1
    report=dict(fresh_labels=grades,games=games,circuits=circuit,relay_stages=timing,second_seed=second_seed(games["mac-extra"],frozen),
                first_candidate=first_candidate(),first_linux_attempts=first_linux_attempts(),additional_linux_attempts=additional_linux_attempts(),
                candidate_notebook=frozen["notebook"]["trial"])
    if qualified:
        report["selected_notebook"]=frozen["notebook"]["trial"]
    return report


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qualified",action="store_true",help="Require the complete four-game selection evidence on both hosts")
    print(json.dumps(check(qualified=parser.parse_args().qualified),indent=2))
