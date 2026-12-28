"""Read complete directional keyboard tables from an organizer's control brief."""

import re

from thrust_flight import flight_table_columns, flight_table_rows


DIRECTIONS = ("right", "down", "left", "up")
DIRECTION = r"\b(right|down|left|up)\b"
WALK = r"(?:move|walk|step|navigate|fly|steer)(?: (?:the )?(?:player|avatar|character))?"
SLIDE = r"(?:move|slide|shift|push)(?: (?:the |all )?tiles?)?"
STEER = r"(?:turn|steer|move|navigate)"


def _keyboard_key(cell):
    if re.fullmatch(r"[a-z0-9]", cell):
        return cell
    arrow = re.fullmatch(r"(?:arrow ?(right|down|left|up)|(right|down|left|up) arrow)", cell)
    if arrow:
        return "Arrow" + (arrow[1] or arrow[2]).title()
    return None


def table_directions(controls, *, tiles=False, steering=False):
    """Return planner-order keys, () for unsafe movement, or None for unrelated text."""
    if "|" not in controls:
        return None
    parsed = flight_table_rows(controls)
    if parsed is None:
        if any(flight_table_columns(line) for line in controls.splitlines()):
            return ()
        return None

    columns, rows, prose = parsed
    motion = SLIDE if tiles else WALK
    if steering:
        motion = STEER
    action_pattern = re.compile(
        rf"{motion}(?: one (?:square|tile|step))? {DIRECTION}(?: per press)?"
    )
    mapping = {}
    other_keys = set()
    for row in rows:
        action = " ".join(row[columns["action"]].split()).rstrip(".")
        if "device" in columns:
            device = row[columns["device"]]
            if device in ("mouse", "touch", "pointer", "gamepad", "controller", "mobile"):
                continue
            if device not in ("keyboard", "keys"):
                return ()
        key = _keyboard_key(row[columns["key"]])
        match = action_pattern.fullmatch(action)
        if not match:
            if re.search(DIRECTION, action):
                return ()
            if key:
                other_keys.add(key)
            continue
        direction = match[1]
        if not key or direction in mapping or key in mapping.values():
            return ()
        mapping[direction] = key

    if not mapping:
        if any(re.search(DIRECTION, row[columns["action"]]) for row in rows):
            return ()
        return None
    if len(mapping) != 4 or other_keys.intersection(mapping.values()):
        return ()
    # A second movement legend, exclusion, or different control scope is ambiguous.
    if re.search(DIRECTION, prose) or re.search(
        r"\b(?:arrows?|wasd|camera|cursor|pointer|menu|pan|scroll|never|not|avoid|except|instead)\b|n't\b",
        prose,
    ):
        return ()
    return tuple(mapping[direction] for direction in DIRECTIONS)
