"""Measure JPEG bytes in the player's additional cache during a separate untimed trace."""
from pathlib import Path
from runpy import run_path
import json
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def measure(source, kit, camera):
    sys.path[:0] = [str(source),str(kit)]
    import flash_sequence as flash
    one = run_path(str(HERE.parent / "replay.py"))["one"]
    original = flash.AddedLightSequence.registered_values
    report = {"requests":0,"hits":0,"peak_entries":0,"peak_key_bytes":0,"peak_frame":None}
    def sample(reader, jpeg):
        report["requests"] += 1
        key = jpeg, (reader.viewport,reader.size,reader.pads)
        hit = key in reader.registered_readings
        result = original(reader,jpeg)
        report["hits"] += int(hit)
        keys = reader.registered_readings
        sizes = [len(data) for data,_ in keys]
        assert len(keys) <= 8 and all(size <= 65536 for size in sizes)
        report["peak_entries"] = max(report["peak_entries"],len(keys))
        if sum(sizes)>report["peak_key_bytes"]:
            report["peak_key_bytes"] = sum(sizes)
            report["peak_frame"] = reader.last_frame
        return result
    with patch.object(flash.AddedLightSequence,"registered_values",sample):
        one(source,kit,camera,"trial",False,HERE/"builds.json")
    return report


if __name__=="__main__":
    print(json.dumps(measure(*(Path(p).resolve() for p in sys.argv[1:])),indent=2))
