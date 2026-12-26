"""Camera-guided taps for a documented flap-through-openings game."""
import re

try:
    import numpy as np
except ImportError:
    np = None
from PIL import Image
from thrust_flight import field_bounds, flight_retry_key, gap_flight_goal


def flap_key(controls, goal):
    if not gap_flight_goal(goal) or re.search(r"\b(?:not|never|unless|hold)\b|n't\b", controls):
        return None
    key = r"(space(?:bar)?|arrow ?up|up arrow)"
    for clause in re.split(r"[.;!\n]", controls):
        match = re.search(r"\b(?:tap|press|hit)\s+(?:the )?" + key +
                          r"(?:\s+key)?(?:\s+or\s+" + key + r")?\s+to\s+flap\b", clause)
        if match:
            return "Space" if match[1].startswith("space") else "ArrowUp"
    return None


class FlightMark:
    """Re-find a visible patch of the flyer when scenery touches its outline."""

    def __init__(self):
        self.color = self.body = None
        self.confirmed = False

    def learn(self, field, sky, x, y, width, height):
        l, t = int(x-width/4), int(y-height/4)
        patch = field[t:int(y+height/4)+1, l:int(x+width/4)+1]
        marked = np.max(np.abs(patch-sky[t:t+len(patch)]), axis=2) > 50
        colors = patch[marked & (np.ptp(patch, axis=2) > 45)]
        if len(colors) < max(4, marked.size//4):
            self.confirmed = False
            return
        color = np.median(colors, axis=0)
        self.confirmed = self.color is not None and np.max(np.abs(self.color-color)) <= 30
        self.color, self.body = color, (x, y, width, height)

    def find(self, field, components):
        if not self.confirmed:
            return None
        x, y, width, height = self.body
        l, r = max(0,int(x-width)), min(field.shape[1],int(x+width)+1)
        t, b = max(0,int(y-3*height)), min(field.shape[0],int(y+3*height)+1)
        if r <= l or b <= t:
            self.confirmed = False
            return None
        near = np.max(np.abs(field[t:b,l:r]-self.color), axis=2) <= 36
        candidates = []
        for left, top, right, bottom in components(Image.fromarray(near.astype(np.uint8)*255)):
            w, h = right-left, bottom-top
            cx, cy = l+(left+right)/2, t+(top+bottom)/2
            if (.35*width <= w <= 1.15*width and .35*height <= h <= 1.15*height
                    and abs(cx-x) <= .4*width and near[top:bottom,left:right].sum() >= .12*width*height):
                candidates.append((cx,cy,width,height))
        if len(candidates) == 1:
            self.body = candidates[0]
            return self.body
        self.confirmed = False
        return None


def flight_material(image, components):
    """Compact patches visibly colored against their surrounding row."""
    if np is None:
        return []
    field = np.asarray(image.crop(field_bounds(image)), dtype=np.int16)
    h, w = field.shape[:2]
    sky = np.median(field[:, ::3], axis=1)[:, None, :]
    ink = (np.abs(field-sky).max(axis=2) > 50) & (np.ptp(field, axis=2) > 55)
    patches = []
    for l,t,r,b in components(Image.fromarray(ink.astype(np.uint8)*255)):
        x, y = (l+r)/2, (t+b)/2
        width, height = r-l, b-t
        if not (.085*w < x < .46*w and .023*w <= width <= .16*w and
                .018*h <= height <= .14*h and .55 <= width/height <= 2.8):
            continue
        mask = ink[t:b,l:r]
        if mask.mean() >= .43:
            color = np.median(field[t:b,l:r][mask], axis=0)
            patches.append((x,y,width,height,color))
    return patches


class FlightTitle:
    """Remember opening edges that disappear when the pictured gates arrive."""

    def __init__(self, frame, view, bounds, ink):
        self.start = frame
        self.view = view
        self.bounds = bounds
        self.ink = ink
        self.accepted = False
        self.gate_frame = None
        self.first_absent = None
        self.features = None

    @staticmethod
    def edges(image, bounds):
        gray = np.asarray(image.crop(bounds).convert("L"), dtype=np.int16)
        return ((np.abs(gray[1:-1, 2:] - gray[1:-1, :-2]) > 45)
                | (np.abs(gray[2:, 1:-1] - gray[:-2, 1:-1]) > 45))

    @staticmethod
    def preceding(obs, frame, fps):
        return next((jpeg for when, jpeg in reversed(getattr(obs, "frames", ()))
                     if round(when * fps) == frame - 1), None)

    @classmethod
    def capture(cls, obs, frame, fps, small, thumbnail):
        prior = cls.preceding(obs, frame, fps)
        if np is None or prior is None:
            return None
        left, top, right, bottom = field_bounds(small)
        dx, dy = right - left, bottom - top
        bounds = left + dx//12, top + dy//10, right - dx//12, bottom - dy//8
        before = thumbnail(prior, 320)
        if before.size != small.size:
            return None
        ink = cls.edges(small, bounds) & cls.edges(before, bounds)
        if ink.sum() < 64:
            return None
        return cls(frame, (obs.info["width"], obs.info["height"]), bounds, ink)

    def returned(self, obs, frame, grid, fps, small, thumbnail, gates):
        if self.ink is None or self.view != (obs.info["width"], obs.info["height"]):
            self.ink = None
            return False
        if not self.accepted:
            receipt = getattr(obs, "last_action", None) or {}
            tick = receipt.get("run_frame")
            if (frame != self.start + grid or not receipt.get("ok")
                    or receipt.get("tool") != "press_key" or type(tick) is not int
                    or not self.start <= tick <= frame):
                self.ink = None
                return False
            self.accepted = True
        if self.features is None:
            if gates:
                absent = self.ink & ~self.edges(small, self.bounds)
                if self.gate_frame == frame - grid:
                    rows, cols = np.nonzero(self.first_absent & absent)
                    # A compact actor alone cannot establish the opening.
                    if len(cols) >= 64 and np.ptp(cols) >= self.ink.shape[1]//4:
                        self.features = rows, cols
                self.first_absent = absent
                self.gate_frame = frame
            return False
        if gates:
            return False
        if self.edges(small, self.bounds)[self.features].mean() < .80:
            return False
        prior = self.preceding(obs, frame, fps)
        if prior is None:
            return False
        before = thumbnail(prior, 320)
        return before.size == small.size and self.edges(before, self.bounds)[self.features].mean() >= .80


class LaunchTrack:
    """Identify a patch by its measured response to an acknowledged flap."""
    def __init__(self, frame, patches, scene=None):
        self.start = frame
        self.last = frame
        self.before = patches
        at_actor = [p for p in patches if self.inside_actor(p,scene)]
        self.initial_patch = at_actor[0] if len(at_actor)==1 else None
        self.receipt_patch = None
        self.origin = None
        self.body = None
        self.receipt_frame = None
        self.correcting = False

    @staticmethod
    def inside_actor(patch, scene):
        if scene is None:
            return False
        x,y,w,h = patch[:4]
        return (abs(scene[0]-x) <= .42*w and abs(scene[1]-y) <= .42*h
                and .6*w <= scene[2] <= 1.6*w and .6*h <= scene[3] <= 1.6*h)

    @staticmethod
    def matches(old, new):
        x,y,w,h,color = old
        return (abs(new[0]-x) <= .45*w and abs(new[1]-y) <= 3*h
                and .60*w <= new[2] <= 1.55*w and .60*h <= new[3] <= 1.55*h
                and np.abs(new[4]-color).max() <= 34)

    def response(self, middle, current):
        trajectories = []
        for first in self.before:
            for mid in middle:
                if not self.matches(first, mid) or first[1]-mid[1] < .15*first[3]:
                    continue
                for last in current:
                    if (self.matches(mid, last) and mid[1]-last[1] >= .12*first[3]
                            and first[1]-last[1] >= .48*first[3]):
                        trajectories.append((first,last))
        if len(trajectories) == 1:
            self.origin,self.body = trajectories[0]
        return self.body

    def locate(self, patches):
        matches = [p for p in patches if self.matches(self.body,p)]
        return matches[0] if len(matches) == 1 else None


def read_flight(image, components, anchor=None, mark=None, material=None):
    """Find the compact flyer and opposing pillar rims against each row's sky."""
    if np is None:
        return None
    left, top, right, bottom = field_bounds(image)
    field = np.asarray(image.crop((left, top, right, bottom)), dtype=np.int16)
    h, w = field.shape[:2]
    if min(h, w) < 16:
        return None
    sky = np.median(field[:, ::3], axis=1)[:, None, :]
    # A centered court can end above the page bottom. A visible ground
    # stripe also bounds flight even when the page continues below it.
    jumps = np.max(np.abs(sky[3:] - sky[:-3]),axis=(1,2))
    endings = np.flatnonzero((jumps > 50) & (np.arange(len(jumps)) > .65*h))
    if len(endings):
        h = int(endings[0])+2
        field, sky = field[:h], sky[:h]
    ink = np.max(np.abs(field - sky), axis=2) > 50
    ink[:, :2] = False
    ink[:, -2:] = False
    shapes = components(Image.fromarray(ink.astype(np.uint8) * 255))
    gates = []
    band = max(3, h//10)
    spans = (ink[:band].mean(axis=0)>.60) & (ink[-band:].mean(axis=0)>.60)
    edges = np.flatnonzero(np.diff(np.r_[False,spans,False]))
    for x,r in zip(edges[::2],edges[1::2]):
        if not 2 <= r-x <= .30*w:
            continue
        # Match the two rims' material; a flyer crossing the gap and text
        # painted over a pillar have a different colour from the pillar.
        strip = field[:,x:r]
        samples = np.concatenate((strip[:band],strip[-band:])).reshape(-1,3)
        rim = np.median(samples,axis=0)
        visible = (np.max(np.abs(strip-rim),axis=2)<46).mean(axis=1) >= .48
        breaks = np.flatnonzero(np.diff(np.r_[False,~visible,False]))
        gaps = [(lo,hi) for lo,hi in zip(breaks[::2],breaks[1::2])
                if .12*h < hi-lo < .78*h and 0 < lo < hi < h]
        if len(gaps)==1:
            gates.append((int(x),int(r),int(gaps[0][0]),int(gaps[0][1])))
    actors = []
    for x,t,r,b in shapes:
        cx, cy = (x+r)/2, (t+b)/2
        bw, bh = r-x, b-t
        if not (.085*w < cx < .46*w and .023*w <= bw <= .16*w and
                .018*h <= bh <= .14*h and .57 <= bw/bh <= 2.8):
            continue
        if anchor is not None and abs(cx-anchor) > .05*w:
            continue
        if material is not None:
            mx,my,mw,mh = material[:4]
            if (abs(cx-mx) > .42*mw or abs(cy-my) > .42*mh
                    or bw > 1.6*mw or bh > 1.6*mh):
                continue
        # Short pillars have sprite-sized bounding boxes. Their aligned
        # opposing rim identifies them even when they pass the bird's x.
        if any(min(r,right)-max(x,left) >= .75*bw and
               (b <= high+2 or t >= low-2) for left,right,high,low in gates):
            continue
        filled = ink[t:b, x:r].mean()
        if filled >= .48:
            actors.append((bw*bh*filled, cx, cy, bw, bh))
    actors.sort(reverse=True)
    if not actors or (len(actors)>1 and actors[1][0] > .83*actors[0][0]):
        body = material[:4] if material is not None else None
        if body is None and mark is not None:
            body = mark.find(field, components)
        if body is None:
            return None
        x,y,bw,bh = body
    else:
        _, x,y,bw,bh = actors[0]
        if mark is not None:
            mark.learn(field, sky, x, y, bw, bh)
    return x,y,bw,bh,h,sorted(g for g in gates if g[1] > x-bw/2)


class FlapArc:
    """Measure an uninterrupted, acknowledged flap from launch to apex."""

    def __init__(self):
        self.rise = None
        self.gravity = None
        self.apex_samples = []
        self.begin(None, None)

    def begin(self, decision, launch):
        self.decision = decision
        self.launch = launch
        self.launch_y = self.apex = None
        self.apex_samples.clear()

    def measure_gravity(self, frame, grid, y):
        """Fit the curvature on both sides of the apex of an uninterrupted flap."""
        points = self.apex_samples
        if points and frame - points[-1][0] != grid:
            points.clear()
        points.append((frame, y))
        if len(points) < 4:
            return
        points[:] = points[-4:]
        steps = [after[1] - before[1] for before, after in zip(points, points[1:])]
        if not steps[0] < 0 < steps[2]:
            return
        first, second = steps[1] - steps[0], steps[2] - steps[1]
        if min(first, second) <= 0 or abs(first-second) > max(2, .30*max(first, second)):
            return
        self.gravity = (first+second) / (2*grid*grid)

    def observe(self, obs, frame, grid, fps, scene, decode):
        if self.launch is None:
            return
        if frame == self.decision + grid:
            receipt = getattr(obs, "last_action", None) or {}
            if not receipt.get("ok") or receipt.get("tool") not in ("press_key", "sequence"):
                self.begin(None, None)
                return
        if frame < self.launch:
            return
        y, height = scene[1], scene[3]
        if self.launch_y is None:
            start = scene if frame == self.launch else None
            if start is None:
                for stamp, jpeg in getattr(obs, "frames", ()):
                    if round(stamp * fps) == self.launch:
                        start = decode(jpeg)
                        break
            if start is None:
                self.begin(None, None)
                return
            self.launch_y = self.apex = start[1]
            if frame != self.launch:
                self.measure_gravity(self.launch, grid, self.launch_y)
        self.measure_gravity(frame, grid, y)
        self.apex = min(self.apex, y)
        if y - self.apex < max(1., height * .12):
            return
        rise = self.launch_y - self.apex
        if .5 * height < rise < 5 * height:
            self.rise = rise
        self.begin(None, None)


def flap_delay(y, velocity, acceleration, grid, height, ceiling, floor, rise):
    """Choose a launch tick with clearance above the apex and below the body."""
    def position(ticks):
        return y + velocity * ticks + acceleration * ticks * (ticks + 1) / 2

    lower = floor - height / 2
    if rise is not None and ceiling > 0 and 0 < lower - (ceiling + height / 2 + rise) < height:
        center = (ceiling + floor + rise) / 2
        for delay in range(grid):
            launch = position(grid + delay)
            following = position(grid + delay + 1)
            if launch >= center or (following > center and (following > lower or center-launch <= following-center)):
                return delay
        return None
    for delay in range(grid):
        if position(grid + delay + 1) > floor - height * .62 and not (velocity < 0 and y < ceiling + height):
            return delay
    return None


class FlapFlight:
    def __init__(self, key, controls, start=(None, False)):
        self.key = key
        self.shared_start = start == (key, True)
        self.retry = flight_retry_key(controls)
        self.x = self.last_y = self.last_image = None
        self.last_flap = -100
        self.checked_picture = None
        self.still_since = None
        self.opening_sent = False
        self.arc = FlapArc()
        self.mark = FlightMark()
        self.previous_frame = None
        self.body_height = None
        self.launch_track = None
        self.title = None

    def check_launch(self, obs, frame, grid, fps, small, thumbnail, components, scene):
        track = self.launch_track
        if frame != track.last + grid:
            if track.correcting:
                self.x = self.last_y = None
                self.arc = FlapArc()
                self.mark = FlightMark()
            self.launch_track = None
            return scene
        track.last = frame
        if frame == track.start + grid:
            receipt = getattr(obs, "last_action", None) or {}
            tick = receipt.get("run_frame")
            if (receipt.get("ok") and receipt.get("tool") == "press_key"
                    and isinstance(tick, int) and track.start <= tick <= frame):
                track.receipt_frame = tick
        if track.receipt_frame is None or (track.body is None and frame > track.start + 3*grid):
            self.launch_track = None
            return scene
        current = flight_material(small, components)
        if frame == track.start + grid:
            at_actor = [p for p in current if track.inside_actor(p,scene)]
            track.receipt_patch = at_actor[0] if len(at_actor)==1 else None
        if track.correcting:
            body = track.locate(current)
            if body is None:
                self.launch_track = None
                self.x = self.last_y = None
                self.mark = FlightMark()
                self.arc = FlapArc()
                return None
            track.body = body
        else:
            mid_tick = frame - max(1, grid//2)
            if mid_tick <= track.receipt_frame:
                return scene
            middle = next((jpeg for when,jpeg in getattr(obs, "frames", ())
                           if round(when*fps) == mid_tick), None)
            if middle is None:
                return scene
            body = track.response(flight_material(thumbnail(middle,320),components),current)
            if body is None:
                return scene
            known_actor = (track.origin is track.initial_patch
                           and track.receipt_patch is not None
                           and track.matches(track.origin,track.receipt_patch))
            if track.inside_actor(body,scene) or (scene is None and known_actor):
                self.launch_track = None
                return scene
            track.correcting = True
            self.x = self.last_y = None
            self.arc = FlapArc()
            self.mark = FlightMark()
        return read_flight(small,components,body[0],material=body)

    def decide(self, obs, thumbnail, components, locate):
        now = obs.elapsed_s
        picture = obs.image
        if self.last_image != picture:
            self.still_since = now
            self.checked_picture = None
        self.last_image = picture
        small = thumbnail(picture,320)
        fps = obs.info.get("fps",20)
        grid = obs.info.get("grid_frames",4)
        frame = round(now*fps)
        if self.previous_frame is not None and frame - self.previous_frame != grid:
            self.mark = FlightMark()
        fast_fall = (self.arc.gravity is not None and self.body_height is not None
                     and self.arc.gravity > 2*self.body_height/80)
        scene = None
        if self.launch_track is None or not self.launch_track.correcting:
            scene = read_flight(small, components, self.x, self.mark if fast_fall else None)
        if self.launch_track is not None:
            scene = self.check_launch(obs,frame,grid,fps,small,thumbnail,components,scene)
        returned = self.title is not None and self.title.returned(
            obs, frame, grid, fps, small, thumbnail, scene and scene[-1])
        if returned:
            self.x = self.last_y = self.body_height = self.previous_frame = None
            self.mark = FlightMark()
            self.arc = FlapArc()
            scene = read_flight(small, components)
        if scene and scene[-1]:
            self.opening_sent = True
        if returned or (not self.opening_sent and self.shared_start and scene is not None):
            self.opening_sent = True
            self.last_flap = frame
            self.title = FlightTitle.capture(obs, frame, fps, small, thumbnail)
            self.launch_track = LaunchTrack(frame, flight_material(small,components),scene)
            return "press_key", {"key": self.key}
        if not self.opening_sent and np is not None:
            # Try the documented flap once on a pictured start panel.
            # A broad central banner and side margins distinguish it from
            # a blank frame or a bird already passing the first gate.
            l,t,r,b = field_bounds(small)
            center = np.asarray(small.crop((l,t,r,b)),dtype=np.int16)
            if r-l < .96*small.width and center.size:
                h,w,_ = center.shape
                patch = center[h//3:2*h//3]
                rows = np.max(np.abs(patch[:,w//5:4*w//5]-patch[:,w//12:w//12+1]),axis=2)
                if (rows>48).mean() > .19 and not (scene and scene[-1]):
                    self.opening_sent = True
                    self.last_flap = round(now*obs.info.get("fps",20))
                    return "press_key", {"key":self.key}
        if now-self.still_since >= .35:
            if self.checked_picture == picture:
                return "skip", {}
            self.checked_picture = picture
            full = thumbnail(picture, min(800, obs.info["width"]))
            def terminal(image):
                return any(locate(image, word) for word in ("game over!", "game over"))

            ended = self.retry and terminal(full)
            if self.retry and not ended and full.width < obs.info["width"]:
                # Resizing can merge strokes in a stationary label. Use the
                # original pixels once before giving up on this picture.
                ended = terminal(thumbnail(picture, obs.info["width"]))
            if ended:
                self.opening_sent = True
                self.x = self.last_y = None
                self.last_flap = -100
                self.arc = FlapArc()
                self.mark = FlightMark()
                self.launch_track = None
                return "press_key", {"key": self.retry}
            for word in ("start game", "play again", "click to play", "start"):
                point = locate(full, word)
                if point:
                    self.x = self.last_y = None
                    self.arc = FlapArc()
                    self.mark = FlightMark()
                    self.launch_track = None
                    return "click", {"x": int(point[0]*obs.info["width"]), "y": int(point[1]*obs.info["height"])}
            return "skip", {}
        if scene is None:
            self.last_y = None
            self.arc.begin(None, None)
            return "skip", {}
        x,y,bw,bh,height,gates = scene
        self.x = x
        self.body_height = bh
        old = self.last_y
        self.last_y = y
        if self.previous_frame is not None and frame - self.previous_frame != grid:
            old = None
            self.arc = FlapArc()
        self.previous_frame = frame
        self.arc.observe(obs, frame, grid, fps, scene,
                         lambda jpeg: read_flight(thumbnail(jpeg, 320), components, self.x))
        if old is None or frame-self.last_flap <= 2*grid or y+bh/2 >= height-1:
            return "skip", {}
        bottom = gates[0][3] if gates else .67*height
        ceiling = gates[0][2] if gates else 0
        # Use the last observed displacement to project the falling arc to
        # each frame where the next command can first affect the picture.
        acceleration = bh/80
        if self.arc.gravity is not None and self.arc.gravity > 2 * acceleration:
            acceleration = self.arc.gravity
        velocity = (y-old)/grid + acceleration*(grid-1)/2
        wait = flap_delay(y, velocity, acceleration, grid, bh, ceiling, bottom, self.arc.rise)
        if wait is None:
            return "skip", {}
        self.last_flap = frame + wait
        self.arc.begin(frame, frame + grid + wait)
        if wait == 0:
            return "press_key", {"key":self.key}
        return "sequence", {"steps":[{"keys":[],"duration_frames":wait},
                                     {"keys":[self.key],"duration_frames":1},
                                     {"keys":[],"duration_frames":0}]}
