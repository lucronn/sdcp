# Same moves, less time

My tile player kept looking for the board while the tiles were moving. On eight recorded games it searched for the grid **1,034 times in 1,189 decisions**. It had stayed put.

I now check where the tile faces meet the gutters on each of the four sides. When those edges and the corners line up, the player can look for motion in the places it already knows. If a number is obscured, it still needs the prior key receipt and a visible crossing before choosing an early direction. It still checks every possible new tile. I also eliminated a second vote over the same positions.

The first draft passed the recordings and got a separate test wrong. I shifted the whole board down 20 pixels while keeping the corner colors the same. The player pressed Left. With the edge check it waits, like the previous build. [Regression test](test_timing.py) · [Player change](timing.patch)

## Replaying the exact same pictures

I restored each organizer request, including tools, prior actions and extra pictures delivered after a gap. I checked the serialized bytes before passing it to the player. Both versions returned the recorded action and parameters on every request, including the ones next to three missed decisions. A replay can measure the calls the organizer made. It cannot reconstruct an opportunity that the organizer skipped.

Each build played all eight histories twice. I ran the original, revision, revision and original in separate processes with the same seven native libraries and a fresh player for each game. I timed just the player call, including each first reply.

| Thread time | Previous | Revised |
| --- | ---: | ---: |
| Total for 2,378 calls | 19.56 s | 10.88 s |
| Median | 7.50 ms | 3.34 ms |
| 95th percentile | 14.90 ms | 9.78 ms |
| 99th percentile | 23.14 ms | 17.18 ms |

That saved **44.4% of CPU time**. In a separate pass the grid search ran 35 times, down from 1,034. The direction planner ran 10,515 times, down from 12,460. Decoding and resizing images took 3.83 s in that pass. [Timings and original stalls](timing.json) · [Original profile](profile-a.json) · [Revised profile](profile-final.json)

## Live browser comparison

I went back to the [board that lost a decision twice](../merge-motion/README.md). I played both versions twice, reversing who went first. Each 30-second game returned 149 decisions and earned **788 verified points on 72 confirmed slides**. The final key in each run ran out of pictures and earned zero. All four sequences of decision pictures, frames, actions and parameters matched.

| Organizer reply time | Previous | Revised |
| --- | ---: | ---: |
| Median | 15.37 ms | 9.68 ms |
| 95th percentile | 26.07 ms | 19.58 ms |
| Slowest reply | 41.14 ms | 38.39 ms |
| Missed decisions | 0 of 298 | 0 of 298 |

Both versions completed these runs. The previous stalls involved 155 and 238 ms of elapsed time, of which the player thread used 33 and 17 ms. Scheduling and delivery can still matter. [Live clocks and audits](live.json) · [Original first](a1.json) · [Revised second](b1.json) · [Revised first](b2.json) · [Original second](a2.json)

## Selection

I chose the faster build for the next submission decision. It passed 19 focused checks, 1,112 installed tests, 334 movement cases, 144 moving targets and 232 drag cases. The four public starter games matched the ranked player on all 596 actions and pictures. Kaggle completed a private offline CPU run and returned all 32 Python modules unchanged. My public score is still **0.164**. [Checks and hashes](results.json) · [Starter comparison](stock.json) · [Kaggle receipt](hosted.json) · [Issue 360](https://github.com/lucronn/sdcp/issues/360)

## Check the numbers

In this directory, regenerate the timing summary from the six included traces using Python 3.12. Each timing row contains game frame, thread nanoseconds and wall nanoseconds. The checker compares the digest of the ordered requests and replies across runs. I use nearest rank for percentiles.

```sh
python3 -B compare_timing.py . | cmp - timing.json
```

To build the player and run new games, follow the [preceding build and field setup](../merge-motion/README.md#reproduce-the-runs) through the legal-vote player. Set `$SOURCE` to the released practice source and `$KIT` to the offline organizer. I used Python 3.12.11 with Pillow 13.0.0 for live runs. For the tests, install the new player modules and native helpers together in `$INSTALLED`.

```sh
python -B build_timing.py "$OUT/legal/sdcp-contest.ipynb" "$SOURCE" "$OUT/timed"
PYTHONPATH="$INSTALLED:$SOURCE/tests:$KIT:../merge-motion" python -B -m unittest test_motion test_legal test_timing
for run in a1 b1 b2 a2
do
  case "$run" in
    a*) build=legal ;;
    b*) build=timed ;;
  esac
  python -B ../merge-motion/run_board.py "$RUNS" .. "$OUT/$run" --salt visible-movement-c3e69ffc6804589b --play "$OUT/$build/sdcp-contest.ipynb"
done
python -B live.py .. "$OUT" eba4cb099b2a1ea799c1dcadd7e5bb0d85afdc02ffa4ce3ec7f5f5e87bd933f8
```

The [request replay](replay.py) requires the original local camera folders, including the interrupted sessions listed in `RECORDINGS`. The public traces contain hashes, timings and game outcomes. The local JPEGs and serialized requests stay with the recordings.
