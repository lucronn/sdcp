"""Make a slowed, synchronized comparison from the two first-attempt game recordings."""

from bisect import bisect_right
import json
import subprocess
import tarfile

from PIL import Image, ImageDraw, ImageFont

from records import HERE, Records

FPS = 20
SIZE = (1080, 660)
COLUMNS = (52, 588)
BOARD_SIZE = 352
BOARD_Y = 174
ROLES = ("parent", "candidate")
SEED = 643309
FILM = HERE / "refused-click.mp4"


def comparison():
    tapes = {}
    with tarfile.open(HERE / "observations.tar.xz") as archive:
        rec = Records(archive)
        for role in ROLES:
            case = f"{SEED}-{role}-refusal"
            rows = rec.rows(case)
            end = rec.json(case + "/end.json")
            box = rec.json(case + "/opening.json")["box"]
            rows.append(dict(frame=end["final_frame"], image=end["final"]))
            pictures = {r["image"]: rec.picture(r["image"]) for r in rows}
            (fault,) = [i for i, row in enumerate(rows) if row.get("controlled_fault")]
            stamps = [r["frame"] for r in rows]
            tapes[role] = dict(
                rows=rows, box=box, pictures=pictures, stamps=stamps, fault=fault
            )
    base, new = tapes.values()
    fault = base["stamps"][base["fault"]]
    assert (
        new["stamps"][new["fault"]] == fault and base["stamps"][0] == new["stamps"][0]
    )
    start = base["stamps"][0]
    last = max(t["stamps"][-1] for t in tapes.values())
    # Hold the refusal for 1.5 seconds, then show each four-frame decision for 0.4 s.
    before = (fault - start) // 4 * 8 + 16
    count = before + 30 + (last - fault) // 4 * 8 + 40
    return tapes, start, fault, before, count


def at(n, start, fault, before):
    if n < 16:
        return start
    if n < before:
        return start + ((n - 16) // 8) * 4
    if n < before + 30:
        return fault
    return fault + ((n - before - 30) // 8) * 4


def shot(tape, frame):
    i = max(0, bisect_right(tape["stamps"], frame) - 1)
    row = tape["rows"][i]
    x, y, right, bottom = tape["box"]
    image = tape["pictures"][row["image"]]
    board = image.crop((x, y, right, bottom)).resize(
        (BOARD_SIZE, BOARD_SIZE), Image.Resampling.NEAREST
    )
    counter = image.crop((x - 20, bottom + 17, right - 10, bottom + 34)).resize(
        (352, 23), Image.Resampling.LANCZOS
    )
    return i, row, board, counter


def render(path):
    tapes, start, fault, before, count = comparison()
    fonts = HERE.parents[1] / "site/fonts"
    title = ImageFont.truetype(str(fonts / "dm-sans-bold.ttf"), 46)
    heading = ImageFont.truetype(str(fonts / "barlow-semibold.ttf"), 30)
    body = ImageFont.truetype(str(fonts / "dm-sans.ttf"), 22)
    paper, ink, muted = "#f7f4eb", "#15312e", "#425953"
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
        "1080x660",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(path),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as enc:
        for n in range(count):
            frame = at(n, start, fault, before)
            im = Image.new("RGB", SIZE, paper)
            draw = ImageDraw.Draw(im)
            draw.text(
                (50, 16), "When a click never reaches the game", font=title, fill=ink
            )
            draw.text(
                (52, 84),
                "Same Flood board. Both players have their third click refused.",
                font=body,
                fill=muted,
            )
            draw.line((536, 135, 536, 635), fill="#c4c9bb", width=2)
            for role, x, label in zip(
                ROLES, COLUMNS, ("Previous player", "Updated player"), strict=True
            ):
                tape = tapes[role]
                i, row, board, counter = shot(tape, frame)
                draw.text((x, 128), label, font=heading, fill=ink)
                im.paste(board, (x, BOARD_Y))
                im.paste(counter, (x, 544))
                if frame < fault:
                    line = "Playing the opening moves"
                elif frame == fault:
                    line = "Click 3 refused"
                elif role == "parent":
                    line = (
                        "10 waits · last recorded picture"
                        if i >= len(tape["rows"]) - 1
                        else "Waiting on the same board"
                    )
                elif i == tape["fault"] + 1:
                    line = "Same board · retrying click 3"
                elif i < len(tape["rows"]) - 7:
                    line = "Playing on after the retry"
                else:
                    line = "Final game picture"
                draw.text(
                    (x, 595),
                    line,
                    font=body,
                    fill="#9b4225" if role == "parent" and frame >= fault else ink,
                )
            enc.stdin.write(im.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Film encoding failed")
    return dict(
        frames=count,
        fps=FPS,
        seconds=count / FPS,
        first_frame=start,
        refused_frame=fault,
    )


if __name__ == "__main__":
    print(json.dumps(render(FILM), indent=2))
