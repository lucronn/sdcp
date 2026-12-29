# Twenty-seven space bars

I built a game agent that could spot 27 space bars in a picture with none. It also thought it needed to win a game before it could start.

[Watch the slow replay](../../../media/practice-demos/board-openings/twenty-seven-space-bars.mp4) · [Registered test](https://github.com/lucronn/sdcp/issues/399#issuecomment-8202374555) · [Results](summary.json)

| Local practice | Revision 26 | Revision 27 |
|---|---:|---:|
| [Kiln Four](games/followup/columns/result.json) | [0 placements](photos/columns-earlier.jpg) | [6 placements and a win](photos/columns-last.jpg) |
| [Sonar Shelf](games/crossed/field/result.json) | [0 reveals](photos/field-earlier.jpg) | [1 safe reveal](photos/field-point.jpg) |
| Familiar games with at least one point | 112 of 114 | 114 of 114 |
| At the eight-point limit | 74 | 74 |
| Points | 738 of 912 | 745 of 912 |

The last two games at zero were the only ones where the player changed a move. The remaining 112 repeated every action. I used the same 30-second local practice games for both players. The first-attempt test on unfamiliar games is still open. [Test plan](../tour/registration.json) · [Issue 399](https://github.com/lucronn/sdcp/issues/399)

## Kiln Four

The first screen said “Press Enter to start.” A rule about what happens **after a win or draw** blocked the first key. Revision 26 sat there for the full round. I separated the first command from the rule about starting another board.

To check what would happen after Enter, I showed both players a saved opening from an older run. The earlier caption reader joined bright arcs on neighboring slots into 27 possible Space labels. The grid reader also picked up a strip above the board and missed the bottom row. The new caption reader checks for empty rims repeated across rows and columns before joining letters. The grid reader checks the centers of all 42 slots against the edges. [Earlier readings](previous.json) · [Updated readings](current.json) · [Code](openings.patch)

![A yellow line of four and the victory banner across the middle of the board.](photos/columns-last.jpg)

I first filtered false captions after joining the letter shapes. That version took 278.52, 210.43 and 167.51 ms to choose the first drop on three local replays. Filtering the repeated rims before joining them took 87.33, 92.29 and 96.86 ms during development. Those are individual local timings. The live run below includes communication with the practice server.

The first click went to the middle column at **0.60 seconds**. The reply took **56.4 ms**. The disc landed at **1.10 seconds**. After six moves the game displayed “Four in a row! You win” at **6.50 seconds**.

The banner covered two discs in the center column. SDCP had confirmed ten discs before its last move. It could now see nine of the eleven. The game opened a fresh board after eight seconds. The tracker still had the old position at the end of the round. [Opening](photos/columns-opening.jpg) · [First point](photos/columns-point.jpg) · [Last frame](photos/columns-end.jpg) · [Recorded checks](readings.json)

## Sonar Shelf

![The sonar dial is on the left. The entire covered grid is on the right.](photos/field-opening.jpg)

Enter worked. A moving radar on the left kept the earlier player waiting. Across eight frames **3,695 pixels changed** and all **128,000 pixels on the board** stayed put.

SDCP checks that the key was accepted and released, the prompt disappeared and the board changed from its preview. It compares the covered grid and the old key area across two consecutive four-frame observations. A moving patch has to stay small and clear of both. The test also checks what happens if one frame, a receipt or a real key label contradicts the others. [Checks](controls.json) · [Source](checks.py)

The first click went out at **0.80 seconds** and took **28.7 ms**. The first point appeared at **1.15 seconds**. The remaining 66 safe squares stayed covered. I tried the corner digit alone and the reader got it right. The full tile failed an earlier check for contrast with its border. The four edges measured 11, 11, 12 and 10. The minimum was 13. [Last frame](photos/field-end.jpg) · [Pixel and delivery checks](readings.py)

## Can it handle a different board?

I fixed the players and generator before using the [issue comment number](https://github.com/lucronn/sdcp/issues/399#issuecomment-8202374555) as the random seed. I used eight separate layouts during development. The new test uses familiar instructions and pictures of the keys with freshly drawn boards. It varies position, spacing, contrast, JPEG quality, the results that open another round and the position and speed of the dial.

| First move on a new layout | Revision 26 | Revision 27 | Target for 27 |
|---|---:|---:|---:|
| Click inside a bottom slot | 5/24 | 24/24 | At least 18 |
| Click inside the safe first tile | 0/24 | 24/24 | At least 18 |
| Premature moves | 0/144 | 0/144 | 0 |

I counted a correct opening only when the entire sequence matched, including Enter and the wait for a playable board. Every layout also had three reasons to hold back. The column tests had a wait instruction, a falling piece or a visible start key. The minefield tests had a change on the grid, a failed key press or a persistent key label. These cases measure the first move. [Registration](registration.json) · [Drawings](variants.py) · [All earlier replies](r26-variants.json) · [All new replies](r27-variants.json)

## Timing and repeatability

I regraded all 114 recordings and replayed **16,986 decisions per player**. I reused a recording only when every request and action matched. The first difference triggered a full new game from frame zero. Both new runs replayed exactly. The launch key took effect on frame six in both new games. The older opening probes showed frame five. I checked each receipt against its own request and the next observation. The judge counts an accepted move with a visible outcome, up to eight per game. The targets were four placements, one safe reveal, zero losses and all credited live replies under 200 ms. [Comparison code](compare.py) · [All game results](games)

The slowest live reply across the credited recordings took **126.677 ms**. The maxima in the new games were 56.422 ms and 53.958 ms. In local replay, 11 replies per player took at least 200 ms. The slowest took 3,238.508 ms. Playback checks the decisions against the camera in the original recording and measures a separate clock.

The Mac needed **eight attempts** to run all four starter games without a missed turn. The eighth matched all 596 actions and pictures in one run. I used the system temporary directory, macOS application scheduling and latency and throughput tier zero for that run. The same player missed a turn on attempt six when a request took 150.785 ms against a 150 ms handoff window. Its decision thread used 3.385 ms of CPU. I kept the earlier timing failures in the report. [Attempts](timing.json) · [Successful run](stock-comparison.json)

The first two history runs matched every action with 21 and 29 late replies. The third matched all 6,109 decisions with a maximum of 56.620 ms. The separate 96-case check took four attempts to stay below 200 ms throughout. The same 78 traces matched each time. [History](history.json) · [96 cases](audit.json)

Two clean builds matched. I checked all 34 modules on clean and stale installs. The upload measured 714,352 bytes. All 1,112 installed tests, 230 regressions and 707 focused checks passed. All 447 puzzle decisions matched. [Build](build.json) · [Restore check](restore.json) · [Upload](serialization.json) · [Installed tests](tests.json) · [Regression checks](regressions.json) · [Puzzle moves](retention.json)

## Reproduce the comparison

Use Python 3.12, Git and the [same offline practice environment](../README.md#rebuild-and-replay). The summary check uses the published reports. Run it from this directory.

```sh
python -I -B verify.py | cmp summary.json -
```

For the full replay, set `RUNS` to the original runs directory, `PARENT` to the #397 notebook and `OUT` to a new directory. The first three players check the source recordings. Revisions 26 and 27 make the comparison. The scripts restore one camera at a time.

```sh
(
set -e
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
mkdir -p "${OUT:?Choose a new OUT directory}"
python -I -B ../caption/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$OUT/r19"
python -I -B ../contrast-checks/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$OUT/r24"
python -I -B ../jump-label/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$OUT/r25"
python -I -B ../printed-zero/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$OUT/r26"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$OUT/r27"
R19="$OUT/r19/sdcp-contest.ipynb"
R24="$OUT/r24/sdcp-contest.ipynb"
R25="$OUT/r25/sdcp-contest.ipynb"
R26="$OUT/r26/sdcp-contest.ipynb"
R27="$OUT/r27/sdcp-contest.ipynb"
cmp build.json "$OUT/r27/build.json"
python -I -B restore.py ../.. "$SOURCE" "$OUT/r27" "$R26" > "$OUT/restore.json"
cmp restore.json "$OUT/restore.json"
python -I -B probe.py "$OUT/r26/modules" "$KIT" ../.. --previous > "$OUT/previous.json"
python -I -B probe.py "$OUT/r27/modules" "$KIT" ../.. > "$OUT/current.json"
python -I -B checks.py "$OUT/r27/modules" "$KIT" ../.. > "$OUT/controls.json"
for name in previous current controls
do
    cmp "$name.json" "$OUT/$name.json"
done
for role in r26 r27
do
    python -I -B variants.py "$OUT/$role/modules" "$KIT" ../.. 8202374555 > "$OUT/$role-variants.json"
    cmp "$role-variants.json" "$OUT/$role-variants.json"
done
python -I -B compare.py verify . "$R25" "$R26" "$R27" ../.. "$KIT" "$SOURCE" "$R19" "$R24" ../tour/registration.json .
python -I -B readings.py ../.. . "$OUT/r27/modules" "$KIT" --save "$OUT/photos" > "$OUT/readings.json"
cmp readings.json "$OUT/readings.json"
)
```

For just the two groups with changed games, append `--sets followup crossed` to the `compare.py` command. The replay verifies each request, response, receipt, result, recorded latency and picture. Local replay times can vary. The archives store only pictures missing from earlier games. [Kiln Four](games/followup/columns/r27.tar.xz) · [Sonar Shelf](games/crossed/field/r27.tar.xz)
