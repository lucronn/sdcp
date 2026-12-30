"""Pack organizer flights and interrupted captures, sharing identical decision JPEGs."""
from argparse import ArgumentParser
from hashlib import file_digest, sha256
import json
from os import link
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo


ARMS = ("stock-r35", "stock-r36", "fresh-r36", "fresh-r35")
FILES = ("turns.jsonl", "last-pair.json", "practice.json", "gga_run_details.json", "submission.parquet",
         "notebook/listening.json", "notebook/agent.py")
PREFIX_FILES = ("turns.jsonl", "last-pair.json", "notebook/listening.json", "notebook/agent.py")
ORIGINAL = {"turns.jsonl": "9d71c2ea9638b4314b57c22ad4fb9757516aaadb38df8dbeb24e0641e79faf3c",
            "last-pair.json": "841b488e467c43a1f1ab2e6cd406b94d0c5286a38baefa4bdf2fa632d9011869"}
STOCK_ARCHIVE = "5b9636e84969f6818a814d53fb57b88ee4a005dd5615a07a4e3eb92cf1412b81"


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def valid_key(key):
    return isinstance(key, str) and re.fullmatch(r"[a-f0-9]{64}", key)


def recorded_camera(ledger, ending, *, complete):
    rows = [json.loads(line) for line in ledger.splitlines()]
    frames = [r["frame"] for r in rows]
    grid = range(4, 12000, 4)
    require(frames and all(type(f) is int and f in grid for f in frames) and frames==sorted(set(frames)),
            "Invalid or unordered decision ledger")
    if complete:
        require(frames==list(grid), "Incomplete decision ledger")
    require([r["seconds"] for r in rows] == [r["frame"]/20 for r in rows], "Unexpected game clock")
    keys = {r["image_sha256"] for r in rows}
    if ending is not None:
        pair = json.loads(ending)
        require([item[0] for item in pair] == [(frames[-1]-1)/20, frames[-1]/20]
                and pair[-1][1] == rows[-1]["image_sha256"], "Unexpected final camera pair")
        keys.update(item[1] for item in pair)
    require(all(valid_key(key) for key in keys), "Invalid JPEG reference")
    return {row["frame"]: row for row in rows}, keys


def picture_keys(ledger, ending, *, complete=True):
    return recorded_camera(ledger, ending, complete=complete)[1]


def reference(directory):
    for name, pin in ORIGINAL.items():
        require(digest(directory/name) == pin, "Expected released stock camera " + name)
    return picture_keys((directory/"turns.jsonl").read_bytes(), (directory/"last-pair.json").read_bytes())


def write(bundle, name, data, *, jpeg=False):
    entry = ZipInfo(name)
    entry.compress_type = ZIP_STORED if jpeg else ZIP_DEFLATED
    entry.external_attr = 0o100644 << 16
    bundle.writestr(entry, data)


def attempt_names(names, group):
    names = list(names)
    require(len(set(names))==len(names) and names==sorted(names), f"Unordered or duplicate {group} run")
    require(all(isinstance(n, str) and re.fullmatch(group+r"/(?:stock|fresh)-r(?:35|36)-attempt-[1-9][0-9]*", n)
                for n in names), f"Invalid {group} run name")
    return names


def attempts(runs, group):
    folder = runs/group
    if not folder.is_dir():
        return []
    return attempt_names(sorted(group+"/"+p.name for p in folder.iterdir() if p.is_dir()), group)


