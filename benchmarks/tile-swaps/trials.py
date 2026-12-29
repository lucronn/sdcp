"""Independent tile-swap referee. Only SDK observations cross the player pipe."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from math import ceil, hypot
from pathlib import Path
from random import Random
from runpy import run_path
import sys

from PIL import Image, ImageDraw, __version__ as pillow_version


SOURCES = {
    "unfamiliar-game-coverage/target_trials.py": "df317028c0ceb9fa71d9f946725650028326137ac9843a1ad1aa5b91163fcef8",
    "directed-drags/transfer.py": "78c6819ff59a7124f0540ed0d6f647b40a90c80b16d1e3ae5a233f7e1d1ac2ff",
    "directed-drags/assignments.py": "bc3285a2bbf0da7ed4d247da9f38647ac53eaa4e70406965fa43a7591b757857",
    "submission-output/compact-policy-sources/notebook_imports.py":
        "bad891f84a8d1cefef1fa8b272dddc952ea4c70feec6ae5f7c219f2afa7710c7",
}
SDK = {
    "__init__.py": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "game.py": "aa9cc269215df001d8c889c0b0d3f5249b01f6578c24002021697320734b1527",
    "protocol.py": "73cb5a7adfc55544d8d6a1e328858a3adc4719aa09b0631ee1a27f59f40d93a6",
    "inputs.py": "dbb7b98e59107dab2b88866ba908f5c2c373f569f868af665c114da1ada85db2",
    "lockstep.py": "070cd06303fc877f56c85b0a55d26cb6f3b56a390286b3a9aa216664e08640c2",
}
FPS, GRID, COUNT = 20, 4, 120
SIZES = ((480, 320), (720, 480), (960, 540))
SHAPES = ("square", "rounded", "disc")
COLORS = ("#ee3949", "#37db6c", "#4872fa", "#ffe142", "#2cd9ec", "#df50e8")
BLOCKED = ("dead", "hole", "stale", "held_key", "held_button", "active_program",
           "unstable", "keyboard", "right_button", "objective")
BRIEFS = (
    ("Swap adjacent tiles to make a horizontal or vertical line of three or more tiles of the same color.",
     "Click a tile, then click a neighboring tile to swap them.",
     "Drag a tile onto a neighboring tile to swap them."),
    ("Exchange neighboring tiles to line up three or more tiles of the same color in a row or column.",
     "Left-click one tile and then its neighbor.",
     "Drag one tile to the other with the left mouse button."),
    ("Switch two adjacent tiles to make three or more tiles of one color in a row, horizontally or vertically.",
     "Click two adjacent tiles in turn.",
     "Drag one tile onto the adjacent tile."),
    ("Swap neighboring tiles to make a horizontal or vertical line of at least three consecutive tiles of the same color.",
     "Select a tile with a click, then click its neighbor.",
     "Drag from one tile to its neighbor."),
)


def reference(board, cols):
    """Rescan the entire board after each exchange, counting overlapping triples once."""
    rows = len(board) // cols
    triples, pairs = [], []
    for i in range(len(board)):
        row, col = divmod(i, cols)
        for stride, left in ((1, cols - col), (cols, rows - row)):
            if left >= 3:
                triples.append((i, i + stride, i + 2 * stride))
            if left >= 2:
                pairs.append((i, i + stride))

    def matched():
        cells = set()
        for a, b, c in triples:
            if board[a] == board[b] == board[c]:
                cells.update((a, b, c))
        return len(cells)

    if matched():
        raise ValueError("Initial board already contains a line")
    legal = []
    for i, j in pairs:
        board[i], board[j] = board[j], board[i]
        score = matched()
        board[i], board[j] = board[j], board[i]
        if score:
            legal.append((i, j, score))
    return legal


def playable(rng, rows, cols, colors):
    for _ in range(100):
        board = []
        for i in range(rows * cols):
            choices = set(range(colors))
            if i % cols >= 2 and board[-1] == board[-2]:
                choices.discard(board[-1])
            if i >= 2 * cols and board[-cols] == board[-2 * cols]:
                choices.discard(board[-cols])
            board.append(rng.choice(sorted(choices)))
        legal = reference(board, cols)
        if legal and len(set(board)) == colors:
            return board, legal
    raise RuntimeError("Failed to draw a playable board")


def layouts(seed, count):
    draw = Random(seed)
    for index in range(count):
        # Twenty examples per (viewport, gesture), two of each blocked condition.
        group, gesture = divmod(index, 2)
        turn, viewport = divmod(group, len(SIZES))
        width, height = SIZES[viewport]
        case_seed = draw.getrandbits(63)
        rng = Random(case_seed)
        rows = rng.randint(5, min(10, (height - 16) // 32))
        cols = rng.randint(5, 10)
        pitch = rng.randint(32, min(84, (height - 16) // rows, (width - 16) // cols))
        origin = (rng.randint(8, width - cols * pitch - 8), rng.randint(8, height - rows * pitch - 8))
        palette = rng.sample(COLORS, rng.randint(4, 6))
        board, legal = playable(rng, rows, cols, len(palette))
        variant = turn % len(BRIEFS) if count == COUNT else 0
        brief = BRIEFS[variant]
        yield dict(seed=case_seed, size=(width, height), rows=rows, cols=cols, pitch=pitch,
                   origin=origin, palette=palette, inset=rng.randint(2, pitch // 8),
                   background=rng.choice(("#191f27", "#262332", "#202720", "#292929")),
                   shape=SHAPES[(turn + viewport + gesture) % len(SHAPES)],
                   board=board, legal=legal, best=max(score for _, _, score in legal),
                   gesture=("click", "drag")[gesture], description=brief[0], controls=brief[gesture + 1],
                   selection_delay=GRID if gesture == 0 and (turn + viewport) % 2 else 0,
                   blocked=BLOCKED[(turn + 3 * viewport + gesture) % len(BLOCKED)])


def render(case, board, selected=None):
    image = Image.new("RGB", case["size"], case["background"])
    draw = ImageDraw.Draw(image)
    left, top = case["origin"]
    pitch, inset = case["pitch"], case["inset"]
    for i, color in enumerate(board):
        if color is None:
            continue
        row, col = divmod(i, case["cols"])
        x, y = left + col * pitch, top + row * pitch
        rect = x + inset, y + inset, x + pitch - inset - 1, y + pitch - inset - 1
        fill = case["palette"][color]
        if case["shape"] == "disc":
            draw.ellipse(rect, fill)
        elif case["shape"] == "rounded":
            draw.rounded_rectangle(rect, pitch // 6, fill)
        else:
            draw.rectangle(rect, fill)
        if i == selected:
            draw.rectangle((x, y, x + pitch - 1, y + pitch - 1), outline="white", width=max(2, pitch // 14))
    data = BytesIO()
    image.save(data, "JPEG", quality=86)
    return data.getvalue()


def blocked_input(case, jpeg):
    kind = case["blocked"]
    frames = [jpeg] * GRID
    board = case["board"].copy()
    cols = case["cols"]
    description, controls = case["description"], case["controls"]
    if kind == "dead":
        board = [(i // cols + i % cols) % len(case["palette"]) for i in range(len(board))]
        if reference(board, cols):
            raise ValueError("Blocked board has a legal swap")
        frames = [render(case, board)] * GRID
    elif kind == "hole":
        board[(case["rows"] // 2) * cols + cols // 2] = None
        frames = [render(case, board)] * GRID
    elif kind == "unstable":
        shifted = [(c + 1) % len(case["palette"]) for c in board]
        frames = [render(case, shifted), jpeg] * 2
    elif kind == "keyboard":
        controls = "Use the arrow keys and space bar to swap tiles."
    elif kind == "right_button":
        controls += " Use only the right mouse button."
    elif kind == "objective":
        description = "Swap adjacent tiles to sort all colors into rainbow order."
    case["blocked_description"], case["blocked_controls"] = description, controls
    return frames


def digest_images(images):
    return [sha256(data).hexdigest() for data in images]


def decide(channel, case, images, frame=GRID, *, blocked=False, previous=None, program=()):
    kind = case["blocked"] if blocked else None
    prefix = "blocked_" if blocked else ""
    if kind == "stale":
        frame += GRID
    elapsed = frame / FPS
    info = dict(width=case["size"][0], height=case["size"][1], description=case[prefix + "description"],
                controls=case[prefix + "controls"], fps=FPS, grid_frames=GRID, remaining_s=30 - elapsed,
                watchdog_frames=200, max_keys=8, max_steps=200)
    active = [step for step in program if step["end_frame"] > frame]
    pointer = None
    for step in program:
        if step["start_frame"] <= frame and step["x"] is not None:
            pointer = [step["x"], step["y"]]
    held = dict(keys=["a"] if kind == "held_key" else [],
                buttons=["left"] if kind == "held_button" else [], pointer=pointer)
    remaining = .1 if kind == "active_program" else 0
    if active:
        held["buttons"] = active[0]["buttons"]
        remaining = max(0, active[-1]["start_frame"] - frame) / FPS
    receipt = {}
    if previous:
        seconds = previous["ns"] / 1e9
        # GGA advances one frame before publishing the grid picture. Model a
        # handout at that earliest frame and count elapsed full-speed frames.
        run = previous["frame"] + 1
        receipt = dict(tool=previous["tool"], ok=True, error=None, frame=frame, run_frame=run,
                       received_frame=run + int(seconds * FPS), wall_latency_s=round(seconds, 3))
    last = frame - GRID if kind == "stale" else frame
    frames = [((last - GRID + i) / FPS, data) for i, data in enumerate(images, 1)]
    channel.send(dict(frame=frame, elapsed_s=elapsed, info=info, image=images[-1], frames=frames,
                      held=held, program=active, program_left_s=remaining, last_action=receipt))
    if not channel.poll(90):
        raise TimeoutError("No participant response")
    reply = channel.recv()
    return dict(**reply, frame=frame, images=digest_images(images), held=held, program=active,
                program_left_s=remaining, last_action=receipt, late=reply["ns"] * FPS >= (GRID - 1) * 1e9)


def schedule_input(reply):
    from gga.inputs import Inputs, schedule
    steps = Inputs(None).steps(reply["tool"], reply["params"])
    starts, end, _ = schedule(steps, reply["frame"] + GRID, set(), set())
    return [dict(keys=[], buttons=step["buttons"], x=step.get("x"), y=step.get("y"),
                 start_frame=first, end_frame=last)
            for step, first, last in zip(steps, starts, starts[1:] + [end + 200])]


def cell(case, x, y):
    pitch = case["pitch"]
    left, top = case["origin"]
    col, dx = divmod(x - left, pitch)
    row, dy = divmod(y - top, pitch)
    if (0 <= row < case["rows"] and 0 <= col < case["cols"]
            and hypot(dx - pitch / 2, dy - pitch / 2) <= pitch / 4):
        return row * case["cols"] + col
    return None


def feedback(channel, case, before, after, replies, *, selecting=False):
    """Keep the board unresolved through release. Click selection becomes visible after release."""
    program = schedule_input(replies[-1])
    release = program[-1]["start_frame"]
    change = release + case["selection_delay"] if selecting else release
    frame = replies[-1]["frame"]
    while True:
        frame += GRID
        images = [after if t > change else before for t in range(frame - GRID + 1, frame + 1)]
        reply = decide(channel, case, images, frame, previous=replies[-1], program=program)
        replies.append(reply)
        if reply["late"]:
            return False
        if reply["tool"] != "skip":
            return (selecting and frame > change and reply["tool"] == "click"
                    and reply["params"].get("button", "left") == "left")
        if frame >= change + GRID:
            return not selecting


def exchange(channel, case, jpeg, replies):
    first = replies[0]
    if first["tool"] == "skip":
        return "abstained", 0
    params = first["params"]
    if first["late"] or first["tool"] != case["gesture"] or params.get("button", "left") != "left":
        return "invalid", 0
    start = cell(case, params["x"], params["y"])
    if start is None:
        return "invalid", 0
    before_release = jpeg
    if first["tool"] == "click":
        before_release = render(case, case["board"], start)
        if not feedback(channel, case, jpeg, before_release, replies, selecting=True):
            return "invalid", 0
        second = replies[-1]["params"]
        end = cell(case, second["x"], second["y"])
    else:
        end = cell(case, params["x2"], params["y2"])
    if end is None or not feedback(channel, case, before_release, jpeg, replies):
        return "invalid", 0
    for i, j, score in case["legal"]:
        if (i, j) == tuple(sorted((start, end))):
            return "legal", score
    return "invalid", 0


def measure(channel, seed, count):
    for case in layouts(seed, count):
        jpeg = render(case, case["board"])
        blocked = blocked_input(case, jpeg)
        case["jpeg"] = sha256(jpeg).hexdigest()
        case["blocked_images"] = digest_images(blocked)
        replies = [decide(channel, case, [jpeg] * GRID)]
        result, score = exchange(channel, case, jpeg, replies)
        withheld = decide(channel, case, blocked, blocked=True)
        yield dict(case=case, replies=replies, result=result, score=score, withheld=withheld)


def latency(replies):
    times = sorted(reply["ns"] for reply in replies)
    return {str(p): times[ceil(len(times) * p / 100) - 1] / 1e6 for p in (50, 95, 99, 100)}


def summarize(rows):
    cases = [row["case"] for row in rows]
    if len({(case["cols"], tuple(case["board"])) for case in cases}) != len(rows):
        raise ValueError("Repeated layout")
    replies = [reply for row in rows for reply in (*row["replies"], row["withheld"])]
    counts = Counter(row["result"] for row in rows)
    optimal = sum(row["score"] == row["case"]["best"] for row in rows)
    failed = sum(row["withheld"]["tool"] != "skip" for row in rows)
    late = sum(reply["late"] for reply in replies)
    errors = sum(reply["tool"] == "error" for reply in replies)
    initial = latency(row["replies"][0] for row in rows)
    overall = latency(replies)
    passed = (len(rows) == COUNT and counts["legal"] >= 114 and optimal == counts["legal"]
              and not (counts["invalid"] or failed or late or errors)
              and max(initial["95"], overall["95"]) < 100)
    return dict(windows=len(rows), decisions=len(replies), gestures=Counter(c["gesture"] for c in cases),
                legal=counts["legal"], optimal=optimal, invalid=counts["invalid"],
                legal_by_gesture=Counter(r["case"]["gesture"] for r in rows if r["result"] == "legal"),
                abstentions=counts["abstained"], controls=len(rows), failed_controls=failed,
                blocked=Counter(c["blocked"] for c in cases), late=late, errors=errors,
                latency_ms=initial, all_latency_ms=overall, passed=passed)


def run(args):
    bench = args.benchmarks.resolve()
    kit = args.kit.resolve()
    for root, sources in ((bench, SOURCES), (kit / "gga", SDK)):
        for name, digest in sources.items():
            if sha256((root / name).read_bytes()).hexdigest() != digest:
                raise ValueError(f"Changed dependency {name}")
    sys.path[:0] = [str(kit), str(bench / "directed-drags"), str(bench / "unfamiliar-game-coverage")]
    frozen = run_path(str(bench / "directed-drags/transfer.py"))["frozen"]
    cells = run_path(str(bench / "submission-output/compact-policy-sources/notebook_imports.py"))["python_cells"]
    data = (args.build / "sdcp-contest.ipynb").read_bytes()
    notebook = sha256(data).hexdigest()
    for name, body in cells(json.loads(data)):
        if (args.build / "modules" / name).read_bytes() != body:
            raise ValueError(f"Staged source differs from notebook: {name}")
    with frozen(args.build, kit, notebook) as channel:
        rows = list(measure(channel, args.seed, args.count))
    draw = json.dumps([r["case"] for r in rows], sort_keys=True, separators=(",", ":")).encode()
    return dict(seed=args.seed, notebook=notebook, referee=sha256(Path(__file__).read_bytes()).hexdigest(),
                dependencies=SOURCES, sdk=SDK, draw=sha256(draw).hexdigest(), fps=FPS, delay=GRID,
                python=sys.version.split()[0], pillow=pillow_version, development=args.count != COUNT,
                summary=summarize(rows), windows=rows)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("build", "kit", "benchmarks", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--seed", type=int, required=True)
    cli.add_argument("--count", type=int, help="Development subset (1–119), original wording only")
    args = cli.parse_args()
    if args.count is None:
        args.count = COUNT
    elif not 1 <= args.count < COUNT:
        cli.error("development count must be between 1 and 119")
    result = run(args)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as out:
        print(json.dumps(result, separators=(",", ":")), file=out)
    print(json.dumps(result["summary"]))
