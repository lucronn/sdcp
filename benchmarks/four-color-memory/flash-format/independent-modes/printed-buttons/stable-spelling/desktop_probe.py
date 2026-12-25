"""Run the production desktop English reader on contestant-located button interiors."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from time import perf_counter

from PIL import Image


def measure(project, installed, kit, panel, output):
    sys.path[:0] = [str(project), str(installed), str(kit)]
    from deploy.vps.text_readback import LocalOCR, recognize, transcription
    from agent import component_boxes, game_thumbnail
    from button_print import button_faces, inspect_label
    worker = LocalOCR()
    rows = []
    try:
        worker.prepare()
        if worker.process is None or worker.process.poll() is not None:
            raise RuntimeError("Desktop OCR could not prepare its English reader")
        for record in json.loads((panel / "cases.json").read_bytes()):
            jpg = (panel / (record["camera"] + ".jpg")).read_bytes()
            assert sha256(jpg).hexdigest() == record["camera"]
            small = game_thumbnail(jpg, 320)
            faces = button_faces(small, component_boxes)
            readings = []
            with Image.open(BytesIO(jpg)) as native:
                sx, sy = native.width / small.width, native.height / small.height
                start = perf_counter()
                for left, top, right, bottom in faces:
                    w, h = right - left, bottom - top
                    box = (round((left + w*.08)*sx), round((top + h*.18)*sy),
                           round((right - w*.08)*sx), round((bottom - h*.18)*sy))
                    patch = native.crop(box).convert("RGBA")
                    if max(patch.size) > 256 or inspect_label(patch.convert("L"))[0] is None:
                        continue
                    modes = []
                    for contrast in (False, True):
                        words = recognize(patch.tobytes(), *patch.size, worker=worker, run="contest-buttons",
                                          label_contrast=contrast)
                        modes.append(transcription(words))
                    readings.append(dict(box=box, ordinary=modes[0], contrast=modes[1]))
            rows.append(dict(camera=record["camera"], requested=record["requested"], readings=readings,
                             warm_ms=round((perf_counter()-start)*1000, 3)))
    finally:
        worker.close()
    output.write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    measure(*(Path(arg).resolve() for arg in sys.argv[1:]))
