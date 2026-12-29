"""Check a real SDK episode and make the rejection cases on disposable copies."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


sys.path.insert(0, str(Path(__file__).resolve().parent))
import recordings
import tour


def check(ctx, root):
    source, plan = tour.prepare_set(ctx, "pairing")
    game = "field"
    case = plan["cases"][game]
    role = "reference"
    cards = ctx["archive"]["cards"](source, game)
    schema = ctx["schema"]
    known = recordings.recorded(schema, source, game, cards, root)
    folder = root / "pairs/field-reference"
    pin = plan["books"][role]
    assert pin == ctx["plan"]["books"]["r19"]
    grade = tour.measure(ctx, folder, case, pin, plan["agents"][role]["agent.py"], cards[role])
    assert tour.compare(grade, grade) == dict(first_change=None, common_pictures=596)
    client = ctx["players"]["r19"][0]
    camera = ctx["readers"][1]
    first = tour.probe(client, folder, camera)
    assert first["turns"] == 149 and first["change"] is None
    assert first["requests"] == cards[role]["ordered_requests"]

    archive = root / "camera.tar.xz"
    pictures = sorted((folder / "pictures").iterdir())
    assert len(pictures) >= 2
    del known[pictures[-1].name]
    storage = recordings.pack(schema, ctx["archive"]["write"], folder, known, archive)
    assert storage["reused"] > 0 and storage["added"] == 1
    copy = root / "restored"
    recordings.restore(schema, archive, known, copy)
    assert tour.measure(ctx, copy, case, pin, plan["agents"][role]["agent.py"], cards[role]) == grade

    turns = copy / "turns.jsonl"
    original = turns.read_bytes()
    for index in (0, 148):
        rows = [json.loads(line) for line in original.splitlines()]
        row = rows[index]
        if row["tool"] == "skip":
            row.update(tool="press_key", params={"key": "Space"})
        else:
            row.update(tool="skip", params={})
        turns.write_text("".join(json.dumps(row) + "\n" for row in rows))
        bad = tour.probe(client, copy, camera)
        assert bad["turns"] == index + 1 and bad["change"]["frame"] == 4 * (index + 1)
    turns.write_bytes(original)

    ledger = copy / "camera-requests.jsonl"
    rows = ledger.read_bytes().splitlines()
    old = rows[0]
    rows[0] = json.dumps(dict(json.loads(old), wire_sha256="0" * 64)).encode()
    ledger.write_bytes(b"\n".join(rows) + b"\n")
    try:
        tour.probe(client, copy, camera)
    except ValueError as exc:
        assert "Restored organizer request differs" in str(exc)
    else:
        raise AssertionError("Changed wire accepted")
    rows[0] = old
    ledger.write_bytes(b"\n".join(rows) + b"\n")

    jpeg = copy / "pictures" / pictures[-1].name
    jpeg.write_bytes(b"broken")
    try:
        tour.probe(client, copy, camera)
    except ValueError as exc:
        assert "Picture differs" in str(exc)
    else:
        raise AssertionError("Broken picture accepted")
    print(json.dumps(dict(requests=first["requests"], verified_turns=149, mismatches=[4, 596],
                          rejected=["wire", "picture"], round_trip=storage), indent=2))


if __name__ == "__main__":
    args = tour.options(ArgumentParser(description=__doc__))
    with tour.session(args) as ctx, TemporaryDirectory() as tmp:
        check(ctx, Path(tmp).resolve())