def prefix_inventory(root, files, rows, keys):
    """Bind existing opening filenames to their bytes without manufacturing a turn for an unlogged picture."""
    photos = {p.stem for p in (root/"decision-pictures").glob("*.jpg")}
    require(all(valid_key(key) for key in photos) and keys <= photos, "Invalid or missing prefix decision JPEG")
    for row in rows.values():
        if "image_bytes" in row:
            require((root/"decision-pictures"/(row["image_sha256"]+".jpg")).stat().st_size == row["image_bytes"],
                    "Unexpected prefix decision JPEG length")
    opening = {}
    for picture in sorted((root/"opening").glob("*.jpg")):
        require(re.fullmatch(r"[0-9]{5}\.jpg", picture.name), "Invalid opening picture name")
        frame = int(picture.stem)
        key = digest(picture)
        require(frame in range(4,241,4) and key in photos
                and (frame not in rows or key == rows[frame]["image_sha256"]), "Unexpected opening JPEG reference")
        opening[picture.name] = key
    return dict(files=list(files), turns=len(rows), first_frame=min(rows), last_frame=max(rows),
                opening=opening, unlogged_pictures=sorted(photos-keys))


def pack(original, runs, output):
    stock = reference(original)
    failures = attempts(runs, "failed")
    interrupted = attempts(runs, "interrupted")
    prefixes = {}
    saved, borrowed = set(), set()
    sizes = {}
    require(not output.exists(), "Output already exists")
    with TemporaryDirectory(dir=output.parent) as temp:
        archive = Path(temp)/"flight-cameras.zip"
        with ZipFile(archive, "x", allowZip64=True) as bundle:
            for arm in (*ARMS,*failures,*interrupted):
                root = runs/arm
                files = [f for f in PREFIX_FILES if (root/f).is_file()] if arm in interrupted else FILES
                data = {name:(root/name).read_bytes() for name in files}
                rows, keys = recorded_camera(data["turns.jsonl"], data.get("last-pair.json"), complete=arm in ARMS)
                if arm in interrupted:
                    prefixes[arm] = prefix_inventory(root, files, rows, keys)
                    keys.update(prefixes[arm]["unlogged_pictures"])
                sizes[arm] = len(keys)
                for name, payload in data.items():
                    if name != "submission.parquet":
                        require(not any(word in payload for word in (b"/Users/", b"/var/folders/", b"ghp_", b"sk-proj-")), name)
                    write(bundle, arm+"/"+name, payload)
                for key in sorted(keys):
                    suffix = key+".jpg"
                    photo = root/"decision-pictures"/suffix
                    payload = photo.read_bytes()
                    require(0 < len(payload) <= 4*1024*1024 and sha256(payload).hexdigest() == key, "Changed source JPEG")
                    if key in stock:
                        if key not in borrowed:
                            require(digest(original/"decision-pictures"/suffix)==key, "Changed released reference JPEG")
                            borrowed.add(key)
                    elif key not in saved:
                        write(bundle, "pictures/"+suffix, payload, jpeg=True)
                        saved.add(key)
            card = dict(arms=list(ARMS), failed_runs=failures, reference_archive=STOCK_ARCHIVE, pictures_per_run=sizes,
                        from_released_stock=len(borrowed), in_bundle=len(saved))
            if prefixes:
                card["interrupted_runs"] = prefixes
            write(bundle, "manifest.json", (json.dumps(card,indent=2)+"\n").encode())
        link(archive, output)
    return dict(**card, archive_sha256=digest(output), archive_bytes=output.stat().st_size)


