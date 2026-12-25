"""Check the first answer through the two pinned notebook servers on the original recordings."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def run(games, dest, source, kit, before, after):
    sys.path[:0] = [str(HERE.parent), str(source), str(kit)]
    from first_cue import first_cue
    books = {"before": before, "after": after}
    for role, pin in (("before", HERE.parent / "release.json"), ("after", HERE / "candidate.json")):
        assert sha256(books[role].read_bytes()).hexdigest() == json.loads(pin.read_bytes())["notebook"]
    result = first_cue(games, dest, source, kit, books)
    verify(games,result)
    (dest / "audited.json").write_text(json.dumps(result,indent=2) + "\n")


def verify(games, result):
    from PIL import Image
    sys.path.insert(0,str(HERE.parents[2] / "flash-format/independent-modes"))
    from audit_camera import pad_boxes, centers, differs, inside, swatch
    first = result["cases"][0]["moves"][:4]
    for row in result["cases"]:
        assert row["moves"][:4] == first and row["moves"][-1]["frame"] == 20
        path = games / ("easy-" + row["camera"])
        rows = json.loads((path / "pictures.json").read_bytes())
        photos = {round(t*20): k for item in rows[:5] for t,k in item["recent"]}
        def picture(tick):
            file = path / "pictures" / (photos[tick] + ".jpg")
            assert sha256(file.read_bytes()).hexdigest() == photos[tick]
            with Image.open(file) as camera:
                return camera.convert("RGB")
        restored = picture(20)
        boxes = pad_boxes(restored)
        spots = centers(boxes)
        resting = {name: swatch(restored, point) for name,point in spots.items()}
        lit = {}
        for tick in range(11,21):
            image = picture(tick)
            lit[tick] = [name for name,point in spots.items() if differs(swatch(image,point),resting[name])]
        assert all(changes in ([], ["green"]) for changes in lit.values())
        assert any(changes == ["green"] for changes in lit.values()) and not lit[20]
        early = (row["camera"] == "trial") != row["one_picture_exchanged"]
        tool, coords = row["moves"][-1]["action"]
        if early or row["player"] == "after":
            assert tool == "click" and inside(coords, boxes["green"])
        else:
            assert (tool, coords) == ("skip", {})
        row["green_box"] = boxes["green"]
        row["photographed_green_ticks"] = [tick for tick, colors in lit.items() if colors]
    print("All eight registered prefixes and first answers match")



if __name__ == "__main__":
    run(*(Path(x).resolve() for x in sys.argv[1:]))
