"""Give both notebooks the same first five requests from each fresh delayed game."""
from hashlib import sha256
from itertools import islice
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def run(games, root, kit, source, before, after):
    root.mkdir(parents=True)
    sys.path[:0] = [str(kit), str(source), str(HERE.parents[3] / "unfamiliar-paddle")]
    from camera_replay import camera_turns, participant
    from kaggle_evaluation.gga_gateway import _parse_action
    from PIL import Image
    sys.path.insert(0,str(HERE.parents[2] / "flash-format/independent-modes"))
    from audit_camera import pad_boxes, inside
    from fresh_trial import registered_case, labels, read
    titles=labels() | read(HERE.parents[1]/"headings.json") | read(HERE.parents[2]/"four-sampled-colors/headings.json")
    pins={"before":read(HERE.parent/"release.json"),"after":read(HERE/"candidate.json")}
    result = {}
    for camera in ("before", "after"):
        folder = games / ("delayed-easy-" + camera)
        scored = registered_case(folder, "easy", camera, titles, pins)
        assert scored["decisions"] == 149 and scored["rounds"]
        flashes = scored["rounds"][0]["cues"]
        assert flashes and len(flashes[0]["pads"]) == 1
        first_pad = flashes[0]["pads"][0]
        photos = read(folder / "pictures.json")
        source_photo = photos[4]["image"]
        assert photos[4]["frame"] == 20
        path = folder / "pictures" / (source_photo + ".jpg")
        assert sha256(path.read_bytes()).hexdigest() == source_photo
        with Image.open(path) as im:
            target = pad_boxes(im)[first_pad]
        check = {}
        wires = {}
        for name, book in (("before", before), ("after", after)):
            assert sha256(book.read_bytes()).hexdigest() == pins[name]["notebook"]
            outputs, requests = [], []
            with participant(source, kit, book, root / (camera + "-" + name)) as (client,_):
                records = camera_turns(folder,149,client.serialize_request)
                for turn, context, _, _, message in islice(records,5):
                    reply = client.send("predict",message)
                    assert not (reply.get("meta") or {}).get("error")
                    outputs.append(list(_parse_action(reply)))
                    requests.append(context["wire_sha256"])
                    if name == camera:
                        assert outputs[-1] == [turn["tool"],turn["params"]]
            wires[name] = requests
            check[name] = outputs
        assert wires["before"] == wires["after"] and check["before"][:4] == check["after"][:4]
        answer = check["after"][-1]
        correct = answer[0] == "click" and inside(answer[1],target)
        result[camera] = {"first_cue":first_pad,"box":target,"turns":[4,8,12,16,20],"wire_sha256":wires["before"],
                          "actions":check,"recovery":correct and check["before"][-1] == ["skip",{}]}
    report = {"cameras":result, "both_recovered":all(s["recovery"] for s in result.values())}
    (root / "report.json").write_text(json.dumps(report,indent=2)+"\n")
    print({k:(r["first_cue"],r["recovery"]) for k,r in result.items()})


if __name__ == "__main__":
    run(*(Path(s).resolve() for s in sys.argv[1:]))
