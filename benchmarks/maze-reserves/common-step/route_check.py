"""Check a proposed pair of arrows by walking backward from each possible flower."""

from collections import deque

WIDTH, HEIGHT = 30, 20
SIZE = WIDTH * HEIGHT


def _neighbors(cell):
    row, col = divmod(cell, WIDTH)
    if col:
        yield cell - 1
    if col < WIDTH - 1:
        yield cell + 1
    if row:
        yield cell - WIDTH
    if row < HEIGHT - 1:
        yield cell + WIDTH


def _distances(board, origin):
    distance = {origin: 0}
    queue = deque([origin])
    while queue:
        cell = queue.popleft()
        for neighbor in _neighbors(cell):
            if neighbor not in distance and board[neighbor] not in "#>":
                distance[neighbor] = distance[cell] + 1
                queue.append(neighbor)
    return distance


def check_route(board, start, middle, end, flower):
    """Validate flat cell indices on the original picture, before either move."""
    if not isinstance(board, str) or len(board) != SIZE or set(board) - set("#.@bf>"):
        raise ValueError("Invalid maze picture")
    if any(type(i) is not int or not 0 <= i < SIZE for i in (start, middle, end, flower)):
        raise ValueError("Invalid cell index")
    if board.count("@") != 1 or board[start] != "@" or board.count(">") != 1:
        raise ValueError("Expected one player at start and one staircase")
    if board[flower] != "f" or board[middle] != "." or board[end] != ".":
        raise ValueError("Expected a flower and two ordinary landing cells")
    adjacent = set(_neighbors(middle))
    if start not in adjacent or end not in adjacent:
        raise ValueError("Each arrow must move one orthogonal step")

    targets = [flower]
    for cell in _neighbors(flower):
        if board[cell] == ">":
            raise ValueError("Flower can move onto the stairs")
        if board[cell] != "#":
            targets.append(cell)
    paths = [_distances(board, target) for target in targets]
    distance = paths[0].get(middle)
    if distance not in (2, 4) or paths[0].get(start) != distance + 1:
        raise ValueError("First step does not approach the flower at the required distance")
    for cell, steps in _distances(board, middle).items():
        if board[cell] == "f" and cell != flower and steps <= distance + 2:
            raise ValueError("Another reachable flower is too close")

    common = {cell for cell in adjacent if board[cell] == "."}
    tied_cases = 0
    for path in paths:
        # Count all shortest alternatives, even when a battery rules out a paid step.
        nearer = {cell for cell in adjacent if path.get(cell) == path[middle] - 1}
        if len(nearer) > 1:
            tied_cases += 1
        common.intersection_update(nearer)
    if end not in common:
        raise ValueError("Second step fails for at least one flower position")
    return {
        "distance": distance,
        "cases": len(paths),
        "tied_cases": tied_cases,
        "common": sorted(common),
    }
