"""Time both containers only while the original gateway log names the same game."""
import json
import math
import re


FINISHED = re.compile(r"^\[GGA\]\[([\w-]+)\] Finished in ([0-9.]+)s$", re.MULTILINE)
ROLES = ("player", "organizer")


def scopes(row):
    cpu = row.get("cpu", {})
    if "error" in row or set(cpu) != set(ROLES):
        return None
    for counter in cpu.values():
        if (not re.fullmatch("[0-9a-f]{64}", str(counter.get("container", "")))
                or type(counter.get("cgroup_inode")) is not int or counter["cgroup_inode"] <= 0
                or type(counter.get("usec")) is not int or counter["usec"] < 0):
            return None
    identities = tuple((cpu[r]["container"], cpu[r]["cgroup_inode"]) for r in ROLES)
    if identities[0][0] == identities[1][0] or identities[0][1] == identities[1][1]:
        return None
    return identities


def game_window(samples, game, wall):
    indices = [i for i, row in enumerate(samples) if row["game"] == game]
    identities = set()
    missing = 0
    for i in indices:
        identity = scopes(samples[i])
        if identity is None:
            missing += 1
        else:
            identities.add(identity)
    errors = []
    if missing:
        errors.append("missing container counter")
    if len(identities) > 1:
        errors.append("container or cgroup changed")
    covered = 0.0
    longest = 0.0
    totals = dict.fromkeys(ROLES, 0)
    # Include the sample immediately outside either boundary when testing the
    # polling gap. Its CPU interval cannot be assigned to this game.
    for i in indices:
        now = samples[i]
        for j in (i-1, i+1):
            if 0 <= j < len(samples):
                longest = max(longest, abs(now["t"] - samples[j]["t"]))
        if i == 0 or samples[i-1]["game"] != game:
            continue
        last = samples[i-1]
        identity = scopes(now)
        if identity is None or identity != scopes(last):
            continue
        elapsed = now["t"] - last["t"]
        delta = {r: now["cpu"][r]["usec"] - last["cpu"][r]["usec"] for r in ROLES}
        if min(delta.values()) < 0:
            if "CPU counter decreased" not in errors:
                errors.append("CPU counter decreased")
            continue
        if elapsed <= 10:
            covered += elapsed
            for role in ROLES:
                totals[role] += delta[role]
    if indices and indices[-1] - indices[0] + 1 != len(indices):
        errors.append("game window interrupted")
    if longest > 10:
        errors.append("sampling gap over ten seconds")
    coverage = covered / wall
    if not 0.95 <= coverage <= 1.05:
        errors.append("wall coverage outside 95–105%")
    result = {"wall_s": wall, "covered_s": round(covered, 3), "coverage_pct": round(100*coverage, 2),
              "samples": len(indices), "missing": missing, "scope_pairs": len(identities),
              "largest_gap_s": round(longest, 3), "problems": errors, "mean_cores": None}
    if not errors:
        result["cpu_s"] = {r: round(totals[r] / 1e6, 3) for r in ROLES}
        result["mean_cores"] = {r: round(totals[r] / (1e6 * covered), 5) for r in ROLES}
    return result


def summarize(data, log, games):
    header, *samples, end = [json.loads(line) for line in data.splitlines()]
    if header != {"schema": 1, "period_s": 3.0, "counter": "cgroup v2 cpu.stat/usage_usec"}:
        raise ValueError("Unexpected counter or sampling period")
    if end.get("exit_code") != 0:
        raise ValueError("Original runner did not exit cleanly")
    finishes = FINISHED.findall(log)
    if [name for name, _ in finishes] != games:
        raise ValueError("Original gateway finish records differ from its game order")
    timestamps = [row["t"] for row in [*samples, end]]
    if (not all(math.isfinite(t) and t >= 0 for t in timestamps)
            or any(b <= a for a, b in zip(timestamps, timestamps[1:]))
            or any(row["game"] is not None and row["game"] not in games for row in samples)):
        raise ValueError("Unknown game or invalid sampler timeline")
    return {game: game_window(samples, game, float(wall)) for game, wall in finishes}
