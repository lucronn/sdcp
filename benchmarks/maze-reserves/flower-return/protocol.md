# Can one turn recover a flower on the way to the next floor?

The [battery trial](../flower-detour/) got to a four-way junction on floor 12 with 27 charge and went up, down and up again. A flower was two steps to the right. An earlier player with 21 charge saw the same layout, took the right turn and picked up the flower.

Test one change after a round trip that spent two units of charge without collecting anything. If the proposed move repeats the trip, consider another empty step that puts the player next to both a flower and a wall. The wall gives it a way to spend a turn in place while the flower moves. Require four empty neighboring cells, a clear delivery history, the ordinary charge fallback, more than 24 charge and stairs farther than three steps away. Existing plans take precedence.

Use the existing five-turn estimate. Require at least 0.55 and a gain of at least 0.15 over the proposed step. Allow at most two extra moves and two charge spent against the ordinary route. Require over 14 projected exit charge even if the flower gets away. Keep enough time for the longer walk and one more picture. Send one key and reconsider after delivery. [Code](return.patch) · [Boundary tests](test_flower_return.py)

The installed notebook passed 1,052 tests. Replaying the Ubuntu camera matched the first 475 replies. At 95.2 seconds the player proposed Right in place of Up. The estimated chance went from 0.582 to 0.753. This establishes the choice. A live game must show what it earns. [Recorded fork](prefix.json) · [Trial identity](package.json)

Use the first 240-second November 26, 2035 game on Ubuntu and an independent Mac check. Require the same opening and seed as the original controls, a common Ubuntu picture through the changed command, the observed landing, all 1,199 replies reproduced on each camera, 1,198 subsequent confirmations per game and matching moves, detected tiles and counters on both systems. Require a pictured pickup on floor 12 and at least 16 nutrients on reaching floor 13. Require a four-minute peak above both trials (1,271 and 1,302) and at least the current player's 1,333. A miss ends this comparison.

If it passes, compare against the selected release on November 13, 18 and 25, then two new dates, November 27 and 28. Require no loss and at least one gain on the new dates. Keep the [selected notebook](../../ring-stacking/brief/selection.json) until wider controls, stock and hosted save checks pass. [Earlier scorecards](../flower-detour/results.json)
