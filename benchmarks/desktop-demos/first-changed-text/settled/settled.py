"""Require two observed copies of the same changed field before reporting it."""


class SettledChange:
    def __init__(self, anchor):
        self.anchor = anchor
        self.candidate = None
        self.first_ns = None

    def observe(self, pixels, stamp_ns):
        if pixels == self.anchor:
            self.candidate = self.first_ns = None
        elif pixels != self.candidate:
            self.candidate = pixels
            self.first_ns = stamp_ns
        elif stamp_ns - self.first_ns >= 16_000_000:
            return self.first_ns
        return None
