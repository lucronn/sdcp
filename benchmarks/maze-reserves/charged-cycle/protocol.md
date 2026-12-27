# Can SDCP stop pacing beside the stairs?

In the [December 9 game](../second-return/fresh-boards.md) the stairs were four steps from a battery. SDCP took 20. On its first try it ran out of charge on floor three. After restarting it reached floor 15 and scored 300. [Watch both attempts](../../../media/practice-demos/maze-retry/six-on-the-retry.mp4)

The selected player only tracks reversals at 24 charge or less. With 43 left it spent four steps between the same two squares and tried to go back again. The stairs were two steps away. The [earlier diversion](../nearby-exit/README.md) saved charge but cost a point of food that was worth 31 points by the finish.

## When to leave

I count two full trips along the same empty edge. Each key needs a receipt, an unchanged position while the move is pending, and the expected landing with one charge spent. Check the floor, food, layout, score, clock and viewport. Discard broken sequences. Count only first attempts above 24 charge. Require more nutrients than floors, so an ascent adds more immediate points than a flower.

If the player proposes walking back again, look for stairs within two steps. Keep adjacent pickups. Require the shortest path and the battery planner to agree. Move one step and check the next pictures before changing another move. After a verified landing beside the stairs, apply the same checks before redirecting an immediate return. Keep the earlier low-charge, retry, memory and deadline decisions. [Player change](cycle.patch) · [Tests](test_paid_cycle.py)

## Predictions from the original cameras

I replayed the trial up to its first different reply on the [selected player's four games](../second-return/series-archives.json). Later pictures depend on that key. [Original replies](original.json) · [Code](check_cycle.py)

| December 2035 | Selected peak | Matching replies | First change | Charge | Steps to stairs |
| --- | ---: | ---: | --- | ---: | ---: |
| 7 | 1,496 | 1,199 | None | | |
| 8 | 1,144 | 316 | Down to Right at 63.4 s | 33 | 1 |
| 9 | 300 | 43 | Up to Down at 8.8 s | 43 | 2 |
| 10 | 1,855 | 945 | Up to Down at 189.2 s | 42 | 1 |

## Decision before the first trial games

Use these same four development boards. Compare the first four minutes of each [trial](candidate.json) on Ubuntu against the recorded first Ubuntu games of the [selected player](../harvest-step/selection.json). Keep failed clocks. Retry setup only if play has yet to start. [Dates and package pins](series.json)

- Check the notebook and source, 102 organizer files, 1,049 installed trial tests, 4,800 frames per clock, 1,199 replies and 1,198 following receipts. Verify the same seed and opening, and identical decision pictures through the first new key on each board. Require every picture and key to match on December 7.
- Verify paid landings for each intervention. Check the actual floor, time, food and charge at the stairs. Compare best visible scores over the four minutes including restarts.
- To try new boards I need a score above 300 on December 9, fewer moves from that battery to floor two with at least two nutrients, complete checks and zero score losses on the four comparisons. Keep the current player selected during the test.
