"""Compare the first four delivered pictures against the normal court, in screen coordinates."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import tarfile

import numpy as np
from PIL import Image
from courts import HERE, RALLY


def verify(reference, folder, case, host):
    refpins=json.loads((HERE.parent/"archives.json").read_bytes())
    assert sha256(reference.read_bytes()).hexdigest()==refpins[host+"-wide-trial.tar.gz"]["sha256"]
    sensor=run_path(str(RALLY/"audit.py"))["observations"]
    now=json.loads((folder/"pictures.json").read_bytes())[0]
    size=(now["info"]["width"],now["info"]["height"])
    assert size==(960,680)
    rows=[]
    with tarfile.open(reference) as raw:
        original=json.load(raw.extractfile("pictures.json"))[0]
        assert original["info"]["controls"]!=now["info"]["controls"]
        for (t,old),(s,new) in zip(original["recent"],now["recent"],strict=True):
            assert t==s
            a=raw.extractfile("pictures/"+old+".jpg").read()
            b=(folder/"pictures"/(new+".jpg")).read_bytes()
            assert sha256(a).hexdigest()==old and sha256(b).hexdigest()==new
            first=sensor(a,size)
            mirrored=sensor(b,size,dark_ink=case=="mirrored-inverted")
            # Both readers express x as distance toward the side in question.
            pair=first["right"][1],mirrored["left"][1]
            assert pair[0] and pair[1] and np.max(np.abs(np.subtract(*pair)))<=1.5
            assert not first["left"][1] and not mirrored["right"][1]
            with Image.open(BytesIO(b)) as pic:
                field=np.asarray(pic.convert("L"))
            paddle=int(np.median(field[332:348,138:146]))
            background=int(np.median(field[332:348,166:174]))
            signed=paddle-background
            assert signed<=-200 if case=="mirrored-inverted" else signed>=200
            rows.append(dict(seconds=t,normal_picture=old,picture=new,
                             original_right_ball=pair[0],new_left_ball=pair[1],
                             paddle_brightness=paddle,court_brightness=background))
    assert len(rows)==4
    return rows
