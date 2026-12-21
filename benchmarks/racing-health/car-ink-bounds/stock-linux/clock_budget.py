"""Account for the organizer's load and stop reserve within its stock wall allowance."""

import ast
import hashlib


SLACK_S = 240.0
STOP_RESERVE_S = 30.0
RESERVE_FRACTION = 0.25


def check_clock_source(path, expected_sha256):
    source = path.read_bytes()
    assert hashlib.sha256(source).hexdigest() == expected_sha256
    root = ast.parse(source)
    constants = {node.targets[0].id:node.value.value for node in root.body
                 if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name)
                 and isinstance(node.value,ast.Constant)}
    assert constants["WALL_SLACK_S"] == SLACK_S and constants["STOP_RESERVE_S"] == STOP_RESERVE_S
    code = {ast.unparse(node) for node in ast.walk(root) if isinstance(node, ast.BinOp) or isinstance(node, ast.Call)}
    assert "budget_s + WALL_SLACK_S" in code
    assert f"min(STOP_RESERVE_S, {RESERVE_FRACTION} * self.wall_s)" in code
    assert "t_entry + self.wall_s - reserve - time.monotonic()" in code


def game_budget(render, requested_s):
    if not render or any(render.get(key) is None for key in ("wall_s", "load_s", "episode_wall_s", "game_s")):
        return {"timing_available": False}
    allowance = render["wall_s"]
    assert allowance == requested_s + SLACK_S
    reserve = min(STOP_RESERVE_S, allowance * RESERVE_FRACTION)
    available = allowance - reserve - render["load_s"]
    played = render["episode_wall_s"]
    assert render["load_s"] >= 0 and played >= 0 and render["game_s"] >= 0
    required = requested_s / available if available > 0 else None
    measured = render["game_s"] / played if played > 0 else None
    return dict(timing_available=True, allowance_s=allowance, load_s=render["load_s"], stop_reserve_s=reserve,
                available_play_s=round(available, 2), active_wall_s=played, game_s=render["game_s"],
                unused_play_s=round(available-played, 2),
                game_seconds_per_wall_second=round(measured, 4) if measured is not None else None,
                minimum_game_seconds_per_wall_second=round(required, 4) if required is not None else None,
                required_speedup_pct=round(100*max(0.0, required/measured-1), 2)
                if required is not None and measured else None)
