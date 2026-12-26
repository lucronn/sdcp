# Ten minutes on the October maze

Both notebooks played the October 17, 2033 daily maze for ten game minutes, with fresh listeners on the same Mac. I picked this board because the trial won its earlier 45-second game 77–70. This measures whether that lead lasts on the same layout. [Original comparison](../) · [Registered clock and win condition](registration.md)

**850 to 825 for the early-arrow trial.** Both reached floor 25 on their first attempt. The selected player had 33 nutrients on that floor at 3:15. The trial had 34 at 3:21. Each retried three times. [Watch both games in 29 seconds](../../../../media/practice-demos/maze-full-clock-october/ten-minutes.mp4) · [Selected player's peak picture](records/parent/03900.jpg) · [Trial's peak picture](records/trial/04020.jpg)

| Best score before | Selected notebook | Early-arrow trial |
|---|---:|---:|
| 45 seconds | 70 | 77 |
| 2 minutes | 336 | 336 |
| 5 minutes | 825 | 850 |
| 10 minutes | 825 | 850 |

![Best pictured scores over the full ten-minute clock, with each restart marked](scores.png)

In attempt order, the selected player's peaks were **825, 154, 792 and 126**. The trial's were **850, 154, 494 and 280**. The selected player was six seconds quicker to reach at least 825. Each notebook answered all 2,999 scheduled decisions. Both local organizer runs returned an empty raw score and wrote 0.0 to the output row. The scores above come from the game display. [Both audits and input ledgers](records/) · [Paired results](results.json)

The two players' first 36 acknowledged keys matched in order. Later, seven early moves could be compared against exactly the same starting, waiting and intermediate pictures from the other game. Six led to the same next arrow. On one intermediate picture, the selected player went up and the trial went right. That changes the route as well as the timing. [Per-move comparisons](results.json)

## Evidence

The two runs produced **2,768,836,551 bytes of decision JPEGs**. The recorder preserved every byte in **546,077,422 bytes**, a reduction of **80.3%**. It compresses the original JPEGs on the existing evidence worker after the reply. The ledger supplies each frame, length and SHA-256. Six tests exercise byte-for-byte recovery, substitution, extra or missing frames, damaged compression and duplicate frame numbers. [Recorder](camera_stream.py) · [Checks](test_camera_stream.py) · [Sizes and checksums for download](archives.json)

The audit reads every delivered JPEG in order, checks its size and digest, reads the scoreboard again, reconstructs each attempt, and replays both players' actions using the original clock and receipts. The separate path checker verifies all the shortest approaches for each early arrow. To compare a specific choice between players, it requires matching pictures at the first move, the wait and the intermediate landing in the same attempt. [Clock and score audit](audit.py) · [Route comparisons](pair_choices.py)

### Two moves the trial couldn't confirm

The trial sent ten early arrows. It confirmed six walks and two pickups while playing. The other two reached the expected square with the expected battery and nutrient count. Both triggered an extra wait because a tile elsewhere in the room changed classification. At 66.0 seconds a pickup message covered the tile. At 89.8 seconds a yellow marker had faded away to reveal a wall. The rule compares the whole room to confirm a local move. [Each arrow and its outcome](records/trial/pairs.json) · [Expected and pictured landings](results.json)

![Two groups of original game frames showing the pickup text and fading marker](terrain-crops.png)

The next notebook tested a narrower landing check on these original pictures and two live boards. [Revised player, side-by-side replay and scores](../pictured-landings/)

## Reproduce

Download the two camera streams and practice records from the data release. The archive includes the native run details, local output rows, action ledgers and original attempt pictures. Each notebook and its installable source come from its own release. [Full-clock data](https://github.com/lucronn/sdcp/releases/tag/maze-full-clock-october) · [Selected player](https://github.com/lucronn/sdcp/releases/tag/whole-line-fifteen) · [Experimental player](https://github.com/lucronn/sdcp/releases/tag/shared-maze-arrow)

Set `kit` to the organizer's public dataset. Set `parent` and `trial` to the respective installed participant directories with their native helpers. From the public checkout, use Python 3.12 with the practice dependencies and zstd on PATH.

```sh
study=benchmarks/maze-flower-approach/shared-arrow/ten-minutes
mkdir full-clock
tar -xf practice-records.tar.gz -C full-clock
mv parent-decisions.zst full-clock/parent/decisions.zst
mv trial-decisions.zst full-clock/trial/decisions.zst
python "$study/audit.py" parent "$parent" "$kit" full-clock/parent checked/parent
python "$study/audit.py" trial "$trial" "$kit" full-clock/trial checked/trial
python "$study/compare.py" full-clock checked checked-results.json
cmp checked-results.json "$study/results.json"
```

A fresh game can be run with `python "$study/play.py" trial TRIAL_PACKAGE "$kit" new-game`. The package contains the published notebook, source tarball and installed source. The same command accepts `parent` with the selected package. [Paired experiment](https://github.com/lucronn/sdcp/issues/254)
