"""Return the longest clear route, with the original stripe, input and path tie-breaks."""

from heapq import heappop, heappush


def ranked_route(clear, car, prefix, stripe, *, keys, translate, horizon):
    x, y = car[:2]
    off = pushes = 0
    path = b""
    for tick, accepted_keys in enumerate(prefix, 1):
        direction = keys.index(accepted_keys)
        x, y = translate(x, y, direction)
        if not clear(x, y, tick):
            return dict(
                clear_ticks=tick - 1,
                first_blocked_center=[x, y],
                prefix_blocked=True,
                path=list(path),
            )
        off += abs(x - stripe) > 7
        pushes += bool(direction)
        path += bytes([direction])

    # Each extension can only increase its rank. The first route removed at a
    # given depth therefore has the best rank attainable at that depth.
    frontier = [(off, pushes, path, x, y)]
    best = {(len(path), x, y): (off, pushes, path)}
    longest_tick = -1
    while frontier:
        off, pushes, path, x, y = heappop(frontier)
        tick = len(path)
        if (off, pushes, path) != best[(tick, x, y)]:
            continue
        if tick > longest_tick:
            longest_tick = tick
            winner = off, pushes, path
        if tick >= horizon:
            break
        for direction in range(len(keys)):
            nx, ny = translate(x, y, direction)
            if not clear(nx, ny, tick + 1):
                continue
            rank = (
                off + (abs(nx - stripe) > 7),
                pushes + bool(direction),
                path + bytes([direction]),
            )
            state = tick + 1, nx, ny
            if state not in best or rank < best[state]:
                best[state] = rank
                heappush(frontier, (*rank, nx, ny))
    off, pushes, path = winner
    return dict(
        clear_ticks=longest_tick,
        prefix_blocked=False,
        path=list(path),
        off_stripe_ticks=off,
        input_ticks=pushes,
    )
