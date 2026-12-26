"""Re-read the scoreboard and the formerly late reply from the optimized Linux game."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent


def verify(bundle, calibration, kit):
    sys.path[:0]=[str(kit), str(HERE.parents[4]/"unfamiliar-paddle"), str(HERE.parents[2])]
    from kaggle_evaluation.core.relay import Client
    from camera_replay import camera_turns
    from scores import printed_counter, fixed_counter
    anchors=json.loads((HERE.parents[1]/"ubuntu-anchors.json").read_bytes())
    refs={}
    for score,(_,key) in anchors.items():
        raw=(calibration/"pictures"/(key+".jpg")).read_bytes()
        assert sha256(raw).hexdigest()==key
        refs[int(score)]=printed_counter(raw)[0]
    with TemporaryDirectory() as tmp,tarfile.open(bundle) as archive:
        folder=Path(tmp)/"live"
        archive.extractall(tmp,filter="data")
        practice=json.loads((folder/"practice.json").read_bytes())
        pkg=json.loads((HERE/"package.json").read_bytes())
        assert practice["notebook_sha256"]==pkg["notebook"] and practice["steps"]==149
        assert not any(practice[k] for k in ("agent_errors","refused","dropped"))
        turns={t["frame"]:t for t,*_ in camera_turns(folder,149,Client("127.0.0.1").serialize_request)}
        assert sorted(turns)==list(range(4,597,4))
        assert all(turns[t]["previous"]["ok"] for t in sorted(turns)[1:])
        scores=fixed_counter(folder,refs)
        assert scores["camera_frames"]==596 and scores["unreadable"]==0
        assert [r["score"] for r in scores["changes"]]==list(range(scores["peak"]+1))
        reply=turns[532]["previous"]
        return {"scores":scores,"decisions":len(turns),"unobserved":practice["decision_grid"]["unobserved_points"],
                "at_528":{"jpeg":turns[528]["image_sha256"],"tool":turns[528]["tool"],
                          "relay_ms":turns[528]["relay_ms"],"received_frame":reply["received_frame"],
                          "run_frame":reply["run_frame"],"acknowledged":reply["ok"]},"notebook":pkg["notebook"]}


if __name__=="__main__":
    print(json.dumps(verify(*map(Path,sys.argv[1:])),indent=2))
