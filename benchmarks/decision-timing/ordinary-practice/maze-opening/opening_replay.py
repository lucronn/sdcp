"""Render the August camera and its first-turn measurements using the published records."""
from argparse import ArgumentParser
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageOps

from check import read_turns
from record import HERE, MAZE, read
from pack_pair import digest, zstd_members

sys.path.insert(0, str(MAZE / "flower-then-stairs"))
from three_players import font, write_video

INK = "#f3f4ea"
MUTED = "#a5b6c4"
ACCENT = "#9ee5b9"
COSTS = (("prepare_ns", "Build request", "#7795be"), ("ready_to_agent_ns", "Send to player", "#b39ad4"),
         ("agent_ns", "Decide", ACCENT), ("agent_to_return_ns", "Return", "#e5b67b"))


def page(title, subtitle):
    img = Image.new("RGB", (1280, 720), "#11212c")
    draw = ImageDraw.Draw(img)
    draw.text((40, 30), title, font=font(44, True), fill=INK)
    draw.text((42, 101), subtitle, font=font(24), fill=MUTED)
    return img, draw


def insert_picture(img, folder, row):
    path = folder / "decision-pictures" / (row["image_sha256"] + ".jpg")
    if digest(path) != row["image_sha256"]:
        raise ValueError("Camera frame differs from its recorded bytes")
    with Image.open(path) as picture:
        fitted = ImageOps.contain(picture, (626, 420), Image.Resampling.LANCZOS)
        img.paste(fitted, (40, 168 + (420 - fitted.height)//2))


def timeline(folder, row, board, host, scale):
    img, draw = page("How long does the first move take?", "August practice maze  /  Actual first picture and reply")
    insert_picture(img, folder, row)
    draw.text((40, 608), f"Organizer clock   {row['seconds']:.1f} seconds", font=font(23), fill=MUTED)
    draw.text((685, 176), host, font=font(32, True), fill=INK)
    for i, (label, role) in enumerate((("Current notebook", "control"), ("Open image reader early", "candidate"))):
        y = 251 + 130*i
        sample = board[role]["opening"][0]
        draw.text((686, y), label, font=font(23), fill=INK)
        draw.text((1238, y), f"{sample['round_trip_ms']:.1f} ms", font=font(25, True), fill=INK, anchor="ra")
        x = 687
        for key, _, color in COSTS:
            width = sample["intervals_ns"][key] / 1e6 / scale * 535
            draw.rectangle((x, y+47, x+width, y+70), fill=color)
            x += width
    for i, (_, label, color) in enumerate(COSTS):
        x, y = 686 + 273 * (i%2), 520 + 40 * (i//2)
        draw.rectangle((x,y+6,x+15,y+21), fill=color)
        draw.text((x+25,y),label,font=font(20),fill=MUTED)
    draw.text((40, 662), "Both players received this picture and pressed Space.", font=font(26,True), fill=ACCENT)
    return img.tobytes(), 40


def frames(root):
    receipts = read(HERE / "archives.json")
    reports = {host: read(HERE / f"{host}-comparison.json")["boards"]["august"] for host in ("mac", "ubuntu")}
    scale = max(b[r]["opening"][0]["intervals_ns"]["elapsed_ns"] for b in reports.values() for r in ("candidate","control"))/1e6
    for host, display in (("mac","Mac"), ("ubuntu","Ubuntu")):
        manifest = receipts[host]["comparison"]["archives"]["august"]
        archive = root / manifest["asset"]
        if digest(archive) != manifest["sha256"]:
            raise ValueError("Wrong August archive")
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with zstd_members(archive) as members:
                members.extractall(folder, filter="data")
            game = folder / "august-released"
            rows = read_turns(game / "turns.jsonl")
            board = reports[host]
            if (not board["first_picture_and_action_match"] or rows[0]["key"] != "Space"
                    or rows[0]["image_sha256"] != board["control"]["opening"][0]["picture"]):
                raise ValueError("Unmatched opening")
            yield timeline(game, rows[0], board, display, scale)
            if host == "mac":
                for row in rows[1:]:
                    img, draw = page("The next move, as the player saw it", "August practice maze  /  Mac recording at game speed")
                    insert_picture(img, game, row)
                    draw.text((703, 252), f"{row['seconds']:.1f} s", font=font(58,True), fill=INK)
                    move = (row.get("key") or "Wait").removeprefix("Arrow")
                    draw.text((704, 352), f"Move    {move}", font=font(30), fill=ACCENT)
                    draw.text((705, 412), f"Reply    {row['relay_ms']:.1f} ms", font=font(25), fill=MUTED)
                    yield img.tobytes(), 2
    result = read(HERE / "result.json")
    img, draw = page("What changed across the practice runs?", "Median change in the first reply across three paired boards on each host")
    for i, (host, display) in enumerate((("mac","Mac"),("ubuntu","Ubuntu"))):
        x = 45 + i*602
        data = result[host]
        draw.text((x, 195), display, font=font(37,True), fill=INK)
        for j, (field, label) in enumerate((("median_first_callback_reduction_percent","Player decision"),
                                           ("median_first_round_trip_reduction_percent","Whole reply"))):
            change = data[field]
            value = "Incomplete" if change is None else f"{abs(change):.1f}% {'faster' if change>=0 else 'slower'}"
            draw.text((x, 284+100*j), label, font=font(23), fill=MUTED)
            draw.text((x, 318+100*j), value, font=font(33,True), fill=ACCENT)
        base, cand = data["candidate_pairs"]["july"]["first_round_trip_ms"]
        draw.text((x,536), f"With timing off   {base:.1f} → {cand:.1f} ms", font=font(24), fill=INK)
    draw.text((45,650), result["film_verdict"], font=font(28,True), fill=INK)
    yield img.tobytes(), 52


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("archives", type=Path, help="Directory holding the two original August archives")
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    write_video(args.output, frames(args.archives))
