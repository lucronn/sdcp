"""Repeat the previous live JPEG for one camera timestamp in this practice experiment."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def play_delayed(source, kit, book, output):
    sys.path[:0] = [str(source), str(kit), str(HERE.parents[3] / "unfamiliar-paddle")]
    import practice_notebook as practice
    from play import play
    from_labelled = practice.without_game_labels
    original = {}

    def remember(tick, jpeg):
        data = bytes(jpeg)
        if original.setdefault(tick, data) != data:
            raise ValueError("Camera changed an already observed frame")

    def delay(packet):
        packet = from_labelled(packet)
        fps = packet["info"]["fps"]
        assert fps == 20
        for key in ("frames", "history"):
            for seconds, jpeg in packet[key]:
                tick = round(seconds * fps)
                if tick in (9, 10):
                    remember(tick, jpeg)
        if 10 not in original:
            return packet
        patch_fields = {}
        for key in ("frames", "history"):
            if any(round(t * fps) == 10 for t, _ in packet[key]):
                patch_fields[key] = [(t, original[9] if round(t * fps) == 10 else b) for t,b in packet[key]]
        if packet["frame"] == 10:
            patch_fields["image"] = original[9]
        return dict(packet, **patch_fields) if patch_fields else packet

    with patch.object(practice, "without_game_labels", delay):
        play(source, kit, book, output, "memory", .5, "2029-03-17", "first-fading-control")
    if set(original) != {9, 10}:
        raise ValueError("The two registered pictures never reached the gateway")
    hashes = {}
    for tick, data in original.items():
        (output / f"original-{tick}.jpg").write_bytes(data)
        hashes[str(tick)] = sha256(data).hexdigest()
    packets = json.loads((output / "pictures.json").read_bytes())
    copies = [digest for row in packets for t,digest in row["recent"] if round(t * 20) == 10]
    assert copies == [hashes["9"]]
    (output / "delay.json").write_text(json.dumps({"original": hashes, "delivered_at_10": copies[0]}, indent=2) + "\n")


if __name__ == "__main__":
    play_delayed(*(Path(s).resolve() for s in sys.argv[1:]))
