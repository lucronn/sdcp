"""Return to the tower corner recorded before the jump, using only SDCP crops."""
import asyncio
from hashlib import sha256
import json
from pathlib import Path
import time

from PIL import Image
from desktop.form_runtime import form_runtime_client
from desktop.game_runtime import NativeSampler
from desktop.input_client import InputClient

OUT = Path(__file__).parent / "evidence"
BOUNDS = [390, 268, 248, 240]

def corner(image):
    for y in range(10, 53):
        for x in range(153, 225):
            if all(min(image.getpixel((x + d, y))) > 188 for d in (0, 3, 8, 14)):
                if max(image.getpixel((x - 2, y))) >= 180 or min(image.getpixel((x, y + 3))) <= 185:
                    continue
                return x, y
    raise ValueError("tower corner unavailable")

async def main():
    original = json.loads((OUT / "sideways.json").read_text())
    target = corner(Image.open(OUT / original["rows"][0]["file"]).convert("RGB"))
    result = {"target": target, "bounds": BOUNDS, "readings": [], "actions": [], "outcome": "incomplete"}
    async with form_runtime_client() as bridge:
        view = NativeSampler(bridge)
        cli = await InputClient().connect()
        try:
            if (await cli.status())["leased"]:
                raise RuntimeError("desktop busy")
            await cli.acquire(keepalive=True)
            after = 0
            for i in range(5):
                p = await view.capture(BOUNDS, since=after)
                if p.run != cli.lease["run_id"] or str(p.surface) != original["rows"][0]["surface"] or list(p.view) != original["view"]:
                    raise RuntimeError("foreground changed")
                if result["readings"] and int(p.frame) <= result["readings"][-1]["frame"]:
                    raise RuntimeError("held frame")
                im = Image.frombytes("RGBA", p.physical[2:], p.rgba).convert("RGB")
                name = f"return-{i:02}.png"
                im.save(OUT / name)
                row = dict(file=name, ns=int(p.timestamp), frame=int(p.frame), rgb_sha256=sha256(im.tobytes()).hexdigest())
                result["readings"].append(row)
                x, y = corner(im)
                row["corner"] = [x, y]
                if abs(y - target[1]) > 2 or abs(x - target[0]) > 28:
                    raise RuntimeError("tower no longer matches the level view")
                error = target[0] - x
                if abs(error) <= 2:
                    result["outcome"] = "returned"
                    break
                if i == 4:
                    result["outcome"] = "move limit reached"
                    break
                key = "KeyA" if error > 0 else "KeyD"
                event = {"type": "key", "code": key}
                hold = min(0.38, max(0.065, abs(error) * 0.026))
                down = await cli.send("events", events=[dict(event, state="down")])
                try:
                    await asyncio.sleep(hold)
                finally:
                    up = await cli.send("events", events=[dict(event, state="up")])
                    result["actions"].append({"code": key, "down": down, "up": up})
                await asyncio.sleep(2.6)
                after = time.monotonic_ns()
        except (ValueError, RuntimeError, OSError, TimeoutError) as exc:
            result["outcome"] = str(exc) or type(exc).__name__
        finally:
            try:
                if cli.lease:
                    result["release"] = await cli.release()
            finally:
                await cli.close()
                (OUT / "return.json").write_text(json.dumps(result, indent=2) + "\n")
                print(result["outcome"], [r.get("corner") for r in result["readings"]], flush=True)

if __name__ == "__main__":
    asyncio.run(main())
