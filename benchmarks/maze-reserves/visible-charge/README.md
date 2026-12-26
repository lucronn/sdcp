# Taking the battery one square away

My maze player had one charge left. There was a battery on its right and empty floor on its left. It went left. The revised rule went right, picked up the battery, and made it to floor 12. [Watch both pickups](https://lucronn.github.io/sdcp/#replay-9332a682a4971721)

## What changed

The notebook already had a route planner and a flower chase. When the planner could see the battery one step away but could not find a route to the exit, the chase sometimes replaced its choice. The revised notebook takes that battery if the alternative is an empty square. It also takes a single adjacent battery when walking onto empty floor would spend its last point. The arrow goes through the ordinary game controls. The player waits for the next picture before committing to another step. [Movement change](planner.patch) · [Eight focused tests](test_visible_charge.py) · [Installed notebook and six native helpers](package.json)

| November 12 practice camera | Previous choice on that picture | Revised choice | Pictured result |
| --- | --- | --- | --- |
| 88.4 seconds, full candidate | Down | Left | 10 charge became 15 at 88.8 s |
| 191.6 seconds, last-charge rule alone | Left | Right | 1 charge became 6 at 192.0 s |

The first change came after 441 matching decisions. I tested the last-charge rule separately so the earlier pickup could not change the route to the second battery. The second check matched the previous notebook for 957 decisions. Both stock Mac games finished their clocks, and all 499 and 999 issued actions replayed exactly. The isolated player reached **192 points at 199.6 seconds**. That score comes from its own 200-second game. [First pickup and input receipt](mac100-proof.json) · [Last-charge pickup and input receipt](mac200-proof.json) · [Previous notebook replayed on both cameras](control-replays.json) · [Camera and notebook downloads](https://github.com/lucronn/sdcp/releases/tag/maze-visible-charge)

## Paired practice

The direct comparison uses the previous maze-last-charge-crossing notebook. The competition download is whole-line-fifteen. The four-minute comparison has one known failing board, two fresh boards and an October control. I added a separate check of a previously high-scoring November board when the new player chose a different move on its archived camera. [Registered scores and eligibility](registration.md) · [November 13 check](prior-board.md) · [Frozen notebook digests](candidate.json) · [Run the comparison](reproduce.md) · [Issue 260](https://github.com/lucronn/sdcp/issues/260)
