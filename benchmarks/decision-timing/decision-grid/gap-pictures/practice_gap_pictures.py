"""Keep original delivered JPEG pairs for observed gaps within one practice-run budget."""
from hashlib import sha256
from threading import Lock

from practice_grid import decision_grid


class GapPictures:
    def __init__(self, folder, limit):
        if type(limit) is not int or limit <= 0:
            raise ValueError("A positive JPEG byte budget is required")
        self.folder = folder
        self.limit = limit
        self.written = set()
        self.used = 0
        self.saved_pairs = 0
        self.skipped_pairs = 0
        self.lock = Lock()

    def observe(self, previous, row, jpeg):
        """Attach evidence only when consecutive deliveries leave a real grid gap."""
        if previous is None:
            return
        earlier, old_jpeg = previous
        start, stop, stride = earlier.get("frame"), row.get("frame"), earlier.get("grid_frames")
        if type(start) is not int or type(stop) is not int or type(stride) is not int or stop - start <= stride:
            return
        grid = decision_grid((earlier, row))
        if not grid or grid["gaps"] != 1:
            return
        hashes = [sha256(image).hexdigest() for image in (old_jpeg, jpeg)]
        payloads = dict(zip(hashes, (old_jpeg, jpeg), strict=True))
        with self.lock:
            additions = {key: image for key, image in payloads.items() if key not in self.written}
            cost = sum(map(len, additions.values()))
            fits = self.used + cost <= self.limit
            if fits:
                self.folder.mkdir(exist_ok=True)
                created = []
                try:
                    for key, image in additions.items():
                        path = self.folder / (key + ".jpg")
                        with path.open("xb") as stream:
                            created.append(path)
                            stream.write(image)
                except BaseException:
                    for path in created:
                        path.unlink(missing_ok=True)
                    raise
                self.written.update(additions)
                self.used += cost
                self.saved_pairs += 1
            else:
                self.skipped_pairs += 1
        row["gap_pictures"] = dict(issued_frame=start, next_frame=stop,
                                  missed_points=grid["unobserved_points"], image_sha256=hashes,
                                  stored=fits)

    def summary(self):
        return dict(limit_bytes=self.limit, saved_jpeg_bytes=self.used, distinct_images=len(self.written),
                    saved_pairs=self.saved_pairs, skipped_for_budget=self.skipped_pairs)
