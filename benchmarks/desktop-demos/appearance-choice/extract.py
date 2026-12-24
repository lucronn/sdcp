"""Verify and extract the two editor decisions from each original Linux camera and evdev log."""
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

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[2] / "site/appearance-choice"


def save_png(folder, image):
    data = BytesIO()
    image.save(data, "PNG")
    blob = data.getvalue()
    name = sha256(blob).hexdigest() + ".png"
    (folder / name).write_bytes(blob)
    return name


def extract(project, output):
    sys.path.insert(0, str(project.resolve()))
    from experiments.presented_readings.patch_memory import Memory, Receipt, View, ink_point, measure
    from experiments.word_context.optics import camera, member
    from agent_bridge.target_source import select

    study = project / "openspec/changes/watch-a-reading-on-presented-frames/research/appearance-action"
    comparison = json.loads((study / "comparison.json").read_bytes())
    folder = output / "frames"
    folder.mkdir(parents=True, exist_ok=True)
    cases = []
    for app, routes in comparison["runs"].items():
        for route, meta in routes.items():
            source = study / "guest" / meta["job"] / "records.tar.gz"
            assert sha256(source.read_bytes()).hexdigest() == meta["archive"]
            with tarfile.open(source) as archive:
                rollback = json.loads(member(archive, "rollback.json"))
                assert rollback["scratch_absent"]
                for where, state in (("before", "baseline"), ("mutated", "mutated"), ("after", "baseline")):
                    assert rollback["snapshots"][where]["disk"] == rollback["snapshots"][where]["memory"] == state
                with tarfile.open(fileobj=BytesIO(member(archive, "guest.tar.gz"))) as guest:
                    owner = json.loads(member(guest, "./owner.json"))
                    record = json.loads(member(guest, "./report.json"))
                    assert owner["run"] == record["run"] == meta["run"] and record["passed"]
                    times, keys, pixels = camera(BytesIO(member(guest, "./fronts.qrf.gz")), owner["run"],
                                                 [0, 0, 256, 256], raster=(256, 256))
            policy = owner["records"]
            assert policy["route"] == route
            frames = [f for f, _ in times]

            def field(frame, box):
                i = bisect_right(frames, frame) - 1
                assert i >= 0
                x, y, w, h = box
                return Image.fromarray(pixels[keys[i]][y:y+h, x:x+w])

            def witness(proof, box):
                first, last = map(int, proof["frames"])
                assert first < last < int(proof["confirmed"])
                image = field(last, box)
                assert field(first, box).tobytes() == image.tobytes()
                return last, image

            memory, references, names = Memory(), [], []
            for anchor in policy["anchors"]:
                box = anchor["bounds"]
                grant = anchor["offered"]
                frame, image = witness(grant["witness"], box)
                scope = bytes.fromhex(grant["scope"])
                view = View.capture(scope, frame, grant["witness"]["sample_ns"], box, image.tobytes())
                assert (view.key.hex(), view.digest.hex()) == (grant["key"], grant["digest"])
                memory.acknowledge(view, view.key)
                names.append((view.key, anchor["word"], tuple(box)))
                references.append({"word": anchor["word"], "bounds": box, "frame": frame,
                                   "image": save_png(folder, image), "pixel_sha256": grant["digest"]})
            query = policy["policy"]["bounds"]
            moves = [m for m in record["receipts"] if m["request"]["type"] == "move"]
            assert len(moves) == len(policy["rounds"]) == 2
            for row, move in zip(policy["rounds"], moves, strict=True):
                response = row["reply"]
                proof = response["witness"]
                frame, image = witness(proof, query)
                view = View.capture(scope, frame, proof["sample_ns"], query, image.tobytes())
                matches = [memory.views[key].rgba == field(frame, box).tobytes() for key, _, box in names]
                state, winner = select(matches, "unique")
                assert state == "chosen"
                word, box = names[winner][1:]
                point = list(ink_point(view, box))
                assert point == response["point"] and int(response["landed_frame"]) > frame
                req, rec = move["request"], move["receipt"]
                assert req["run_id"] == rec["run_id"] == owner["run"] and req["action_id"] == rec["action_id"]
                assert rec["status"] == "completed" and rec["target_xy"] == req["target_xy"] == [v+.5 for v in point]
                kernel = [e for e in record["keys"] if e[1] in ("relative", "absolute") and e[2] in (2, 3)
                          and int(rec["start_ns"])-1000 <= e[0] <= int(rec["end_ns"])+1000]
                assert kernel
                pair = next(p for p in comparison["pairs"] if p["app"] == app and p["word"] == word)
                measured = pair[route]
                assert measured["kernel_events"] == len(kernel) and pair["point"] == point
                assert all(measured[k] == row[k] for k in ("exchanges", "sender_wire_bytes", "receiver_wire_bytes"))
                assert measured["endpoint_ms"] == row["receiver_ms"]
                if route == "local":
                    wire = base64.b64decode(response["receipt"], validate=True)
                    assert measure(view, memory).pack() == wire and response["returned_images"] == 0
                    answer = Receipt.unpack(wire).appearances(memory, (scope, frame, view.stamp, view.box), names)
                    assert answer == row["receiver"] and [p["appearance"] for p in answer["confirmed"]] == [word]
                    assert measured["native_png_bytes_to_controller"] == 0
                else:
                    png = base64.b64decode(row["native"]["png"], validate=True)
                    assert Image.open(BytesIO(png)).convert("RGBA").tobytes() == image.tobytes()
                    assert measured["native_png_bytes_to_controller"] == len(png) and row["receiver"] == [word]
                first = bisect_right(frames, frame)-1
                final = bisect_right(frames, int(response["landed_frame"]))-1
                origin = times[first][1]
                x,y,w,h = query
                context = [max(0,x-12),max(0,y-12),w+24,h+24]
                camera_strip = [{"frame": f, "ms": round((ns-origin)/1e6, 4),
                                 "image": save_png(folder, field(f, context))}
                                for f, ns in times[first:final+1]]
                display = owner["grants"][0]["request"]
                points = []
                for horizontal, vertical in zip(kernel[::2],kernel[1::2],strict=True):
                    assert horizontal[:3] == vertical[:3] and horizontal[1:4] == ["absolute",3,0] and vertical[3] == 1
                    points.append([round((horizontal[0]-origin)/1e6,4),
                                   round(horizontal[4]*display["width"]/65535,3),
                                   round(vertical[4]*display["height"]/65535,3)])
                assert [int(coord) for coord in points[-1][1:]] == point
                cases.append({"app": app, "route": route, "word": word, "point": point, "query": query,
                              "frame": frame, "landed": int(response["landed_frame"]), "before": references,
                              "image": save_png(folder, image), "pixel_sha256": view.digest.hex(),
                              "camera_bounds": context, "camera": camera_strip, "kernel_pointer": points,
                              "run": owner["run"], "archive": meta["archive"], **measured})
    assert len(cases) == 8
    result = {"cases": cases, "totals": comparison["totals"], "initial_images_per_route": 3}
    (output / "decisions.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--output", type=Path, default=SITE)
    args = parser.parse_args()
    extract(args.project, args.output)
