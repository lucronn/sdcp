# The gray tile SDCP missed

I changed how the player finds the holes in the tiles. On one familiar FORFOUR game the score went from **0 to 49**. The original made 68 taps. The fix made 20. Both saw the same first 500 pictures. [Watch the slow replay](../../../media/practice-demos/tap-response/the-gray-tile.mp4) · [The first different decision](contrast.json) · [Both live runs](#one-minute-on-each-game)

## What does Space do?

One press starts the game. Another turns the board. After a second of stillness, revision 29 treated three turns as restarts and lost track of what it had learned. [Previous attempts](../score-feedback/repeat.json) · [Reviewed pictures](review.csv)

I checked twelve recorded game openings. All twelve screens first changed two pictures after Space arrived. Then I looked for taps after a full second of stillness. I found 93 taps in eight games, with 81 distinct pairs of before and after pictures. I labeled those pairs by eye and ran the detector on the pictures.

| Visible effect | Pairs | First change after delivery | Turns detected |
|---|---:|---:|---:|
| Board rotated | 12 | 50 ms | 12 |
| Game over cleared | 66 | 100 ms | 0 |
| Screen stayed still | 3 | — | 0 |

All twelve rotations came from FORFOUR. In a game already in motion, shortening the pause to 200 ms produced both delays during ordinary play. Timing alone would fool the player. [Observations and counterexamples](responses.json) · [Measurement](responses.py)

The player gets four pictures every 200 ms. On picture 36 the SDK confirmed the press. On picture 37 five colored tiles had moved around a gray tile. On picture 40 SDCP could compare the whole batch. Exactly one quarter turn explained every tile's color and position. That gave it the pivot and direction. The player kept its place in the same attempt.

The code supplies the idea of a quarter turn and a preference for groups of the same color. The player learns the pivot and direction in the current game. It tries all four orientations against the marked lane and sends at most one tap before looking again. It uses the brief, the pictures, the available controls and the receipts. The player needs a valid receipt and a unique fit to learn a turn. It starts each new game with an empty history. [Player](turn.patch) · [Tests with moved boards, reversed turns, noise and failed presses](test_turn.py)

## How a yellow line cost a tap

The first experiment recognized the turn and still got **zero**. At 24.80 seconds a yellow line ran through the gray tile. I had used the darkest color channel at each pixel to find bright centers. At the pivot that gave a difference of 26 between the center and the brightest edge. My cutoff was 42. The detector lost the board and the player sent another tap. [First patch](pilot/turn.patch) · [First run](pilot/compare.json)

I measured contrast separately in red, green and blue. The same spot gave **149, 108 and 18**. The player could now place all eleven tiles. Waiting was the only orientation that would put the incoming yellow next to another yellow.

| Time | First version | Color fix |
|---|---|---|
| 24.80 s | Asked for a tap | Waited |
| 25.00 s | Space arrived after picture 500 | Same 500 pictures |
| 25.05 s | Board turned | Board held its position |
| 30.00 s | 0 points | 0 points |
| 31.00 s | 0 points | 49 on two consecutive pictures |
| End of minute | 68 taps, 0 points | 20 taps, 49 points |

The two players made more decisions after their paths split. The 49 points measure the entire run. I checked both detectors on the same picture at 24.80 seconds. [Exact picture and readings](contrast.json) · [Rebuild that comparison](contrast.py)

## One minute on each game

I compared each experiment with the same revision 29 recordings. In FORFOUR each first disagreed with revision 29 on decision 18, at 3.60 seconds. Both waited. Revision 29 tapped. The first 76 pictures matched, then picture 77 differed. I ran each package live on this game and kept both recordings. On the other five games each reproduced every old command, so the scores there come from replay. These are familiar practice games. The independent six-game draw uses the original [revision 29](../score-feedback/README.md).

Each cell gives the highest confirmed points at **30 seconds → 60 seconds**. The judge requires the whole number in the same counter on consecutive pictures. It checks through pictures 596 and 1,196.

| Game | Revision 29 | First experiment | Color fix |
|---|---:|---:|---:|
| JUMP ON | 1 → 24 | 1 → 24 | 1 → 24 |
| ZARTAN | 72 → 72 | 72 → 72 | 72 → 72 |
| FORFOUR | 0 → 0 | 0 → 0 | **0 → 49** |
| DESCENT S | 90 → 90 | 90 → 90 | 90 → 90 |
| TEETER | 10 → 31 | 10 → 31 | 10 → 31 |
| FROOOOG | 4 → 4 | 4 → 4 | 4 → 4 |

Seven earlier players had scored zero on this same FORFOUR seed. That includes notebook `#389`, the timer and the control that presses Space once. [Earlier scores](../score-feedback/rematches.json)

I restored the recordings and replayed all 1,794 commands per package through the practice server. Both matched. In the live games the slowest responses took 18.118 ms and 29.139 ms respectively. The slowest stored replay response took 71.487 ms. All were under 200 ms. [First capture](pilot/recordings/forfour/capture.json) · [Second capture](recordings/forfour/capture.json) · [Commands, turns and timings](compare.json)

The detector needs a clear lane and at least five rings including the approaching piece. Some pictures after the score changes have too few rings. If the board stays unreadable for a second, SDCP can fall back to its previous timing policy. I tested the fix on one seed of the game I used to develop it.

## Reproduce the experiment

Start with the original practice SDK and the [revision 29 build](../score-feedback/README.md#reproduce-the-rematches) through the first shell block. Keep that shell and change to this directory. Use Python 3.12. These commands rebuild both notebooks, restore their recorded pictures and check every command. Timings are measured again and must stay under 200 ms.

```sh
set -e
PILOT="$OUT/original-turn"
FIX="$OUT/color-turn"
python -I -B build.py "$R29" "$SOURCE" "$KIT" ../.. "$PILOT" --pilot
python -I -B build.py "$R29" "$SOURCE" "$KIT" ../.. "$FIX"
cmp pilot/build.json "$PILOT/build.json"
cmp build.json "$FIX/build.json"
cmp pilot/imports.json "$PILOT/imports.json"
cmp imports.json "$FIX/imports.json"
python -I -B ../one-key/restore.py ../.. "$SOURCE" "$PILOT" "$R29" > "$OUT/pilot-restore.json"
cmp pilot/restore.json "$OUT/pilot-restore.json"
python -I -B ../one-key/restore.py ../.. "$SOURCE" "$FIX" "$R29" > "$OUT/fix-restore.json"
cmp restore.json "$OUT/fix-restore.json"
python -I -B test_turn.py "$FIX/modules" "$KIT" ../.. > "$OUT/turn-tests.json"
cmp turn-tests.json "$OUT/turn-tests.json"
python -I -B ../one-key/test_timing.py "$FIX/modules" "$KIT" "$OUT/turn-timing.json"
cmp timing-tests.json "$OUT/turn-timing.json"
python -I -B ../score-feedback/test_feedback.py "$FIX/modules" "$KIT" ../.. "$OUT/turn-feedback.json"
cmp feedback-tests.json "$OUT/turn-feedback.json"
python -I -B responses.py ../.. "$FIX/modules" "$KIT" > "$OUT/responses.json"
cmp responses.json "$OUT/responses.json"
python -I -B compare.py ../.. "$KIT" "$SOURCE" "$CACHE" "$PILOT" pilot/recordings --reference pilot/compare.json > "$OUT/first-turn.json"
cmp pilot/compare.json "$OUT/first-turn.json"
python -I -B compare.py ../.. "$KIT" "$SOURCE" "$CACHE" "$FIX" recordings --reference compare.json > "$OUT/second-turn.json"
cmp compare.json "$OUT/second-turn.json"
python -I -B contrast.py ../.. "$KIT" "$PILOT" "$FIX" > "$OUT/contrast.json"
cmp contrast.json "$OUT/contrast.json"
```

The first six tests missed the yellow stripe. I added a seventh with a gray pivot under a colored guide. Running `test_turn.py` with `"$PILOT/modules"` reproduces one failure in `test_guide_across_gray_pivot`. The fix passes all seven, the eleven timing tests and the fifteen score tests. [Turn tests](turn-tests.json) · [Timing](timing-tests.json) · [Scores](feedback-tests.json)

I used [board_trial.py](board_trial.py) to record the two live games through the practice SDK. FORFOUR and crisp-game-lib are by ABA Games. [Game source](https://github.com/abagames/crisp-game-lib-games/tree/cfb39d2f988feb5918eb83697145b5a35adabf58/docs) · [Game license](../one-key/LICENSE.txt) · [Runtime license](../one-key/runtime-LICENSE.txt)
