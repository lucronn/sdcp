from collections import deque
import unittest

from ring_stack import next_transfer, ring_task


def successors(state):
    tops = [next((i for i,p in enumerate(state) if p==peg),None) for peg in range(3)]
    for src, rank in enumerate(tops):
        if rank is None:
            continue
        for dest, top in enumerate(tops):
            if dest != src and (top is None or rank < top):
                yield (rank, src, dest), state[:rank] + (dest,) + state[rank+1:]


class TestRingStack(unittest.TestCase):
    def test_shortest_legal_move_from_every_position_through_five_rings(self):
        for count in range(1,6):
            for target in range(3):
                end=(target,)*count
                queue=deque([end])
                distances={end:0}
                while queue:
                    state=queue.popleft()
                    for _,neighbor in successors(state):
                        if neighbor not in distances:
                            distances[neighbor]=distances[state]+1
                            queue.append(neighbor)
                self.assertEqual(len(distances),3**count)
                for state,distance in distances.items():
                    move=next_transfer(state,target)
                    if distance:
                        self.assertEqual(distances[dict(successors(state))[move]],distance-1)
                    else:
                        self.assertIsNone(move)

    def test_brief_requires_both_rules_and_bindings(self):
        controls="left and right select a peg. space to lift or drop."
        goal="transfer the rings to the rightmost peg, never a larger on a smaller."
        self.assertTrue(ring_task(controls,goal))
        self.assertFalse(ring_task("drag the rings",goal))
        self.assertFalse(ring_task(controls,"score by flying through rings"))
