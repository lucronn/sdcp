def majority_merge_turn(board, direction):
    """Advance a witnessed slide only if the same reply is legal for every spawn."""
    moved, _ = slide_move(board, direction)
    if moved == board:
        return None
    possibilities = possible_merge_spawns(moved)
    votes = [0] * 4
    for child in possibilities:
        choice = merge_direction(child)
        if choice is None:
            return None
        votes[choice] += 1
    best = max(votes)
    if best * 2 <= len(possibilities):
        return None
    choice = votes.index(best)
    if any(slide_move(child, choice)[0] == child for child in possibilities):
        return None
    return choice, possibilities
