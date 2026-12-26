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


def read_flight(image, components, anchor=None, mark=None):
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
        body = mark.find(field, components) if mark is not None else None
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
    def __init__(self, key, controls):
        self.key = key
        self.retry = flight_retry_key(controls)
        self.x = self.last_y = self.last_image = None
        self.last_flap = -100
        self.checked_picture = None
        self.still_since = None
        self.opening_sent = False
        self.arc = FlapArc()
        self.mark = FlightMark()
        self.previous_frame = None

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
        scene = read_flight(small, components, self.x, self.mark if self.arc.gravity is not None else None)
        if scene and scene[-1]:
            self.opening_sent = True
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
                return "press_key", {"key": self.retry}
            for word in ("start game", "play again", "click to play", "start"):
                point = locate(full, word)
                if point:
                    self.x = self.last_y = None
                    self.arc = FlapArc()
                    self.mark = FlightMark()
                    return "click", {"x": int(point[0]*obs.info["width"]), "y": int(point[1]*obs.info["height"])}
            return "skip", {}
        if scene is None:
            self.last_y = None
            self.arc.begin(None, None)
            return "skip", {}
        x,y,bw,bh,height,gates = scene
        self.x = x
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
