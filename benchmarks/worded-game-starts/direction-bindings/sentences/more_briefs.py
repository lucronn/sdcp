"""Exercise two additional forms of movement instructions and four mixed-role cases."""
from itertools import permutations


def additional():
    names = ("down", "left", "up", "right")
    for sequence in permutations("cfmp"):
        mapping = dict(zip(names, sequence, strict=True))
        for style in ("tap", "takes"):
            clauses = [f"tap the {key} key to step {direction}" if style=="tap" else f"{key} takes you {direction}"
                       for direction, key in mapping.items()]
            yield style, "To walk one square, " + "; ".join(clauses) + ".", mapping, "".join(sequence)
    for label, prefix, first in (
        ("negation","To walk","do not press c to go right"),
        ("two-directions","To walk","c takes you right or down"),
        ("two-keys","To walk","press c or f to go right"),
        ("camera-only","Move the camera","c takes you right"),
    ):
        yield "invalid-sentence", prefix + ", " + first + ", f takes you down, m takes you left, p takes you up.", None, label
