"""Read the same pixel area in before/after photos from a previously unused course."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def sample(game, source, reference, labels):
    sys.path.insert(0, str(source))
    from agent import cave_image
    from cave_excavation import applied
    from heading import SmelterHeading
    scanner = SmelterHeading(reference.read_bytes())
    rows = {r["frame"]: r for r in map(json.loads,(game/"turns.jsonl").read_text().splitlines())}
    assert list(rows) == list(range(4,12000,4))
    report = json.loads((game/"practice.json").read_bytes())
    assert report["practice_seed_salt"] == "cave-full-price-sept19-v1" and not any(
        report[k] for k in ("agent_errors","refused","dropped"))
    orders = json.loads((game/"orders.json").read_bytes())
    assert [r["frame"] for r in orders] == [f for f,r in rows.items() if
                                             (r["tool"],r["params"]) == ("press_key",{"key":"q"})]
    out = []
    for order in orders:
        start, end = order["frame"], order.get("changed_frame")
        before = (game/f"order-{start}.jpg").read_bytes()
        digest = sha256(before).hexdigest()
        assert digest == rows[start]["image_sha256"] and labels[digest]["point"] == order["point"]
        pt = tuple(order["point"])
        preexisting = scanner.visible(cave_image(before, bands=True), pt)
        record = {"frame":start,"point":list(pt),"before":digest,"recipe":labels[digest]["recipe"],
                  "visible_before":preexisting,"visible_after":None}
        if end is not None:
            for n in range(start+4,end+1,4):
                assert applied(rows[n]["previous"],"press_key" if n==start+4 else "skip",n-4,n)
            photo = (game/f"counter-{end}.jpg").read_bytes()
            key = sha256(photo).hexdigest()
            assert key == rows[end]["image_sha256"]
            record.update(after=key,after_frame=end,visible_after=scanner.visible(cave_image(photo,bands=True),pt))
        out.append(record)
    return out


if __name__ == "__main__":
    game, source, reference, transcriptions = map(Path,sys.argv[1:])
    print(json.dumps(sample(game,source,reference,json.loads(transcriptions.read_bytes())),indent=2))