def restore(original, bundle_path, destination, pin, reuse=None):
    stock = reference(original)
    require(digest(bundle_path) == pin, "Incorrect camera download")
    require(not destination.exists(), "Use a fresh restore directory")
    with ZipFile(bundle_path) as bundle, TemporaryDirectory(dir=destination.parent) as temporary:
        tmp = Path(temporary)/"restored"
        tmp.mkdir()
        names = set(bundle.namelist())
        require(len(names)==len(bundle.infolist()), "Duplicate archive members")
        manifest = json.loads(bundle.read("manifest.json"))
        failures = attempt_names(manifest["failed_runs"], "failed")
        prefixes = manifest.get("interrupted_runs", {})
        require(isinstance(prefixes, dict), "Invalid interrupted run inventory")
        interrupted = attempt_names(prefixes, "interrupted")
        expected = {"manifest.json"}
        restored_prefixes = {}
        unique, borrowed, sizes = {}, set(), {}
        for arm in (*ARMS,*failures,*interrupted):
            root = tmp/arm
            (root/"notebook").mkdir(parents=True)
            frames = root/"decision-pictures"
            frames.mkdir()
            files = [f for f in PREFIX_FILES if arm+"/"+f in names] if arm in interrupted else FILES
            data = {}
            for name in files:
                expected.add(arm+"/"+name)
                entry = bundle.getinfo(arm+"/"+name)
                require(entry.file_size < 16*1024*1024, "Unexpected recording metadata size")
                data[name] = bundle.read(entry)
                (root/name).write_bytes(data[name])
            rows, ledger_keys = recorded_camera(data["turns.jsonl"], data.get("last-pair.json"), complete=arm in ARMS)
            keys = ledger_keys
            if arm in interrupted:
                unlogged = prefixes[arm]["unlogged_pictures"]
                require(isinstance(unlogged, list) and all(valid_key(k) for k in unlogged), "Invalid unlogged picture")
                keys = ledger_keys.union(unlogged)
            sizes[arm] = len(keys)
            for key in sorted(keys):
                suffix = key+".jpg"
                target = frames/suffix
                if key in stock:
                    borrowed.add(key)
                    src = original/"decision-pictures"/suffix
                    payload = src.read_bytes()
                    require(sha256(payload).hexdigest()==key, "Changed reference JPEG")
                    try:
                        link(src, target)
                    except OSError:
                        target.write_bytes(payload)
                elif key in unique:
                    link(unique[key], target)
                else:
                    name = "pictures/"+suffix
                    expected.add(name)
                    entry = bundle.getinfo(name)
                    require(0 < entry.file_size <= 4*1024*1024, "Unexpected JPEG size")
                    payload = bundle.read(entry)
                    require(sha256(payload).hexdigest()==key, "Changed recorded JPEG")
                    # A locally retained run can share this inode after the archived bytes are validated.
                    copy = reuse/arm/"decision-pictures"/suffix if reuse is not None else None
                    if copy is not None and copy.is_file() and not copy.is_symlink() and copy.read_bytes()==payload:
                        try:
                            link(copy,target)
                        except OSError:
                            target.write_bytes(payload)
                    else:
                        target.write_bytes(payload)
                    unique[key] = target
            if arm in interrupted:
                for filename, key in prefixes[arm]["opening"].items():
                    require(re.fullmatch(r"[0-9]{5}\.jpg", filename) and key in keys, "Invalid opening picture")
                    (root/"opening").mkdir(exist_ok=True)
                    link(frames/(key+".jpg"), root/"opening"/filename)
                restored_prefixes[arm] = prefix_inventory(root, files, rows, ledger_keys)
        card = dict(arms=list(ARMS), failed_runs=failures, reference_archive=STOCK_ARCHIVE, pictures_per_run=sizes,
                    from_released_stock=len(borrowed), in_bundle=len(unique))
        if restored_prefixes:
            card["interrupted_runs"] = restored_prefixes
        require(names==expected and manifest==card, "Camera inventory differs")
        tmp.rename(destination)
    return card


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode",required=True)
    create = modes.add_parser("pack")
    unpack = modes.add_parser("restore")
    for parser, fields in ((create,("original","runs","archive")),(unpack,("original","archive","out"))):
        for field in fields:
            parser.add_argument(field,type=Path)
    unpack.add_argument("sha256")
    unpack.add_argument("--reuse",type=Path,help="Optionally hard-link verified identical JPEGs from local captures")
    args = cli.parse_args()
    result = (pack(args.original,args.runs,args.archive) if args.mode=="pack" else
              restore(args.original,args.archive,args.out,args.sha256,args.reuse))
    print(json.dumps(result,indent=2))
