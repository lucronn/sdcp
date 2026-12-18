"""Verify the printed labels, candidate reads and every changed archived counter."""
from collections import Counter
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import tarfile
from zipfile import ZipFile

from PIL import Image

from candidate import STUDY, read_number
from first_reader import read_number as first_candidate
from decoder import cave_number as baseline
from pixels import cave_ink

HERE = Path(__file__).resolve().parent
PUBLIC = HERE.parents[1]
FIELDS = ("energy","iron","stone")


def load(path):
    return json.loads(path.read_text())


def compressed(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def field_mask(path, x):
    with Image.open(path) as image:
        assert image.size == (1600,900)
        image.draft("RGB",(480,270))
        board = image.convert("RGB").resize((960,540),Image.Resampling.BILINEAR)
    return cave_ink(board.crop((x,498,x+80,526)))


def glyphs(mask):
    result = []
    previous = None
    for run in re.finditer(b"\\x01+",bytes(mask.getprojection()[0])):
        left,right = run.span()
        if previous is not None and left-previous >= 10:
            break
        glyph = mask.crop((left,0,right,mask.height))
        glyph = glyph.crop(glyph.getbbox())
        result.append(sha256(bytes(glyph.size)+glyph.tobytes()).hexdigest())
        previous = right
    return result


def corrected_positions(old, new, printed):
    before,after,label=map(str,(old,new,printed))
    assert len(before)==len(after)==len(label)
    changes=[i for i,(a,b) in enumerate(zip(before,after)) if a!=b]
    assert changes and all(after[i]==label[i] for i in changes), (old,new,printed)
    return len(changes)


def design_glyphs():
    reported = field_mask(HERE.parent / "cave-counter-reuse/before.jpg",416)
    keys = {"3": {glyphs(reported)[1]}, "8": set(), "9": set()}
    for sample in ("009","017","032","040"):
        with Image.open(STUDY / "labels" / (sample+"-input.png")) as im:
            keys["9"].add(glyphs(cave_ink(im))[0])
    samples={s["id"]:s for s in load(HERE/"labels.json")}
    for i,index in ((7,1),(15,0),(29,1),(34,2),(20,1)):
        s=samples[i]
        keys[str(s["printed"])[index]].add(glyphs(field_mask(PUBLIC/s["path"],s["x"]))[index])
    tuned=load(HERE/"earlier-print-sources.json")[-1]["mask"]
    with ZipFile(STUDY/"split/field-masks.zip") as z:
        data=next(raw for n in z.namelist() if sha256(raw:=z.read(n)).hexdigest()==tuned)
        keys["9"].add(glyphs(Image.frombytes("L",(80,28),data))[2])
    return keys


def reported_frames():
    previous=HERE.parent/"cave-counter-reuse"
    expected={r["frame"]:r["jpeg"] for r in compressed(previous/"mac/pixels.json.gz")}
    frames=[]
    with tarfile.open(previous/"iron-pictures.tar.xz") as pictures:
        for member in pictures:
            frame=int(Path(member.name).stem)
            data=pictures.extractfile(member).read()
            assert sha256(data).hexdigest()==expected[frame]
            mask=field_mask(BytesIO(data),416)
            assert baseline(mask,0,corrected=False)==baseline(mask,0,corrected=True)==19
            assert read_number(mask,0)==read_number(mask,0,practice=True)==13
            frames.append(frame)
    assert len(set(frames))==32
    return dict(originals=len(frames),previous=19,candidate=13)


def grade(samples, *, root, designs):
    counts = Counter()
    unique = {k:set() for k in designs}
    held = {k:set() for k in designs}
    recovered = {k:set() for k in designs}
    retained = {k:set() for k in designs}
    different = []
    remaining = []
    for s in samples:
        path = root/s["path"]
        assert sha256(path.read_bytes()).hexdigest()==s["source"]
        mask = field_mask(path,s["x"])
        assert sha256(mask.tobytes()).hexdigest()==s["mask"]
        old,new = baseline(mask,0,corrected=False),read_number(mask,0)
        old_practice,new_practice = baseline(mask,0,corrected=True),read_number(mask,0,practice=True)
        want = s["printed"]
        for name,reading in (("old",old),("new",new),("old_practice",old_practice),("new_practice",new_practice)):
            counts[name+"_correct"] += reading==want
        assert old != want or new == want
        assert old_practice != want or new_practice == want
        if old!=new:
            counts["corrected_participant_digits"]+=corrected_positions(old,new,want)
            counts["changed_fields_fully_correct"]+=new==want
            counts["changed_fields_still_wrong"]+=new!=want
        if old_practice!=new_practice:
            corrected_positions(old_practice,new_practice,want)
        if new!=old or new_practice!=old_practice:
            different.append(dict(id=s["id"],field=s["field"],before=old,after=new,source=s["source"]))
        if new!=want:
            remaining.append(dict(id=s["id"],field=s["field"],printed=want,read=new))
        digits = glyphs(mask)
        for index,(ch,key) in enumerate(zip(str(want),digits)):
            if len(digits)!=len(str(want)) or ch not in unique:
                continue
            unique[ch].add(key)
            if key not in designs[ch]:
                held[ch].add(key)
                if old==new==want:
                    retained[ch].add(key)
                if len(str(old))==len(str(new))==len(str(want)) and str(old)[index]!=ch and str(new)[index]==ch:
                    recovered[ch].add(key)
            if ch=="9" and old==want:
                counts["correct_nines_retained"] += 1
                assert new==want and str(new)[index]=="9"
    return dict(fields=len(samples),scores=dict(counts),distinct_glyphs={k:len(v) for k,v in unique.items()},
                glyphs_outside_development={k:len(v) for k,v in held.items()},
                retained_correct_glyphs_outside_development={k:len(v) for k,v in retained.items()},
                corrected_glyphs_outside_development={k:len(v) for k,v in recovered.items()},
                changed=different,remaining_errors=remaining)


def past():
    counts = {}
    changed = {}
    for arm in ("base","split","confirm","digit"):
        folder = STUDY / arm
        frames = compressed(folder/"field-frames.json.gz")
        reads = {}
        with ZipFile(folder/"field-masks.zip") as bank:
            for member in bank.namelist():
                data = bank.read(member)
                mask = Image.frombytes("L",(80,28),data)
                reads[int(member)] = (sha256(data).hexdigest(),baseline(mask,0,corrected=False),read_number(mask,0),
                                      baseline(mask,0,corrected=True),read_number(mask,0,practice=True))
        policy_fields = practice_fields = 0
        for frame,*ids in frames:
            for field,idx in zip(FIELDS,ids,strict=True):
                key,a,b,c,d = reads[idx]
                policy_fields += a!=b
                practice_fields += c!=d
                if a!=b or c!=d:
                    entry = changed.setdefault(key,dict(field=field,old=a,new=b,old_practice=c,new_practice=d,occurrences=0))
                    assert (field,a,b,c,d)==tuple(entry[k] for k in ("field","old","new","old_practice","new_practice"))
                    entry["occurrences"] += 1
        counts[arm] = dict(fields=3*len(frames),participant_changes=policy_fields,practice_changes=practice_fields)
    return dict(games=counts,masks=changed)


def prior_labels():
    groups = (("mixed",STUDY/"labels"),("linux",STUDY.parent/"reconciliation/digit-check"))
    result = {}
    for name,bank in groups:
        counts = Counter()
        for item in load(bank/"labels.json"):
            if name=="mixed":
                want,source,x = item["printed"],item["source"],item["left"]
                crop = bank/(item["id"]+"-input.png")
            else:
                want,source = item["label"],item["source_sha256"]
                x = dict(energy=123,iron=416,stone=749)[item["resource"]]
                crop = bank/f"{item['id']:03}-read.png"
            path = bank/"sources"/(source+".jpg")
            assert sha256(path.read_bytes()).hexdigest()==source
            mask = field_mask(path,x)
            with Image.open(crop) as im:
                assert cave_ink(im).tobytes()==mask.tobytes()
            for practice in (False,True):
                old,new = baseline(mask,0,corrected=practice),read_number(mask,0,practice=practice)
                assert old!=want or new==want
                assert old is not None or new is None
                prefix = "practice" if practice else "participant"
                counts[prefix+"_before"] += old==want
                counts[prefix+"_after"] += new==want
            counts["labels"] += 1
        result[name] = dict(counts)
    return result


def archive_labels():
    labels={}
    for source,answer in (("earlier-print-sources","earlier-print-labels"),("archived-lower-samples","archived-lower-labels")):
        for sample,want in zip(load(HERE/(source+".json")),load(HERE/(answer+".json")),strict=True):
            assert labels.setdefault(sample["mask"],want)==want
    return labels


def pictured_archive():
    labels=archive_labels()
    refs=load(HERE/"archive-colour-sources.json")
    original=compressed(HERE/"first-run/turns.json.gz")
    frames={r["frame"]:r for r in original}
    samples=[]
    positions={123:"energy",416:"iron",749:"stone"}
    for i,(key,ref) in enumerate(sorted(refs.items()),1):
        row=frames[ref["frame"]]
        field=positions[ref["x"]]
        assert row["sha"]==ref["source"] and key==row["masks"][FIELDS.index(field)]
        samples.append(dict(id=i,mask=key,field=field,printed=labels[key],**ref))
    graded=grade(samples,root=PUBLIC,designs=design_glyphs())
    first_scores=Counter()
    for sample,printed in zip(load(HERE/"earlier-print-sources.json"),load(HERE/"earlier-print-labels.json"),strict=True):
        key=sample["mask"]
        path=HERE/"sources"/(sample["source"]+".jpg")
        row=frames[sample["frame"]]
        assert sha256(path.read_bytes()).hexdigest()==sample["source"]==row["sha"]
        mask=field_mask(path,416)
        assert sha256(mask.tobytes()).hexdigest()==key==row["masks"][1]
        readings=[baseline(mask,0,corrected=False),first_candidate(mask,0),read_number(mask,0)]
        for stage,value in zip(("baseline","first","second"),readings):
            first_scores[stage]+=value==printed
        if printed==239:
            assert readings==[298,238,239]
    return dict(coloured_fields=len(refs),first_examples=dict(first_scores),scores=graded["scores"],
                held_out_shapes=graded["glyphs_outside_development"],
                corrected_held_out_shapes=graded["corrected_glyphs_outside_development"])


def regression_fixture():
    labels={r["id"]:r for r in load(HERE/"labels.json")}
    examples=[(PUBLIC/labels[i]["path"],labels[i]["x"],labels[i]["printed"]) for i in (11,9,34,15,7,22,28)]
    last=load(HERE/"earlier-print-sources.json")[-1]
    examples.append((HERE/"sources"/(last["source"]+".jpg"),416,239))
    with Image.open(HERE/"cave-three-nine.png") as fixture:
        for i,(source,x,printed) in enumerate(examples):
            mask=field_mask(source,x)
            assert fixture.crop((0,i*28,80,(i+1)*28)).tobytes()==mask.tobytes()
            clipped=Image.new("L",mask.size)
            clipped.paste(mask,(0,-4))
            for practice in (False,True):
                assert read_number(mask,0,practice=practice)==printed
                assert read_number(clipped,0,practice=practice) is None
    return dict(pictured_fields=len(examples),clipped_fields_rejected=len(examples))


def changed_archive(study):
    labels=archive_labels()
    assert set(study["masks"])<=labels.keys()
    counts=Counter()
    partial=[]
    for key,record in study["masks"].items():
        old,new,want=record["old"],record["new"],labels[key]
        if old!=new:
            fixed=corrected_positions(old,new,want)
            repeats=record["occurrences"]
            counts["corrected_digit_occurrences"]+=fixed*repeats
            counts["changed_fields"]+=repeats
            counts["fully_corrected_fields"]+=(new==want)*repeats
            if new!=want:
                partial.append(dict(old=old,new=new,printed=want,occurrences=repeats))
        a,b=record["old_practice"],record["new_practice"]
        if a!=b:corrected_positions(a,b,want)
    return dict(unique_changed_fields=len(study["masks"]),counts=dict(counts),partially_corrected=partial)


if __name__ == "__main__":
    earlier=past()
    print(json.dumps(dict(original_pictures=grade(load(HERE/"labels.json"),root=PUBLIC,designs=design_glyphs()),
                          reported=reported_frames(), earlier_labels=prior_labels(), earlier_games=earlier,
                          archived_prints=changed_archive(earlier),original_colours=pictured_archive(),
                          regression_fixture=regression_fixture()),indent=2))
