# Five points for a floor

On the December 6 practice maze I changed one decision at **200.6 seconds**. The old player went up, then straight back. The new player went down. It finished with **1,080 points**, five more than before, and ran out of charge a floor earlier. [Watch the 33-second replay](../../../media/practice-demos/maze-open-approach/five-points.mp4) · [Both games](results.json) · [Issue 327](https://github.com/lucronn/sdcp/issues/327)

## Why turn down?

The old player was walking toward a flower. The flower moves too. I used the player's existing five-move search to check two possible first steps. From the square above, the search found no way to catch a flower in time. From the square below it found a possible catch and a shorter walk to the stairs. Down left an estimated seven charge at the exit, up left five.

I let that comparison change the next key on open ground, with a clear picture and a receipt for the previous key. The player checks the next picture again. The search covers a few steps. The next catch came **5.6 seconds later**. [Change](approach.patch) · [Original picture and decisions](original.json) · [Seven added tests](test_open_approach.py)

## What happened

Both players had 15 charge and 43 nutrients on floor 23. Both were down to two charge just before 206.2 seconds. At that instant the earlier player collected a battery on floor 24 and the new one caught a flower on floor 23. It picked up another flower and three batteries before leaving that floor.

| December 6 on Ubuntu | [Earlier player](../second-return/README.md) | New route |
| --- | ---: | ---: |
| Arrived on floor 24 | 204.6 s | 221.4 s |
| Charge on arrival | 5 | 0 |
| Highest floor | 25 | 24 |
| Nutrients at peak | 43 | 45 |
| Best score | 25 × 43 = 1,075 | 24 × 45 = **1,080** |

At 221.0 seconds SDCP was one step left of the stairs with one charge. The last Right key got it to floor 24. The game displayed 1,080 twice before restarting. The verifier checks the last staircase, the receipt, the new floor counter and both score readings. With no readable player position on that last board, it leaves the distances to the next battery and stairs blank. [Verification code](measure_open.py) · [Recording hashes](archives.json)

I used this board to design the change. I required a score over 1,075 **and** floor 25 before trying new boards. It missed the floor requirement. I kept the [selected notebook](../harvest-step/selection.json). The [four other mazes](../second-return/fresh-boards.md) tested the previous change. [Plan saved before play](https://github.com/lucronn/sdcp/blob/92b642e053a7cc980fce7360ff844a15fb93d99b/benchmarks/maze-reserves/open-approach/protocol.md) · [Ubuntu game](https://github.com/lucronn/sdcp/actions/runs/52112126802)

## Reproduce

The two players shared the opening and the first 1,003 pictures. The first 1,002 replies matched. I replayed all 1,199 trial replies against the original recording, checked 1,198 following receipts and reconciled 93 turns from the start of the battery detour on floor 22 to the last step. The rule intervened once. All 3,597 replies matched on three earlier recordings. The installed player passed 1,062 tests on both Mac and Ubuntu. I checked all 102 organizer files and the source and notebook hashes. [Trial and camera](https://github.com/lucronn/sdcp/releases/tag/maze-open-approach) · [Film code](show_approach.py) · [Frame hashes](film.json)

Use the [same setup](../station-approach/README.md#reproduce) with the [earlier source archive](https://github.com/lucronn/sdcp/releases/tag/maze-second-return) as `practice-source.tar.gz` and the organizer files in `kit`. Run these commands from this directory.

```sh
python -B build.py practice-source.tar.gz kit trial
python -B check_open.py assets trial/installed kit > prior.json
diff -u original.json prior.json
python -B measure_open.py assets trial/installed kit > measured.json
diff -u results.json measured.json
python -B show_approach.py assets five-points.mp4 > rendered.json
```
