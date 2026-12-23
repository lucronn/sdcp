"""Compare original full RGB frames and time the two decoders on preloaded JPEGs."""
from argparse import ArgumentParser
from contextlib import AbstractContextManager
import ctypes as ct
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median, quantiles
import subprocess
import sys
from time import process_time_ns

from PIL import Image

HERE = Path(__file__).resolve().parent
SIZE = (1600, 1000)
BYTES = SIZE[0] * SIZE[1] * 3
memcmp = ct.CDLL(None).memcmp
memcmp.argtypes, memcmp.restype = (ct.c_void_p, ct.c_void_p, ct.c_size_t), ct.c_int


def build(source, binary):
    sys.path.insert(0, str(source))
    import jpeg_rows
    code = (source / "jpeg_rows.c").read_text() + "\n" + (HERE / "bands.c").read_text()
    if not jpeg_rows.build(code, binary):
        raise RuntimeError("Could not build the candidate against the installed JPEG library")


class Reader(AbstractContextManager):
    def __init__(self, binary):
        lib = ct.CDLL(str(binary.resolve()))
        lib.sdcp_band_history_new.argtypes = ()
        lib.sdcp_band_history_new.restype = ct.c_void_p
        self.free = lib.sdcp_band_history_free
        self.free.argtypes, self.free.restype = (ct.c_void_p,), None
        self.read = lib.sdcp_jpeg_banded_frame
        self.read.argtypes = (ct.c_void_p, ct.c_char_p, ct.c_size_t, ct.c_void_p, ct.c_size_t,
                              ct.c_void_p, ct.c_size_t, ct.POINTER(ct.c_uint))
        self.read.restype = ct.c_int
        self.state = lib.sdcp_band_history_new()
        if not self.state:
            raise MemoryError("Could not allocate band history")
        self.previous = None
        self.reused = ct.c_uint()

    def frame(self, raw):
        output = ct.create_string_buffer(BYTES)
        previous = self.previous
        self.previous = None
        if self.read(self.state, raw, len(raw), previous, BYTES if previous is not None else 0,
                     output, BYTES, ct.byref(self.reused)):
            self.previous = output
            return output
        return None

    def __exit__(self, *exc):
        self.free(self.state)
        self.state = self.previous = None


def baseline(raw):
    from jpeg_rows import read_rgb_source
    frame = read_rgb_source(raw, *SIZE)
    if frame is None:
        raise ValueError("The released native decoder rejected an expected eligible picture")
    return frame._storage


def original_camera(folder):
    pictures = {}
    sequence = []
    last = None
    for line in (folder / "turns.jsonl").read_text().splitlines():
        row = json.loads(line)
        key = row["image_sha256"]
        if key != last:
            if key not in pictures:
                data = (folder / "decision-pictures" / (key + ".jpg")).read_bytes()
                if sha256(data).hexdigest() != key:
                    raise ValueError(f"Camera picture differs at frame {row['frame']}")
                pictures[key] = data
            sequence.append(pictures[key])
        last = key
    return sequence


def compare(binary, sequence):
    totals = []
    with Reader(binary) as trial:
        for index, raw in enumerate(sequence):
            expected = baseline(raw)
            found = trial.frame(raw)
            if found is None or memcmp(expected, found, BYTES) != 0:
                raise ValueError(f"RGB difference in frame {index} of the original sequence")
            totals.append(trial.reused.value)
    return {"frames": len(sequence), "compared_rgb_bytes": BYTES * len(sequence),
            "bands": len(sequence) * 63, "reused": sum(totals), "reused_per_frame": totals}


def cases(binary):
    def jpeg(image, quality):
        stream = BytesIO()
        image.save(stream, "JPEG", quality=quality, subsampling=2)
        return stream.getvalue()
    image = Image.new("RGB", SIZE, "#998877")
    first = jpeg(image, 88)
    image.paste("#126fcb", (48, 255, 157, 257))
    boundary = jpeg(image, 88)
    quant = jpeg(image, 65)
    change = compare(binary, [first, first, boundary, quant])
    assert change["reused_per_frame"][0:2] == [0, 63]
    assert 0 < change["reused_per_frame"][2] < 63 and change["reused_per_frame"][3] == 0
    with Reader(binary) as trial:
        for bad in (jpeg(image.resize((800, 500)), 88), boundary[:len(boundary)//2] + b"\xff\xd9"):
            assert trial.frame(first) is not None
            assert trial.frame(bad) is None
            actual = trial.frame(first)
            assert actual is not None and trial.reused.value == 0
            assert memcmp(actual, baseline(first), BYTES) == 0
    return change


def timed(binary, mode, sequence):
    times = []
    with Reader(binary) as trial:
        decode = baseline if mode == "full" else trial.frame
        prior = None
        for raw in sequence:
            start = process_time_ns()
            current = decode(raw)
            times.append(process_time_ns() - start)
            if current is None:
                raise ValueError("Incomplete timed decode")
            # Normal navigation retains the preceding RGB while reading the next frame.
            prior = current
    return {"turn_ns": times, "sum_ns": sum(times), "p95_ns": quantiles(times, n=100)[94]}


def benchmark(source, binary, folder):
    def invoke(mode):
        raw = subprocess.check_output([sys.executable, __file__, source, binary, "time", folder,
                                       "--reader", mode])
        return json.loads(raw)
    for mode in ("full", "bands"):
        invoke(mode)
    samples = []
    for i in range(4):
        order = ("full", "bands") if i % 2 == 0 else ("bands", "full")
        samples.append({mode: invoke(mode) for mode in order})
    summary = {}
    for key in ("sum_ns", "p95_ns"):
        full, bands = (median(pair[mode][key] for pair in samples) for mode in ("full", "bands"))
        summary[key] = {"full": full, "bands": bands, "saving": 1 - bands / full}
    return {"pairs": samples, "summary": summary}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("binary", type=Path)
    cli.add_argument("action", choices=["build", "cases", "compare", "time", "benchmark"])
    cli.add_argument("folder", type=Path, nargs="?")
    cli.add_argument("--reader", choices=["full", "bands"])
    args = cli.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    if args.action == "build":
        build(args.source, args.binary)
    elif args.action == "cases":
        print(json.dumps(cases(args.binary)))
    elif args.action == "benchmark":
        print(json.dumps(benchmark(args.source, args.binary, args.folder)))
    else:
        pictures = original_camera(args.folder)
        result = (compare(args.binary, pictures) if args.action == "compare"
                  else timed(args.binary, args.reader, pictures))
        print(json.dumps(result))
