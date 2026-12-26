"""Make the qualification replay from original camera frames saved with the matched scores."""

from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
film = run_path(str(HERE.parent / "film.py"))
scene, panel, font, tile_view, view, art = [
    film[k] for k in ("scene", "panel", "font", "tile_view", "view", "art")
]
from outcomes import read

ROLES = ("parent", "trial")
LABELS = ("Contest download", "Last-charge rule")
COLORS = ("#a9c7ff", "#84e0ae")


def render(root, output):
    results = read(HERE / "results.json")
    diag = results["pairs"]["diagnostic"]
    first = diag["first_different_action"]
    event = next(
        e
        for e in diag["changes"]
        if e["picture"]["frame"] == first["frame"] and e["status"] == "pictured pickup"
    )
    assert first["same_picture"]
    shots = {}
    for role in ROLES:
        folder = root / "pictures/diagnostic" / role
        shots[role] = {
            r["frame"]: (r, (folder / f"{r['frame']}.jpg").read_bytes())
            for r in read(folder / "frames.json")
        }
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x720",
        "-r",
        "10",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    output.parent.mkdir(parents=True, exist_ok=True)
    with subprocess.Popen(command, stdin=subprocess.PIPE) as enc:

        def hold(im, count):
            data = im.tobytes()
            for _ in range(count):
                enc.stdin.write(data)

        for frame in range(first["frame"], event["landing"]["frame"] + 1, 4):
            im, draw = scene(
                "One charge left",
                "November 12 daily maze   ·   Same worker, seed and four-minute clock",
            )
            for i, role in enumerate(ROLES):
                row, raw = shots[role][frame]
                cells = row.get("maze_tiles") or row["maze_scene"]["cells"]
                zoom = tile_view(
                    raw, cells, event["picture"]["player"], event["destination"]
                )
                direction = (
                    first["previous" if i == 0 else "trial"][1]["key"]
                    .removeprefix("Arrow")
                    .lower()
                )
                panel(
                    im,
                    draw,
                    i,
                    LABELS[i],
                    COLORS[i],
                    zoom,
                    f"{row['seconds']:.1f} s   ·   Chose {direction}",
                    f"Charge   {row['hud']['battery']}",
                )
            footer = (
                "White marks the robot. Orange marks the battery."
                if frame == first["frame"]
                else "The organizer accepted each arrow. The next camera pictures show where the players landed."
            )
            draw.text((47, 675), footer, font=font(22), fill=art["DIM"])
            hold(im, 35 if frame in (first["frame"], event["landing"]["frame"]) else 14)
        im, draw = scene(
            "The best score in four minutes",
            "Both panels show the first original picture at that player's highest score.",
        )
        for i, role in enumerate(ROLES):
            peak = diag["players"][role]["pictured_peak"]
            row, raw = shots[role][peak["frame"]]
            cells = row.get("maze_tiles") or (row.get("maze_scene") or {}).get("cells")
            panel(
                im,
                draw,
                i,
                LABELS[i],
                COLORS[i],
                view(raw, cells),
                f"{peak['seconds']:.1f} s   ·   Floor {peak['floor']}   ×   {peak['nutrients']} nutrients",
                f"Best   {peak['score']:,} points",
            )
        draw.text(
            (47, 675),
            "Blarglike   ·   Stock Ubuntu practice",
            font=font(22),
            fill=art["DIM"],
        )
        hold(im, 40)
        im, draw = scene(
            "Did it hold up on other boards?",
            "Highest pictured score on four matched clocks",
        )
        xs = (52, 610, 940)
        for x, t in zip(xs, ("Daily maze", "Download", "Last-charge")):
            draw.text((x, 185), t, font=font(33, True), fill=art["DIM"])
        for i, (case, description) in enumerate(
            (
                ("diagnostic", "November 12"),
                ("prior", "November 13 · earlier high score"),
                ("nov16", "November 16 · fresh"),
                ("nov17", "November 17 · fresh"),
            )
        ):
            p = results["pairs"][case]["players"]
            values = [description] + [
                f"{p[r]['pictured_peak']['score']:,}" for r in ROLES
            ]
            for x, t, c in zip(xs, values, (art["FG"], *COLORS)):
                draw.text((x, 260 + i * 80), t, font=font(32, True), fill=c)
        draw.text(
            (52, 675),
            (
                "Each notebook played 240 seconds per board."
                if all(r["eligible"] for r in results["pairs"].values())
                else "Clock completion and input coverage are in the published records."
            ),
            font=font(22),
            fill=art["DIM"],
        )
        hold(im, 50)
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    render(args.root.resolve(), args.output.resolve())
