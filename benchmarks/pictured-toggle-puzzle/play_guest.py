"""Run an unmodified contestant against an observed game crop using SDCP physical inputs."""
import argparse
import asyncio
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace

from PIL import Image


def save_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def pixels(sample):
    return Image.frombytes("RGBA", sample.physical[2:], sample.rgba).convert("RGB")


def receipt(ack):
    return {key: ack[key] for key in ("seq", "emissions", "start_ns", "end_ns")}


async def finish_run(client, result, output, clicks, count, started):
    cleanup_errors = {}
    try:
        if client.lease:
            result["release"] = receipt(await client.release())
    except Exception as exc:
        cleanup_errors["release"] = repr(exc)
    try:
        await client.close()
    except Exception as exc:
        cleanup_errors["close"] = repr(exc)
    if cleanup_errors:
        result["cleanup_errors"] = cleanup_errors
    result.update(clicks=clicks, observations=count, seconds=round(time.monotonic() - started, 3))
    save_json(output / "result.json", result)
    print(json.dumps(result), flush=True)
    if cleanup_errors and "error" not in result:
        raise RuntimeError(f"Input cleanup failed: {cleanup_errors}")


async def play(args):
    from desktop.form_runtime import form_runtime_client
    from desktop.game_runtime import NativeSampler
    from desktop.input_client import InputClient

    sys.path[:0] = [str(args.runtime.resolve()), str(args.official.resolve())]
    from agent import Agent
    participant = Agent()
    spec = json.loads(args.protocol.read_bytes())
    x, y, w, h = args.board
    info = dict(width=w, height=h, fps=20, grid_frames=4, controls=spec["controls"],
                description=spec["description"])
    args.out.mkdir()
    (args.out/"pictures").mkdir()
    meta = {"info": info, "board": args.board, "status": args.status, "surface": args.surface,
            "agent_sha256": sha256((args.runtime/"agent.py").read_bytes()).hexdigest(),
            "helper_sha256": sha256((args.runtime/"tile_toggle.py").read_bytes()).hexdigest(),
            "click_limit": args.click_limit}
    save_json(args.out/"meta.json", meta)
    started = time.monotonic()
    next_action = None
    since = 0
    clicks = idle = 0
    count = prev_frame = 0
    stamp = None
    result = {"stop": "interrupted"}
    async with form_runtime_client() as bridge:
        view = NativeSampler(bridge)
        client = await InputClient().connect()
        async def capture(box, newer=0):
            for attempt in range(12):
                try:
                    snap = await view.capture(box, since=newer)
                    break
                except (TimeoutError, RuntimeError, ValueError) as exc:
                    if attempt==11 or not (isinstance(exc, TimeoutError) or any(
                            text in str(exc) for text in ("stale", "expired", "crop_unavailable",
                                                          "Selection has no fully visible native surface"))):
                        raise
                    await asyncio.sleep(.08)
            if snap.run != client.lease["run_id"] or str(snap.surface) != args.surface:
                raise RuntimeError("Foreground changed before a verified crop")
            if stamp is not None and tuple(snap.view) != stamp:
                raise RuntimeError("View geometry changed")
            return snap
        try:
            if (await client.status())["leased"]:
                raise RuntimeError("The input service is in use")
            await client.acquire(keepalive=True)
            status = await capture(args.status)
            pixels(status).save(args.out/"status-before.png")
            with (args.out/"turns.jsonl").open("x", buffering=1) as log:
                while time.monotonic()-started < 180:
                    snap = await capture(args.board, since)
                    stamp = tuple(snap.view)
                    frame, now = int(snap.frame), int(snap.timestamp)
                    if frame <= prev_frame or now < since:
                        raise RuntimeError("Observation did not advance")
                    prev_frame = frame
                    buf = BytesIO()
                    pixels(snap).save(buf, format="JPEG", quality=89)
                    jpeg = buf.getvalue()
                    digest = sha256(jpeg).hexdigest()
                    file = args.out/"pictures"/(digest+".jpg")
                    if not file.exists():
                        file.write_bytes(jpeg)
                    elapsed = time.monotonic()-started
                    last = dict(next_action,frame=frame) if next_action else None
                    obs = SimpleNamespace(info=info, image=jpeg, frame=frame, elapsed_s=elapsed,
                                          last_action=last, held={}, program=[], frames=[])
                    action = participant.step(obs, [])
                    row = dict(frame=frame, ns=now, source_frame=int(snap.source), dropped=int(snap.dropped),
                               view=stamp, surface=str(snap.surface), elapsed_s=elapsed, image=digest,
                               last_action=last, tool=action.tool, params=action.params)
                    if action.tool == "click":
                        save_json(args.out/"last-request.json", row)
                    count += 1
                    since = now+1
                    if action.tool == "click":
                        if clicks >= args.click_limit:
                            row["unissued"]="click limit"
                            log.write(json.dumps(row)+"\n")
                            result["stop"]="click limit"
                            break
                        px, py = action.params["x"], action.params["y"]
                        if type(px) is not int or type(py) is not int or not (0 <= px < w and 0 <= py < h):
                            raise ValueError("Point outside the presented game picture")
                        # Keep the contestant's forecast before the pointer moves.
                        solver = participant.unfamiliar.toggles
                        before, cell, _, issued_frame = solver.pending
                        forecast = getattr(solver, "forecast", None)
                        if forecast is None and cell in solver.effects:
                            effect = solver.effects[cell]
                            forecast = {"effect": effect, "expected": before ^ effect}
                        if forecast is not None:
                            assert issued_frame == frame
                            prediction = dict(frame=frame, made_ns=time.monotonic_ns(), cell=cell,
                                              before=before, **forecast)
                            with (args.out/"predictions.jsonl").open("a") as predictions:
                                predictions.write(json.dumps(prediction)+"\n")
                        px, py = x+px, y+py
                        pointer = await client.send("events",events=[dict(type="pointer", x=px,y=py)])
                        for attempt in range(18):
                            await asyncio.sleep(.035)
                            try:
                                cursor = (await view.geometry())["cursor"]
                            except (TimeoutError, ValueError) as exc:
                                if isinstance(exc, TimeoutError) or "stale geometry" in str(exc):
                                    continue
                                raise
                            if abs(cursor["x"]-px)<1.5 and abs(cursor["y"]-py)<1.5:
                                break
                        else:
                            raise RuntimeError("Cursor failed to arrive")
                        checked = await capture(args.board,int(pointer["end_ns"]))
                        down = await client.send("events",events=[dict(type="button",code="left",state="down")])
                        try:
                            await asyncio.sleep(.065)
                        finally:
                            up = await client.send("events",events=[dict(type="button",code="left",state="up")])
                        row["input"] = {"point": [px,py], "cursor":[cursor["x"],cursor["y"]],
                                        "before_down_frame": int(checked.frame), "before_down_ns": int(checked.timestamp),
                                        "pointer": receipt(pointer), "down": receipt(down), "up": receipt(up)}
                        since = int(up["end_ns"])+1
                        clicks += 1
                        idle = 0
                    elif action.tool == "skip":
                        idle += 1
                    else:
                        raise ValueError("Unexpected control for a click puzzle")
                    log.write(json.dumps(row)+"\n")
                    next_action = dict(tool=action.tool, ok=True)
                    if idle >= 14:
                        result["stop"]="participant idle"
                        break
                    await asyncio.sleep(.14)
                else:
                    result["stop"]="wall clock"
            end = await capture(args.board,since)
            pixels(end).save(args.out/"board-after.png")
            status = await capture(args.status,int(end.timestamp))
            pixels(status).save(args.out/"status-after.png")
            result["final_frame"] = int(end.frame)
            result["final_ns"] = int(end.timestamp)
        except Exception as exc:
            result["error"]=repr(exc)
            raise
        finally:
            await finish_run(client, result, args.out, clicks, count, started)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("runtime", "official", "protocol", "out"):
        parser.add_argument("--"+key, type=Path, required=True)
    for key in ("board", "status"):
        parser.add_argument("--"+key,nargs=4,type=int,required=True)
    parser.add_argument("--surface", required=True)
    parser.add_argument("--click-limit",type=int,required=True)
    asyncio.run(play(parser.parse_args()))
