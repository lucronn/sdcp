"""Use an explicit start binding shared with the flap key on a pictured court."""
from pathlib import Path


def replace(path, before, after):
    code=path.read_text()
    if code.count(before)!=1:
        raise ValueError(f"Unexpected source in {path.name}")
    path.write_text(code.replace(before,after))


def apply(source):
    replace(source/"agent.py",
            "self.flap = FlapFlight(key, controls) if key else None",
            "self.flap = FlapFlight(key, controls, round_binding(controls)) if key else None")
    path=source/"flap_flight.py"
    replace(path,"class FlapFlight:\n    def __init__(self, key, controls):\n        self.key = key",
            "class FlapFlight:\n    def __init__(self, key, controls, start=(None, False)):\n"
            "        self.key = key\n        self.shared_start = start == (key, True)")
    replace(path,"        if not self.opening_sent and np is not None:",
            "        if not self.opening_sent and self.shared_start and scene is not None:\n"
            "            self.opening_sent = True\n            self.last_flap = frame\n"
            "            return \"press_key\", {\"key\": self.key}\n"
            "        if not self.opening_sent and np is not None:")
