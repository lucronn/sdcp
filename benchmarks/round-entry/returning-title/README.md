# Press start again

Revision 44 played nine rounds of DMISSILE in ten minutes and raised its best from **19 to 48**. It started two extra rounds in each of the shorter games. Neither scored any extra points. [Watch the slowed comparison](../../../media/practice-demos/returning-title/press-start-again.mp4) · [Check the live results](live.json)

| Original practice case | First new tap | Starts before → after | Best before → after | Camera |
| --- | ---: | ---: | ---: | --- |
| DMISSILE · 10 min | 67.0 s | 1 → 9 | 19 → 48 | [Full recording](episodes/dmissile.tar.xz) |
| BWALLS · 1 min | 19.4 s | 1 → 3 | 1 → 1 | [Full recording](episodes/bwalls.tar.xz) |
| LIFTUP · 1 min | 31.2 s | 1 → 3 | 0 → 0 | [Full recording](episodes/liftup.tar.xz) |

I kept the seed, controls, objective and duration of each earlier run. The names are for the reader. The player received the camera, timing, brief and control state. These are raw points from three familiar local practice games. Kaggle computes its own normalized scores on separate competition runs.

The earlier DMISSILE footage comes from revision 42. [Revision 43 reproduced all 2,999 replies](../sampled-history/duration.json). The two earlier short recordings come from [revision 39](../first-round/episodes/summary.json). Revision 43 reproduced their openings through both returned titles. Revision 44 matched the first 334, 96 and 155 replies respectively. After that boundary I measured each player on its own live pictures.

## The first different move

The game showed the title at 65.35 seconds. The controls appeared at 66.85. The player had four complete matching frames at 67.0. It requested a 100 ms Space tap, delivered at 67.2. The game reset the score. A target appeared and the player requested its next press at 70.2. The earlier recording showed the same title for the final 8 minutes and 53 seconds.

## What the nine rounds show

| Round | Requested start | Time between presses in the plan | Hold | Best in this round |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 0.2 s | 0.4 s | 0.1 s | 19 |
| 2 | 67.0 s | 0.6 s | 0.1 s | 5 |
| 3 | 135.6 s | 1.6 s | 1.1 s | 18 |
| 4 | 201.8 s | 1.2 s | 0.1 s | 12 |
| 5 | 270.8 s | 0.4 s | 0.1 s | 11 |
| 6 | 345.0 s | 2.0 s | 1.8 s | 37 |
| 7 | 414.2 s | 0.8 s | 0.5 s | **48** |
| 8 | 484.0 s | 1.6 s | 0.1 s | 13 |
| 9 | 558.0 s | 1.0 s | 0.4 s | 6 |

The scorer requires two consecutive pictures. The round table uses the current score after a confirmed zero, excluding the persistent high score. Play still needs motion and a released key. Round nine was in progress when the clock ran out. [Round-by-round evidence](rounds.json)

The sixth round went from 1 to 37 in 3.6 seconds. In round seven, a half-second hold was part of the sequence that reached 48. The game layouts changed between rounds. The same 0.4-second rhythm earned 19 in round one and 11 in round five.

The player tried different rhythms but retained **0 of 8** completed DMISSILE results. The timing learner drops a result if it has yet to see two changes within 0.6 seconds of the next start. The board appeared quickly, then the next target took 2.7 to 6.5 seconds to appear after the key went down. The player kept trying rhythms in order. On BWALLS and LIFTUP it retained both completed results in each game.

## Delivery and replay

All 12 restarts led to a delivered gameplay press. The DMISSILE player requested its final press at 599.6 seconds. The game applied it at 599.8. Its longest sequence of skips dropped from 549.4 to 18.2 seconds. A skip can leave an existing hold running.

| Game | Delivered pictures | Next-turn receipts | Fresh server matches | Slowest relay |
| --- | ---: | ---: | ---: | ---: |
| DMISSILE | 11,996 | 2,998 | 2,999 | 35.196 ms |
| BWALLS | 1,196 | 298 | 299 | 19.963 ms |
| LIFTUP | 1,196 | 298 | 299 | 25.491 ms |

The decision interval was 200 ms. The final reply in each game has no following receipt. The last DMISSILE and LIFTUP holds were still down at their final observations. The current score was unreadable in eight DMISSILE frames and two frames in each short game. Every reported best had two adjacent readings.

All 3,597 replies matched a second time with a single player across the three recordings. Its score and timing history reset as the elapsed game clock went back to the opening.

## How the player recognizes a restart

The player already has a launch key. To reuse it, the brief must explicitly allow another game. The new check covers a short set of English score objectives and one-button play. It stores a 160 × 80 grayscale crop from the opening, leaving out the top fifth where the score changes. It requires at least two separated blocks of marks.

