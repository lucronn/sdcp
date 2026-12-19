"""Replay the first lost model and test whether a missing border still stops the reader."""
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
from types import ModuleType, SimpleNamespace

import numpy as np
from PIL import Image
from build import new_module

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import tile_toggle as previous


def revised():
    mod=ModuleType("revised_tile_toggle")
    exec(compile(new_module(), "revised_tile_toggle.py", "exec"),mod.__dict__)
    return mod


def source(folder):
    with tarfile.open(folder/"take1.tar.gz") as tape:
        def read(name):
            return tape.extractfile("take1/"+name).read()
        info=json.loads(read("meta.json"))["info"]
        for line in read("turns.jsonl").splitlines():
            row=json.loads(line)
            im=Image.open(BytesIO(read("pictures/"+row["image"]+".jpg"))).convert("RGB")
            obs=SimpleNamespace(info=dict(info), frame=row["frame"],elapsed_s=row["elapsed_s"],last_action=row["last_action"])
            yield im,obs,row


def check(fixed=None):
    fixed = revised() if fixed is None else fixed
    old,updated=previous.TogglePuzzle(True),fixed.TogglePuzzle(True)
    events=list(source(HERE.parent/"4x4"))
    reset=split=None
    for i,(image,obs,row) in enumerate(events):
        count=len(old.effects)
        original=old.decide(image,obs)
        assert original==(row["tool"],row["params"])
        alternative=updated.decide(image,obs)
        if count and not old.effects and len(updated.effects)==count:
            assert updated.pending is not None and updated.acknowledged and updated.unknown_frames>=4
            reset=i
            saved=count
        if alternative!=original:
            split=i
            break
    assert reset is not None and split>reset
    def prior():
        policy=fixed.TogglePuzzle(True)
        for im,obs,_ in events[:reset+1]:
            policy.decide(im,obs)
        return policy
    expired=prior()
    image,obs,_=events[reset]
    late=SimpleNamespace(info=obs.info,frame=obs.frame+100,elapsed_s=expired.pending[2]+2.6,last_action=None)
    assert expired.decide(image,late)==("skip",{}) and not expired.effects and expired.pending is None
    resized=prior()
    changed=SimpleNamespace(info=dict(obs.info,width=obs.info["width"]+1),frame=obs.frame+100,elapsed_s=obs.elapsed_s+.2,last_action=None)
    assert resized.decide(image,changed)==("skip",{}) and not resized.effects and resized.pending is None

    opening,obs5,_=next(source(HERE.parent/"5x5"))
    gray=np.asarray(opening.convert("L"),dtype=np.int16)
    assert previous._read_layout(gray) is None
    xs,ys,_,_=fixed._read_layout(gray)
    assert len(xs)==len(ys)==6 and np.diff(xs).tolist()==np.diff(ys).tolist()==[48]*5
    erased=gray.copy()
    middle=xs[1]
    erased[:,middle-2:middle+3]=erased[:,middle-4:middle-3]
    assert fixed._read_layout(erased) is None
    return dict(prior_effects=saved,unreadable_frames_at_reset=4,loss_frame=events[reset][1].frame,
                changed_decision_frame=events[split][1].frame,old_click=events[split][2]["params"],
                new_click=alternative[1],preserved_until_s=2.5,lost_board_after_s=2.6,
                partially_visible_column=middle,measured_vertical_borders=list(xs),no_layout_with_column_removed=True)


if __name__=="__main__":
    print(json.dumps(check(),indent=2))
