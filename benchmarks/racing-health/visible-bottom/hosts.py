"""Compare the first 336 seconds on both hosts from verified Mac and Ubuntu records."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import Path as CameraPath

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "stripe-followup"))
from live_check import compare_finish
from check_finish import paired_cameras, read

ROLES = ("selected", "trial")
COLUMNS = ("tool", "params")


def turns(folder):
    return [json.loads(row) for row in (folder / "turns.jsonl").read_bytes().splitlines()]


def compare(left, right):
    assert len(left) == len(right) == 1679
    assert [row["frame"] for row in left] == [row["frame"] for row in right] == list(range(4, 6720, 4))
    match = {}
    for label, keys in (("controls", COLUMNS), ("pictures", ("image_sha256",)),
                        ("stripe", ("race_line",)), ("score", ("race_score",))):
        different = [index for index, (a, b) in enumerate(zip(left, right))
                     if any(a[k] != b[k] for k in keys)]
        item = dict(matching=len(left) - len(different), different=len(different))
        if different:
            index = different[0]
            item.update(prefix=index, frame=left[index]["frame"],
                        first=[[row[k] for k in keys] for row in (left[index], right[index])])
        match[label] = item
    return match


def mac_rows(folder):
    rows = turns(folder)
    for turn in rows[:60]:
        image = folder / "opening" / f'{turn["frame"]:05d}.jpg'
        assert sha256(image.read_bytes()).hexdigest() == turn["image_sha256"]
    return rows


def hosts(mac, reader, kit, crash):
    finish = {}
    rows = {}
    metadata = read(crash / "off_line-archive.json")
    with paired_cameras(metadata) as archive:
        for role in ROLES:
            reference = read(crash / (role + "-off_line.json"))
            ubuntu = CameraPath(archive, at=role + "/off_line/")
            assert read(ubuntu / "practice.json")["notebook_sha256"] == reference["notebook"]
            folder = mac / ("mac-" + role)
            finish[role] = compare_finish(folder, reader, kit, reference, reference["peak"]["picture"])
            assert finish[role]["clean_clock"]
            rows["mac-" + role] = mac_rows(folder)
            rows["ubuntu-" + role] = turns(ubuntu)[:1679]
    pairs = {role: compare(rows["ubuntu-" + role], rows["mac-" + role]) for role in ROLES}
    changes = {host: compare(rows[host + "-selected"], rows[host + "-trial"]) for host in ("mac", "ubuntu")}
    frame64 = {label: {key: table[15][key] for key in ("image_sha256", "tool", "params", "race_score")}
               for label, table in rows.items()}
    return dict(seconds=336, decisions=1679, ubuntu_archive=metadata["sha256"],
                ubuntu_then_mac=pairs, selected_then_trial=changes, frame_64=frame64, mac=finish)


if __name__ == "__main__":
    print(json.dumps(hosts(*(Path(p).resolve() for p in sys.argv[1:])), indent=2))