At least three quarters of those marks must change during play. After a delivered gameplay press and a second of stillness, the player watches for the complete opening. It checks four identical current JPEGs and compares the lower part to the stored opening. A match lets it request a single tap. A new receipt and motion have to follow. Static counting puzzles use their separate policy. An animated opening or a layout that changes between lives can miss this check. [Player patch](returning-title.patch)

My [first build](https://github.com/lucronn/sdcp/issues/399#issuecomment-8220920897) inherited two ways to press by mistake. I returned the title before a full second of stillness, then tried returning it after a frozen board with zero gameplay moves. Both looked like movement worth shooting at. I stopped the run and [froze a corrected build](https://github.com/lucronn/sdcp/issues/399#issuecomment-8220958863). The player now checks for the opening before it makes a gameplay move.

The corrected version passed all 19 edited cases. Shifting the title changed the time of the tap. Three matching frames out of four made it wait. A rejected start and a start with no visible response both stopped further attempts. COUNT kept all 299 of its recorded decisions. [Test code](test_title.py) · [Revision 43](parent-title.json) · [Revision 44](title.json)

One player matched fresh instances on all 9,568 fixed requests across 31 resets. Thirty of the 32 archived practice minutes kept their earlier reply hashes. The other two changed at the first complete returned title. I used the later fixed requests to check reset behavior only. The 317 double-delay comparisons matched across 93,663 decisions within their valid prefixes. Six additional reports matched, including the sampled-history checks. [Replay comparisons](parity.json) · [Rerun them](parity.py)

## Repeat the checks

Follow the [revision 43 rebuild](../sampled-history/README.md#rebuild-the-notebook) through the comparison of `instructions-candidate.json`. Keep that shell open with the offline kit, cache, support, source, Python 3.12 environment and benchmark tree.

```sh
cd "$BENCH/round-entry/returning-title"
R44="$OUT/r44/release"
BOOK44="$R44/sdcp-contest.ipynb"
PIN44=c0eba70f69e8e5c5ec85eb878c41c87b59e89444ae79cbfb94b5aa3c27860782
"$PY" -I -B qualify.py "$BOOK43" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" returning-title.patch "$OUT/r44" "$OUT/checks44"
cmp build.json "$R44/build.json"
cmp imports.json "$R44/imports.json"
cmp "$BOOK44" "$OUT/r44/copy/sdcp-contest.ipynb"
cmp "$BOOK44" "$OUT/checks44/normal.ipynb"
cmp checks/instructions-candidate.json "$OUT/checks44/instructions-candidate.json"
"$PY" -I -B test_title.py "$BENCH" "$KIT" "$R43" "$PIN43" > "$OUT/prior-title.json"
"$PY" -I -B test_title.py "$BENCH" "$KIT" "$R44" "$PIN44" > "$OUT/title.json"
cmp parent-title.json "$OUT/prior-title.json"
cmp title.json "$OUT/title.json"
"$PY" -I -B parity.py "$BENCH" "$KIT" "$R44" "$PIN44" > "$OUT/parity44.json"
cmp parity.json "$OUT/parity44.json"
```

All 25 qualification commands passed. The three rebuilds produced the same 764,445 bytes. Each install restored 34 modules. The checks covered 1,112 installed tests, 230 regressions, 13 restart checks, 77 road tests and the earlier instruction comparisons. [Qualification](checks/qualification.json) · [Commands](checks/commands.jsonl)

## Restore the recordings

```sh
"$PY" -I -B live.py check "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK44" "$PIN44" episodes
"$PY" -I -B rounds.py "$BENCH" "$KIT" "$CACHE" "$R44" episodes > "$OUT/rounds44.json"
cmp rounds.json "$OUT/rounds44.json"
"$PY" -I -B film.py "$OUT/press-start-again.mp4" > "$OUT/film44.json"
```

The video uses the archived JPEGs, the recorded keyboard programs and the fonts from the tracker. Encoding can vary with FFmpeg. The [edit list](film.json) gives source frames, playback speed and the hashes of the original pictures.

## Repeat the live games

Choose an empty output location. The clock and relay times depend on the machine.

```sh
NEW="$OUT/replay44/episodes"
for game in dmissile bwalls liftup
do
    "$PY" -I -B capture.py "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK44" "$NEW" "$game"
done
"$PY" -I -B live.py pack "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK44" "$PIN44" "$NEW"
"$PY" -I -B live.py check "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK44" "$PIN44" "$NEW"
```

The [recorder](capture.py) reads the earlier registrations. The [auditor](live.py) restores the earlier and new cameras, checks their actions, programs, timing and scores, then replays each new game through a fresh notebook server. The [three-game replay](rounds.py) uses one persistent player in DMISSILE, BWALLS and LIFTUP order.
