"""Play the original Mac practice cameras across the two battery landings."""

from argparse import ArgumentParser
from pathlib import Path
import subprocess

from film import art, font, panel, sampled, scene, tile_view
from outcomes import ledger, read


def render(root, output):
    scenes = (
        ("mac100", "The planner found a battery", "Full candidate", 10),
        ("mac200", "One charge left", "Last-charge rule in isolation", 1),
    )
    command = [
        "ffmpeg",
        "-loglevel",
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
        "-crf",
        "18",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    output.parent.mkdir(parents=True, exist_ok=True)
    with subprocess.Popen(command, stdin=subprocess.PIPE) as enc:
        for name, title, label, charge in scenes:
            proof = read(root / (name + "-proof.json"))
            change = next(
                e
                for e in proof["events"]
                if e["status"] == "pictured pickup"
                and e["picture"]["hud"]["battery"] == charge
            )
            before, after = change["picture"], change["landing"]
            start, end = before["frame"], after["frame"]
            folder = root / name
            frames = list(
                sampled(folder, ledger(folder), set(range(start, end + 1, 4)))
            )
            assert len(frames) == (end - start) // 4 + 1
            for i, current in enumerate(frames):
                im, draw = scene(
                    title,
                    f"{label}   ·   November 12 daily maze   ·   Mac organizer practice",
                )
                for side, (row, jpeg, _) in enumerate((frames[0], current)):
                    cells = row.get("maze_tiles") or row["maze_scene"]["cells"]
                    zoom = tile_view(
                        jpeg, cells, before["player"], change["destination"]
                    )
                    hud = row["hud"]
                    panel(
                        im,
                        draw,
                        side,
                        ("Before pressing the key", "Next camera pictures")[side],
                        ("#a9c7ff", "#84e0ae")[side],
                        zoom,
                        f"{row['seconds']:.1f} s   ·   Floor {hud['floor']}   ·   {hud['nutrients']} nutrients",
                        f"Charge   {hud['battery']}",
                    )
                if i == 0:
                    footer = "White marks the robot. Orange marks the battery."
                elif i == len(frames) - 1:
                    footer = f"The robot reached the pictured square. Charge rose from {charge} to {after['hud']['battery']}."
                else:
                    footer = f"The organizer accepted {change['revised'].removeprefix('Arrow').lower()}. The player waited for the landing."
                draw.text((47, 675), footer, font=font(22), fill=art["DIM"])
                image = im.tobytes()
                for _ in range(31 if i in (0, len(frames) - 1) else 16):
                    enc.stdin.write(image)
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.root.resolve(), args.output.resolve())
