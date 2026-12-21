"""Render the registered players at five pictures per game second."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "portable-digits/browser-regular"))
from film import render as render_recording, verify as verify_recording

LABELS = ("Released notebook", "Reusing identical tiles")


def render(live, side, path):
    return render_recording(live, side, path, LABELS)


def verify(live, side, path):
    return verify_recording(live, side, path, LABELS)
