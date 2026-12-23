# Two flowers before the exit

In August, the old endgame rule turned away from two flowers worth 36 points to climb stairs worth 26. Both flowers were visible straight ahead. This candidate reads the current board again before each move. It keeps moving toward a visible pair when it can afford the walk and the pair is worth more than the stairs.

Replayed on the original August camera, the candidate reproduced all 599 moves of the released player, including the turn toward the flowers with 3.6 seconds left. It also matched every recorded move in February and March. In January it matched the first 2,976 moves, then kept the earlier trial's turn toward the stairs with 4.6 seconds left. The rebuilt candidate passed 705 tests. [Four decision traces](replayed.json) · [Player change](pair.patch) · [Frozen notebooks and source identifiers](identity.json)

## Registered independent practice game

The two-minute October 19, 2027 board will run once per player on the same native Ubuntu host, first the selected release, then the candidate. A gain requires the same opening layout, identical decisions and pictures before the final five seconds, all 599 replies accepted for both players, agreement between the live and replayed score readers, and a higher score confirmed on two consecutive game pictures. Keep both practice records even if a clock ends early. Report the organizer's raw and saved scores separately. [Game runner](run.py) · [Comparison](check.py)
