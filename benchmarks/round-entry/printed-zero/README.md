# Six mines in three squares

I taught SDCP that a blank square meant zero. I forgot to teach it what a **printed** zero looked like. When Moon Survey put one in the corner, the closest digit SDCP knew was six. There were three places to put the mines. It spent the next 28 seconds waiting.

[Watch the slow comparison](../../../media/practice-demos/printed-zero/six-mines-three-squares.mp4) · [Registered test](https://github.com/lucronn/sdcp/issues/399#issuecomment-8200416519) · [Results](summary.json)

| 30 seconds per player | Revision 25 | Revision 26 | Practice points |
|---|---:|---:|---:|
| [Moon Survey](fields/meaning/result.json) | [1 of 68 safe squares](fields/meaning/r25.jpg) | [25 of 68](fields/meaning/r26.jpg) | 1 → 8 |
| [Shale Survey](fields/transfer/result.json) | [1 of 54](fields/transfer/r25.jpg) | [8 of 54](fields/transfer/r26.jpg) | 1 → 8 |

Both games stopped short of a clear. Moon Survey showed **zero mines hit**. The practice judge counts up to eight separate accepted clicks with visible results in each game. Across the **19 familiar practice fields**, the score rose from **31 to 45 out of 152**. Every move matched in the other 17 games. These are local results.

## What SDCP saw

![The original camera frame from Moon Survey. The revealed top left square contains a printed zero.](fields/meaning/clue.jpg)

The contest SDK sends four pictures per turn, the controls and the previous action receipt. The player works from the pixels of the revealed face. The judge reads the score separately.

The shared tile reader knows a blank and the digits one through eight. When a minefield tile looks like a six, an eight or an unknown digit, I added another check. SDCP separates ink from background at three contrast levels and fills the hole in the middle. A break lets the fill escape. A short hole can belong to a six or an eight.

The hole must stay closed and span at least half the digit’s height at all three settings. A second set of numeral shapes, already used for the flag counter, has to read zero at least twice with no conflicting digit. In the middle reading above, the hole was **9 pixels tall out of 15**. All three readings said zero. The same check worked on [dark ink on a light square](fields/transfer/clue.jpg). [Player change](printed-zero.patch) · [Measured pixels and clicks](readings.json)

## The first different move

| Game clock | Moon Survey |
|---|---|
| 0.80 s | Both players asked to open the corner. |
| 1.15 s | The first safe square appeared. |
| 1.40 s | Both had seen the same 28 pictures. Revision 25 waited. Revision 26 had three safe choices and requested the square immediately to the right. The reply took 2.409 ms. |
| 1.60 s | The next camera packet confirmed the click. |
| 1.75 s | The number one appeared and the safe count went up to two. |
| 15.60 s | The player had read the 25th square. That was its last reveal. |

After the two opening clicks, all 31 further requests across both games targeted squares the visible clues established as safe. Each received confirmation and a readable result. The separate score receipt covers the first eight in each game. [Old decisions](old-clues.json) · [New decisions](new-clues.json) · [Replay and evidence checks](readings.py)

## How often it worked

I froze the build and the renderer before using the [registration comment](https://github.com/lucronn/sdcp/issues/399#issuecomment-8200416519) to seed 120 new sets of tiles. I varied typeface, size, position, colors and JPEG compression. These test variations in the printing of familiar symbols.

| Rendered input | Revision 25 | Revision 26 |
|---|---:|---:|
| Printed zeroes read correctly | 0/120 | 119/120 |
| Digits 1–8 read correctly | 960/960 | 960/960 |
| Other digits or damaged rings called zero | 0/1,200 | 0/1,200 |
| Blank squares recognized | 110/120 | 110/120 |

The earlier player read 81 zeroes as sixes, 13 as eights and left 26 unread. The updated player read one as an eight. Both assigned a nonzero digit to 70 of the 240 damaged rings. That error still needs work. In 16 checks with missing, refused, late or unsettled evidence, both players withheld the next click. [Tile generator](render.py) · [Earlier readings](r25-digits.json) · [New readings](r26-digits.json) · [Delivery and cache tests](check_zero.py)

## What I verified

I checked **2,831 decisions per version**, 149 in each field. I replayed the earlier camera through the first changed action. Where the actions differed, I ran the new notebook in the offline browser SDK from frame zero and checked the complete recording. I verified all 19 comparisons again from the published files. The slowest reply in the two new runs took **48.579 ms**. Across all credited recordings the maximum was 126.677 ms, under the 200 ms limit. [Comparison code](fields.py) · [Per-game records](fields/) · [Build and test hashes](registration.json)

The two new camera archives take 498,420 bytes, down from 573,228 bytes for standalone copies. The reader restored seven identical images from earlier recordings and verified every byte. [Moon Survey](fields/meaning/r26.tar.xz) · [Shale Survey](fields/transfer/r26.tar.xz)

Two clean builds matched. I verified all 34 modules on clean and stale installs. The 711,880-byte upload passed the size check. All 1,112 installed tests, 230 regression checks and 707 focused checks passed. The player matched 6,109 earlier decisions, 447 puzzle moves and all 596 starter turns. [Build](build.json) · [Imports](imports.json) · [Tests](tests.json) · [History](history.json) · [Starter games](stock-comparison.json)

## Reproduce the comparison

Use Python 3.12, Git and the [same offline practice environment](../README.md#rebuild-and-replay). The summary check uses the published reports. Run it from this directory.

```sh
python -I -B verify.py | cmp summary.json -
```

For the full replay, set `RUNS` to the original runs directory, `PARENT` to the #397 notebook and `OUT` to a new directory. The first two players are required to check the source recordings. The next two make the comparison. The scripts restore one camera at a time.

```sh
(
set -e
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
mkdir -p "${OUT:?Choose a new OUT directory}"
python -I -B ../caption/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$OUT/r19"
python -I -B ../contrast-checks/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$OUT/r24"
python -I -B ../jump-label/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$OUT/r25"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$OUT/r26"
R19="$OUT/r19/sdcp-contest.ipynb"
R24="$OUT/r24/sdcp-contest.ipynb"
R25="$OUT/r25/sdcp-contest.ipynb"
R26="$OUT/r26/sdcp-contest.ipynb"
cmp build.json "$OUT/r26/build.json"
python -I -B restore.py ../.. "$SOURCE" "$OUT/r26" "$R25" > "$OUT/restore.json"
cmp restore.json "$OUT/restore.json"
python -I -B check_zero.py "$OUT/r25/modules" "$KIT" ../.. --previous > "$OUT/old-clues.json"
python -I -B check_zero.py "$OUT/r26/modules" "$KIT" ../.. > "$OUT/new-clues.json"
cmp old-clues.json "$OUT/old-clues.json"
cmp new-clues.json "$OUT/new-clues.json"
for role in r25 r26
do
    python -I -B render.py "$OUT/$role/modules" 8200416519 > "$OUT/$role-digits.json"
    cmp "$role-digits.json" "$OUT/$role-digits.json"
done
python -I -B fields.py verify . "$R25" "$R26" ../.. "$KIT" "$SOURCE" "$R19" "$R24" ../tour/registration.json .
python -I -B readings.py ../.. . "$OUT/r26/modules" "$KIT" > "$OUT/readings.json"
cmp readings.json "$OUT/readings.json"
)
```

For just the two changed games, append `--sets transfer meaning` to the `fields.py` command. The verifier checks the registered archives, all requests, decisions, receipts, scores and original live timings. It allows the local replay times to vary.
