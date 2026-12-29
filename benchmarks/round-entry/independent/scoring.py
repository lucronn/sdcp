"""Join photographed entry and point transitions to separate accepted SDK programs."""
from io import BytesIO

from PIL import Image, ImageDraw, ImageStat


def lamp(image, x):
    rgb = ImageStat.Stat(image.crop((x - 4, 12, x + 4, 20))).mean
    if min(rgb) >= 215:
        return True
    if min(rgb) < 30 or max(rgb) > 115 or max(rgb) - min(rgb) > 42:
        raise ValueError(f"Unrecognized indicator at {x},16: {rgb}")
    return False


def lamps(data, include_entry=False):
    with Image.open(BytesIO(data)) as image:
        if image.format != "JPEG" or image.size != (640, 400):
            raise ValueError("Expected a 640 by 400 camera JPEG")
        rgb = image.convert("RGB")
    states = [lamp(rgb, 208 + 32 * i) for i in range(8)]
    if states != sorted(states, reverse=True):
        raise ValueError("Progress lights contain a gap")
    return (lamp(rgb, 24), sum(states)) if include_entry else sum(states)


def on_symbol(data, anchor, click):
    """The control and player must hit the same solid white component in the player's JPEG."""
    with Image.open(BytesIO(data)) as image:
        mask = image.convert("L").point(lambda value: 255 if value >= 200 else 0)
    seed = (anchor["x"], anchor["y"])
    if not mask.getpixel(seed):
        raise ValueError("Control point outside visible play symbol")
    ImageDraw.floodfill(mask, seed, 128)
    return mask.getpixel((click["x"], click["y"])) == 128


def gameplay_frame(name, row, packet, active):
    """Earliest possible effect of a newly acknowledged gameplay input."""
    tool, p = row["tool"], row["params"]
    tick = packet["frame"]
    if name == "runner":
        if tool == "sequence":
            start = tick
            pulses = []
            for step in p["steps"]:
                end = start + step["duration_frames"]
                if step.get("keys") == ["Space"]:
                    pulses.append((start, end))
                start = end
            if len(pulses) != 1:
                return None
            assert [(s["start_frame"], s["end_frame"]) for s in active] == pulses
        elif not (tool == "press_key" and p["key"] == "Space"
                  or tool == "hold_keys" and p["keys"] == ["Space"]):
            return None
        pulse, = active
        assert pulse["keys"] == ["Space"] and not pulse["buttons"]
        assert tick <= pulse["start_frame"] < pulse["end_frame"]
        return pulse["start_frame"]
    drag = name == "drag"
    if tool != ("drag" if drag else "click") or p.get("button", "left") != "left":
        return None
    assert all(s["buttons"] == ["left"] and not s["keys"] for s in active)
    assert active[0]["start_frame"] == tick and packet["held"]["pointer"] == [p["x"], p["y"]]
    if drag:
        assert len(active) >= 2 and (active[-1]["x"], active[-1]["y"]) == (p["x2"], p["y2"])
        return active[-1]["end_frame"]
    assert len(active) == 1
    return tick


class Round:
    def __init__(self, case):
        self.name = case["game"]
        _, self.tool, self.target = case["proof"][0]
        self.first = self.launch = self.accepted = self.release = self.entry = None
        self.launch_end = None
        self.pending = None
        self.events = []

    def request(self, row, packet):
        if row["tool"] == "skip":
            return
        if self.first is None:
            self.first = row["frame"]
            if row["tool"] != self.tool:
                return
            p = row["params"]
            if self.tool == "click":
                matches = p.get("button", "left") == "left" and on_symbol(packet["image"], self.target, p)
            else:
                matches = p["key"] == self.target["key"]
            if matches:
                self.launch = self.first
        elif self.launch and (self.entry is None or self.release is None):
            raise ValueError(f"{self.name}: repeated input before entry and release")

    def receipt(self, packet, previous):
        tick, held = packet["frame"], packet["held"]
        active = [s for s in packet["program"] if s["keys"] or s["buttons"]]
        now = [s for s in active if s["start_frame"] <= tick < s["end_frame"]]
        assert len(now) <= 1
        for key in ("keys", "buttons"):
            assert held[key] == (now[0][key] if now else [])
        if now and now[0]["x"] is not None:
            assert held["pointer"] == [now[0]["x"], now[0]["y"]]
        if self.accepted and self.release is None and not active and packet["program_left_s"] == 0:
            assert tick >= self.launch_end
            self.release = tick
        if previous is None or previous["tool"] == "skip":
            return
        if previous["frame"] == self.launch:
            step, = active
            assert step["start_frame"] == tick < step["end_frame"]
            self.launch_end = step["end_frame"]
            assert packet["program_left_s"] == (self.launch_end - tick) / 20
            if self.tool == "press_key":
                assert step["keys"] == [self.target["key"]] and not step["buttons"]
            else:
                p = previous["params"]
                assert step["buttons"] == ["left"] and not step["keys"]
                assert held["pointer"] == [p["x"], p["y"]]
            self.accepted = tick
        elif self.entry and self.release:
            assert previous["frame"] >= max(self.entry, self.release)
            self.pending = None
            effect = gameplay_frame(self.name, previous, packet, active)
            if effect is not None:
                self.pending = dict(request=previous["frame"], receipt=tick, effect=effect,
                                    tool=previous["tool"], params=previous["params"])

    def see(self, frame, entered, count):
        if entered and self.entry is None:
            if not self.accepted or frame < self.accepted:
                raise ValueError(f"{self.name}: entry without documented first action at {frame}")
            self.entry = frame
        if not entered and self.entry:
            raise ValueError(f"{self.name}: entry indicator reset at {frame}")
        if count == len(self.events):
            return
        if count != len(self.events) + 1 or not self.pending or frame < self.pending["effect"]:
            raise ValueError(f"{self.name}: unearned point at frame {frame}")
        self.events.append(dict(frame=frame, score=count, **self.pending))
        self.pending = None

    def result(self):
        first = self.events[0]["frame"] if self.events else None
        return dict(first_action=self.first, launch_request=self.launch, launch_receipt=self.accepted,
                    release_frame=self.release, entry_frame=self.entry, entry_s=self.entry and self.entry / 20,
                    first_point_frame=first, first_point_s=first and first / 20,
                    score=len(self.events), events=self.events)
