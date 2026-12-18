"""Retain original before, covered and recovered JPEGs on an explicit maze observation run."""
from collections import deque
from hashlib import sha256


class TerrainEvidence:
    def __init__(self, folder):
        self.folder = folder / 'terrain-pictures'
        self.recent = deque(maxlen=9)
        self.pending = {}
        self.frame = self.room = None

    def save(self, frame, jpeg, role, index, reference):
        key = sha256(jpeg).hexdigest()
        self.folder.mkdir(exist_ok=True)
        path = self.folder / (key + '.jpg')
        if not path.is_file():
            path.write_bytes(jpeg)
        return dict(frame=frame, sha256=key, role=role, index=index, reference_frame=reference)

    def observe(self, sample, size, receipt, changes):
        if sample is None or size is None or receipt.get('ok') is not True or not sample.image or (
                receipt.get('frame') != sample.frame or any(receipt.get(k) for k in ('error','notice','dropped','replaced'))
                or type(receipt.get('run_frame')) is not int or type(receipt.get('received_frame')) is not int
                or not sample.frame-sample.cadence <= receipt['run_frame'] <= receipt['received_frame'] <= sample.frame):
            self.pending.clear()
            self.recent.clear()
            self.frame = self.room = None
            return []
        frame, cadence = sample.frame, sample.cadence
        room = (size, sample.floor, sample.cells.index('>'), cadence)
        if room != self.room or frame != self.frame + cadence:
            self.pending.clear()
            self.recent.clear()
        self.room, self.frame = room, frame
        records = []
        affected = {c['index'] for c in changes}
        for index, reference in list(self.pending.items()):
            if index in affected:
                continue
            raw = sample.cells[index]
            if raw == '.':
                records.append(self.save(frame, sample.image, 'floor_again', index, reference))
            if raw != '#' or frame-reference >= 8*cadence:
                del self.pending[index]
        for change in changes:
            index, reference = change['index'], change['reference_frame']
            if self.pending.get(index) != reference:
                for f, jpeg in self.recent:
                    if reference-3*cadence <= f <= reference:
                        records.append(self.save(f, jpeg, 'before', index, reference))
                self.pending[index] = reference
            records.append(self.save(frame, sample.image, 'covered', index, reference))
        self.recent.append((frame, sample.image))
        return records
