"""Play one saved notebook, retaining every Q picture and the stone counter after delivery."""
from datetime import date
from io import BytesIO
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

CASES = {"april": ("2032-04-07", "cave-offer-april7-v1", 90),
         "july": ("2032-07-23", "cave-price-july23-v1", 90),
         "august": ("2032-08-29", "cave-price-aug29-v1", 90),
         "full-august": ("2026-08-16", "mine-full-shift-aug16", 600),
         "full-september": ("2032-09-19", "cave-full-price-sept19-v1", 600)}


def play(source, kit, book, output, case):
    sys.path[:0] = [str(source), str(kit)]
    day, salt, seconds = CASES[case]
    minutes = seconds / 60
    os.environ.update(GGA_ROOT=str(kit), GGA_HEADLESS="1", GGA_GAMES="cavebots", GGA_MINUTES=str(minutes))
    from cave_practice import read_scene, cave_number
    from PIL import Image
    import practice_notebook
    from cave_excavation import applied
    original = practice_notebook.Observations.record
    pending = None
    purchases = []

    def record(witness, log, packet, reply, elapsed_ms):
        nonlocal pending
        original(witness, log, packet, reply, elapsed_ms)
        frame = packet["frame"]
        action = reply["tool"]
        pic = packet["image"]
        if case == "april" and 1228 <= frame <= 1292:
            (output / f"decision-{frame}.jpg").write_bytes(pic)
        if pending is None and action != "press_key":
            return
        scene,view,hud = read_scene(pic)
        stone = cave_number(hud,749) if scene=="battle" else None
        if pending is not None:
            receipt = packet["last_action"]
            first = "run_frame" not in pending
            previous = pending["last_frame"]
            if frame!=previous+packet["grid_frames"] or not applied(receipt,"press_key" if first else "skip",previous,frame):
                pending = None
            else:
                if first:
                    pending["run_frame"] = receipt["run_frame"]
                pending["last_frame"] = frame
                if stone is not None and stone != pending["stone"]:
                    pending.update(changed_frame=frame,stone_after=stone)
                    (output/f"counter-{frame}.jpg").write_bytes(pic)
                    pending=None
                elif action!="skip" or frame-pending["frame"]>=32:
                    pending=None
        if action=="press_key" and reply["params"]=={"key":"q"}:
            with Image.open(BytesIO(pic)) as image:
                px,py=packet["held"]["pointer"]
                point=[round(px*960/image.width),round(py*540/image.height)]
            pending=dict(frame=frame,last_frame=frame,point=point,stone=stone,
                         energy=cave_number(hud,123),iron=cave_number(hud,416))
            purchases.append(pending)
            (output/f"order-{frame}.jpg").write_bytes(pic)

    practice_notebook.Observations.record = record
    try:
        args=SimpleNamespace(games="cavebots",minutes=minutes,notebook=book,output=output,
            practice_date=date.fromisoformat(day),practice_seed_salt=salt,hash_frames=True,
            cave_digs=True,maze_motion=False,reuse_tool_catalog=True)
        practice_notebook.practice(args,kit)
    finally:
        practice_notebook.Observations.record = original
    (output/"orders.json").write_text(json.dumps(purchases,indent=2)+"\n")


if __name__=="__main__":
    source,kit,book,output=map(lambda value:Path(value).resolve(),sys.argv[1:5])
    play(source,kit,book,output,sys.argv[5])
