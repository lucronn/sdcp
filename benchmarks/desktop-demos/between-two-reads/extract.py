"""Extract the measured watch and independent camera from the original SDCP archives."""
import argparse
import base64
from bisect import bisect_right
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

from PIL import Image


def write_picture(folder, pixels):
    image = Image.fromarray(pixels)
    buf = BytesIO()
    image.save(buf, format="PNG")
    data = buf.getvalue()
    name = sha256(data).hexdigest()
    (folder / (name + ".png")).write_bytes(data)
    return name


def extract(project, output):
    sys.path.insert(0, str(project.resolve()))
    from deploy.vps.returning_ink import TONES, analyze_field
    from experiments.word_context.optics import camera, member

    study = project / "openspec/changes/watch-a-reading-on-presented-frames/research"
    frames = output / "frames"
    frames.mkdir(exist_ok=True, parents=True)
    cases = []
    for split in ("holdout", "bands"):
        for app in ("mousepad", "gnome-text-editor"):
            record = json.loads((study / split / f"live-{app}.json").read_bytes())
            archive = study / split / "guest" / record["trial"] / "records.tar.gz"
            assert sha256(archive.read_bytes()).hexdigest() == record["archive"]
            with tarfile.open(archive) as outer, tarfile.open(fileobj=BytesIO(member(outer, "guest.tar.gz"))) as guest:
                owner = json.loads(member(guest, "./owner.json"))
                assert owner["run"] == record["run"] and record["agent_images"] == 0
                times, keys, captures = camera(BytesIO(member(guest, "./fronts.qrf.gz")),
                                               owner["run"], [0, 0, 256, 256], raster=(256, 256))
            frame_ids = [f for f, _ in times]
            for row, reference in zip(owner["records"], record["rows"], strict=True):
                x, y, w, h = row["dest"]
                left, top = max(0, x-18), max(0, y-9)
                right, bottom = min(256, x+w+50), min(256, y+h+9)
                anchor = owner["grants"][row["anchor"]]
                with Image.open(BytesIO(base64.b64decode(anchor["reply"]["png_base64"], validate=True))) as im:
                    source = im.convert("RGBA").tobytes()
                assert sha256(source).hexdigest() == anchor["reply"]["metadata"]["pixel_sha256"]
                shape = analyze_field(source, w, h)
                assert shape and shape.enclosed
                tones = {tone: i for i, tone in enumerate(TONES, 1)}
                labels = bytes(tones[t] if r else 0 for r, t in zip(shape.ranks, shape.normalized, strict=True))
                late = row["late"]["receipt"]
                assert late["state"] == "present" and late["first_gap"] == late["drops"] == 0
                sequence = []
                for e in row["stream"]:
                    if not e["fresh"] or e["state"] == "stopped" or e["frame"] > late["frame"]:
                        continue
                    index = bisect_right(frame_ids, e["sample_frame"]) - 1
                    assert index >= 0 and e["paint_ns"] <= times[index][1] <= e["sample_ns"]
                    img = captures[keys[index]]
                    context = write_picture(frames, img[top:bottom, left:right])
                    pixels = img[y:y+h, x:x+w].tobytes()
                    sequence.append(dict(frame=e["frame"], camera_frame=frame_ids[index], front=e["front"],
                                         paint_ns=e["paint_ns"], sample_ns=e["sample_ns"], state=e["state"],
                                         image=context, field_sha256=sha256(pixels).hexdigest()))
                assert [v["front"] for v in sequence] == list(range(sequence[0]["front"], late["front"]+1))
                assert sequence[0]["state"] == sequence[-1]["state"] == "present"
                broken = next(v for v in sequence if v["state"] != "present")
                restored = next(v for v in sequence if v["frame"] > broken["frame"] and v["state"] == "present")
                assert broken["frame"] == late["first_break"] and restored["frame"] == late["first_return"]
                assert row["cold"]["recognitions"] == 1 and row["recovered"]["recognitions"] == 0
                assert reference["wrong_state"] != "present" and reference["word"] == row["cold"]["words"][0]["text"]
                endpoint_images = []
                for shot in (sequence[0], sequence[-1]):
                    index = bisect_right(frame_ids, shot["camera_frame"]) - 1
                    endpoint_images.append(write_picture(frames, captures[keys[index]][y:y+h,x:x+w]))
                cases.append(dict(word=reference["word"], app=app, split=split, run=record["run"],
                                  archive_sha256=record["archive"], field=[x-left,y-top,w,h],
                                  context_bounds=[left,top,right-left,bottom-top], pattern_size=shape.size,
                                  labels=base64.b64encode(labels).decode("ascii"),
                                  first_break=broken["frame"], first_return=restored["frame"],
                                  interruption_ms=round((restored["paint_ns"]-broken["paint_ns"])/1e6,3),
                                  same_end_pixels=sequence[0]["field_sha256"] == sequence[-1]["field_sha256"],
                                  endpoint_images=endpoint_images, reply_bytes=reference["receipt_bytes"], observer_images=record["agent_images"],
                                  repeat_ocr_calls=row["recovered"]["recognitions"], wrong_word=reference["wrong_state"],
                                  query_frame=late["frame"], selection_key_to_guest_ms=reference["key_to_guest_ms"],
                                  eager_crop_ms=reference["earliest_eager_crop_ms"], sequence=sequence))
    result = dict(cases=cases, matcher_sha256=sha256((project/"compositor/sdcp_reading_proof.c").read_bytes()).hexdigest())
    (output / "readings.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    extract(args.project, args.output)
