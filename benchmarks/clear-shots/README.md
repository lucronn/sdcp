# Ten shots I was leaving on the table

My player used to pick the biggest red target, see green in the way and wait. It could see the smaller red target the whole time. [Watch the 35-second comparison](../../media/practice-demos/clear-shots/shots.mp4)

I built a browser game with 14 chances to hit red and avoid green. I ran it twice with each player. Both versions could click the Play icon, which let me measure aiming separately. Swapping the icon for a Start button tested a second problem. [Course](arena.html) · [Four recorded runs](comparison.json)

| Opening | Previous player | Revised player | Green hits |
| --- | ---: | ---: | ---: |
| Play icon, larger target covered | 0/10 | 10/10 | 0 |
| Play icon, clear shots | 4/4 | 4/4 | 0 |
| Start button, same 14 chances | Stayed on the menu | 14/14 | 0 |

## The first shot

At frame 12 the small target was at (260, 293). The revised player aimed 18 pixels ahead at (278, 291). The game received the command on frame 13 and applied it on frame 16, 200 ms after the picture. The first white light appeared on that same frame. The previous player skipped. [Frame and click records](comparison.json)

I changed how the player ranks shots. It estimates motion from the last four pictures and checks whether green’s estimated path crosses the aim point before the click lands. If the biggest target is covered, it tries the next one. If the picture is stale, a move is in progress or every shot is blocked, it waits. The player gets the pictures and game instructions. The scorekeeper reads the click receipts and the lights on screen. [Code changes](aim.patch) · [Referee](compare.py)

The film uses the recorded pictures. I paused the first shot, added the crosshairs and sped up waits. The pairs had identical pictures through the first different decision, frame 12 for Play and frame 4 for Start. Across four runs I checked 596 decisions, 2,384 pictures and 592 acknowledgments. The last decision in each run has no following request. There were zero input timeouts. [Archive](cameras.tar.xz) · [Film receipt](film.json)

## Two fresh draws

I registered the test before drawing each seed. Each draw has 168 layouts across three screen sizes and 56 ordered color pairs. In half the layouts the wrong color crosses the preferred aim point two frames early. In the other half it covers that point at delivery. [First registration](https://github.com/lucronn/sdcp/issues/378) · [Revision](https://github.com/lucronn/sdcp/issues/378#issuecomment-8169602403)

| Second draw | Previous | Revised |
| --- | ---: | ---: |
| Hits at delivery | 84/168 | 168/168 |
| Hits clear throughout the delay | 0/168 | 168/168 |
| Clicks when the player should wait | 84/336 | 0/336 |
| 95th percentile decision time | 15.8 ms | 16.5 ms |

The previous player's 84 hits were real. All 84 points had been occupied by the wrong color earlier in the delay. I measured both outcomes to show what the extra clearance check costs. The 336 controls include 168 fully blocked layouts and 42 each with missing evidence, a held key, a held button or a running command. [Both draws](results.json) · [Thresholds](protocol.md)

My first change also hit 168/168, then failed an installed test with two Play buttons. It picked one even though the color view revealed a second one. I made the player respect competing labels before looking again at higher resolution. The fix passed all 1,112 tests and repeated 168/168 on the first draw. [First test result](first/tests.json) · [First comparison](first/comparison.json) · [Retest](tests.json) · [Repeated draw](previous.json)

## Other checks

- The previous target tests scored 144/144 with ten correct exclusions and 167/168 with distractors. The player withheld one shot. [Original](original.json) · [Distractors](old168.json)
- All four board starts worked. The two earlier wording sets scored 44/48 and 36/48. All 596 starter actions and their pictures still matched. [Board checks](board-proof.json) · [Controls](controls.json) · [Objectives](objectives.json) · [Starter games](stock-comparison.json)
- The private, offline CPU save used 925,134 bytes of the 1 MiB upload budget. I verified the 36 returned code cells, eight helpers and both edited Python files. The download repeated 298/298 actions on 1,192 pictures with 296 acknowledgments. I selected it for practice. This experiment measures a game I wrote and generated layouts. A leaderboard result requires a ranked run. [Upload](serialization.json) · [Kaggle receipt](hosted.json) · [Output hashes](returned-files.json) · [Replay](download.json) · [Selection](selection.json)

## Reproduce the checks

Run the layout audit here with Python 3.14.6 and Pillow 12.3.0. It recreates the pictures and scores the logged actions with the original timings.

```sh
python3 -I -B review.py . first | cmp results.json -
```

For the browser comparison use Python 3.12, the GGA 1.3 practice dependencies, Pillow, NumPy, Polars, z3-solver and FFmpeg with libx264. Set `KIT` to the SDK directory containing `kaggle_evaluation`.

```sh
out=$(mktemp -d)
tar -xf cameras.tar.xz -C "$out"
cp freeze.json "$out"
python -I -B compare.py "$out" .. "$KIT" "$out/comparison.json"
cmp comparison.json "$out/comparison.json"
python -I -B film.py "$out" ../../site/fonts "$out/shots.mp4"
```

To rebuild the agent, start with the [previous notebook](../board-buttons/README.md#reproduce-the-comparison). Set `parent` to its path and use the same `SOURCE` and `RUNS` directories. The replay compiles eight native helpers. Temporary paths in the binaries can change their hashes.

```sh
python -I -B build.py "$parent" "$SOURCE" "$KIT" .. "$out/trial"
cmp build.json "$out/trial/build.json"
book="$out/trial/sdcp-contest.ipynb"
setup=$(mktemp -d)
python -I -B play.py freeze "$setup" "$RUNS" .. "$parent" "$book"
cmp freeze.json "$setup/freeze.json"
ln -s "$setup/kits" "$out/kits"
python -I -B replay.py "$out" .. "$out/local.json" --local
python -I -B test_selection.py "$out/trial" "$KIT" ..
```

To play the pairs again, run `python -I -B play.py play "$setup" "$RUNS" .. "$parent" "$book"`. The original trial has its own [frozen files](first/) and [camera archive](first/cameras.tar.xz).
