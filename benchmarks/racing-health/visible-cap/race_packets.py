"""Retain and restore the public racing gateway's complete observation and tool catalog."""

from copy import deepcopy
from hashlib import sha256
import json

FRAME_FIELDS = ("frames", "history")
MARKER = "request_sha256"
CATALOG = "tool_catalog"


def digest(record, catalog):
    encoded = json.dumps(
        [record, catalog],
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode()
    return sha256(encoded).hexdigest()


def restore(record, catalog, jpeg):
    if MARKER not in record or catalog is None:
        raise ValueError("This recording did not retain the complete organizer request")
    fields = {k: v for k, v in record.items() if k not in (MARKER, CATALOG)}
    if digest(fields, catalog) != record[MARKER]:
        raise ValueError(
            f"Request at frame {fields.get('frame')} differs from the recording"
        )
    observation = dict(fields, image=jpeg(fields["image"]))
    for field in FRAME_FIELDS:
        observation[field] = [(t, jpeg(key)) for t, key in fields[field]]
    return observation


class Recorder:
    def __init__(self):
        self.pictures = {}
        self.rows = []
        self.catalog = None

    def retain(self, jpeg):
        raw = bytes(jpeg)
        key = sha256(raw).hexdigest()
        self.pictures.setdefault(key, raw)
        return key

    def observe(self, packet, tools):
        if MARKER in packet or CATALOG in packet:
            raise ValueError("Organizer observation contains a recording metadata key")
        fields = dict(packet, image=self.retain(packet["image"]))
        for field in FRAME_FIELDS:
            fields[field] = [[t, self.retain(raw)] for t, raw in packet[field]]
        # Freeze all public plain fields before the organizer serves its next turn.
        fields = json.loads(json.dumps(fields, ensure_ascii=False, allow_nan=False))
        row = dict(fields)
        if self.catalog != tools:
            self.catalog = deepcopy(tools)
            row[CATALOG] = self.catalog
        row[MARKER] = digest(fields, self.catalog)
        restored = restore(row, self.catalog, self.pictures.__getitem__)
        if restored != packet or self.catalog != tools:
            raise ValueError(
                f"Restored observation differs at frame {packet.get('frame')}"
            )
        self.rows.append(row)
