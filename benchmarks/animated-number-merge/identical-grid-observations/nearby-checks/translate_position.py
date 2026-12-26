"""Translate real board pictures after recapturing their printed values, and read at both positions."""

import json
from pathlib import Path
import sys
from PIL import Image

package, kit, camera, output = map(Path, sys.argv[1:])
sys.path[:0] = [str(package / "installed"), str(kit)]
import agent

rows = json.loads((camera / "pictures.json").read_bytes())
chosen = []
seen = set()
for row in rows[::3]:
    digest = row["image"]
    if digest in seen:
        continue
    seen.add(digest)
    raw = (camera / "pictures" / (digest + ".jpg")).read_bytes()
    image = agent.game_thumbnail(raw, 512)
    layout = agent.sliding_geometry(image)
    values = agent.sliding_board(image, layout) if layout else None
    if values and len(set(values)) >= 4:
        chosen.append((row, image, layout, values))
        if len(chosen) == 12:
            break
assert len(chosen) == 12
records = []
# Move the whole original picture on its 512-pixel camera grid. All 16 tiles stay in view.
shifts = (
    (1, 0),
    (-2, 1),
    (4, -3),
    (-8, 5),
    (12, 0),
    (0, -12),
    (18, 6),
    (-20, -9),
    (36, 0),
    (0, -36),
    (48, -12),
    (-64, 0),
)
for packet, image, layout, values in chosen:
    for dx, dy in shifts:
        moved = Image.new("RGB", image.size, image.getpixel((0, 0)))
        moved.paste(image, (dx, dy))
        x, y, sx, sy, side = layout
        assert (
            x + dx - side / 2 > 0
            and x + dx + 3 * sx + side / 2 < moved.width
            and y + dy - side / 2 > 0
            and y + dy + 3 * sy + side / 2 < moved.height
        )
        truth = agent.sliding_board(moved, (x + dx, y + dy, sx, sy, side))
        assert truth == values
        current = agent.sliding_geometry(moved)
        reread = agent.sliding_board(moved, current) if current is not None else None
        old = agent.sliding_board(moved, layout)
        records.append(
            dict(
                frame=packet["frame"],
                picture=packet["image"],
                shift=[dx, dy],
                expected=values,
                reacquired=reread,
                prior=old,
            )
        )
result = dict(
    selected=len(chosen),
    cases=len(records),
    exact_normal=sum(r["reacquired"] == r["expected"] for r in records),
    unreadable_normal=sum(r["reacquired"] is None for r in records),
    exact_at_old=sum(r["prior"] == r["expected"] for r in records),
    unreadable_at_old=sum(r["prior"] is None for r in records),
    incorrect_readable_at_old=sum(
        r["prior"] is not None and r["prior"] != r["expected"] for r in records
    ),
    rows=records,
)
output.write_text(json.dumps(result, separators=(",", ":")) + "\n")
print({k: v for k, v in result.items() if k != "rows"})
