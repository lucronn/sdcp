"""Find the pictured returns to the starting mark between the controller's readings."""

from functools import cache
from io import BytesIO
import json
import tarfile

from PIL import Image
from check import HERE, shared


def measure():
    frames, images = shared["read"](HERE / "spectator.tar.xz")
    measured = json.loads((HERE / "results.json").read_bytes())
    locate = shared["step_tools"]["controller_patch"]
    result = {}
    with tarfile.open(HERE / "originals.tar.gz") as tape:
        for name, run in measured["moves"].items():
            motion = json.load(tape.extractfile("evidence/" + name + ".json"))
            x, y, w, h = motion["bounds"]
            px, py = motion["reference_top_left"]
            anchors = run["spectator_frames"]

            @cache
            def crop(key):
                with Image.open(BytesIO(images[key])) as im:
                    return shared["grey"](im.crop((x, y - 80, x + w, y - 80 + h)))

            initial = crop(frames[anchors[0]]["picture"])
            target = run["spectator"][1]

            @cache
            def position(key):
                return locate(initial, crop(key), px, py)

            assert [position(frames[i]["picture"]) for i in anchors] == run["spectator"]
            records = []
            # The outbound observation already proves the crate has moved off the mark.
            for i in range(anchors[2], anchors[-1] + 1):
                source = frames[i]
                key = source["picture"]
                offset = position(key) - target
                if abs(offset) <= 4 or i == anchors[-1]:
                    for shift in (-7, 6):
                        other = (
                            locate(initial, crop(key), px + shift, py) - shift - target
                        )
                        assert abs(other - offset) <= 2
                records.append(
                    dict(
                        index=i,
                        spectator_seconds=round(
                            (source["ns"] - frames[anchors[2]]["ns"]) / 1e9, 3
                        ),
                        offset_px=offset,
                        controller_reading=i in anchors,
                        picture=key,
                    )
                )
            closest = min(records, key=lambda r: abs(r["offset_px"]))
            near = [r for r in records if abs(r["offset_px"]) <= 4]
            result[name] = dict(
                target_x=target,
                closest=closest,
                final=records[-1],
                in_range_deliveries=len(near),
                in_range_pictures=len({r["picture"] for r in near}),
                in_range_controller_readings=sum(r["controller_reading"] for r in near),
                records=records,
            )
    return result


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
