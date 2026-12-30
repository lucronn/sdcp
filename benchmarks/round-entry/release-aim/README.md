# Hold to aim

**Revision 44 stays the candidate.** Revision 45 won seven of ten practice pairs. It won all five angle comparisons and two of five distance comparisons. I set a maximum of two losses before testing. Three losses were enough to keep the experiment out. [Watch the slowed comparison](../../../media/practice-demos/release-aim/hold-to-aim.mp4) · [Full results](episodes/summary.json)

| Extra delay on first shot | MORTAR 44 → 45 | THROWM 44 → 45 |
| --- | ---: | ---: |
| Ordinary play | [14 → 22](episodes/mortar/0/capture.json) | [31 → 41](episodes/throwm/0/capture.json) |
| 250 ms | [19 → 18](episodes/mortar/250/capture.json) | [28 → 40](episodes/throwm/250/capture.json) |
| 450 ms | [10 → 18](episodes/mortar/450/capture.json) | [31 → 39](episodes/throwm/450/capture.json) |
| 650 ms | [19 → 18](episodes/mortar/650/capture.json) | [28 → 34](episodes/throwm/650/capture.json) |
| 850 ms | [22 → 17](episodes/mortar/850/capture.json) | [31 → 34](episodes/throwm/850/capture.json) |

The table shows raw points confirmed on adjacent frames in the same game. In THROWM the new player earned its first points within 4.7 seconds in all five runs. The old one took 19.15 seconds each time. In MORTAR the new player first scored between 43.55 and 45.7 seconds. The old one scored between 26.35 and 30.8 seconds. That left the new player about a quarter of the minute to improve its score.

I checked 23,872 pictures and 5,920 delivery receipts. The last decision of each game has no following observation. All 5,940 actions matched on fresh notebook servers, with zero invalid attempts or input errors. The longest measured relay for revision 45 was 59.54 ms before the organizer added test delays. [Recorder](capture.py) · [Independent checks](live.py)

## Ten minutes per game

The short test left a question open. Would the wider shot make up for that slow start if the player had the full ten minutes? I repeated the ordinary condition once per player per game, using the same two layouts. The first 299 actions and 1,196 pictures matched the corresponding one-minute recording in every run.

| Best by elapsed time | MORTAR 44 → 45 | THROWM 44 → 45 |
| --- | ---: | ---: |
| 1 minute | 14 → 22 | 31 → 41 |
| 2 minutes | 17 → 79 | 31 → 112 |
| 5 minutes | 18 → 208 | 122 → 456 |
| 10 minutes | [230](ten-minutes/mortar/parent.json) → [595](ten-minutes/mortar/candidate.json) | [134](ten-minutes/throwm/parent.json) → [456](ten-minutes/throwm/candidate.json) |

Revision 45 reached its MORTAR best with under two seconds left. In THROWM the best appeared in the high-score field at 268.75 seconds, just as the current score went back to zero. The next five minutes produced no new best. The ten-minute runs used ordinary timing only. The short test still has three losses under delay.

![Four scoreboards at the second matching frame. MORTAR scored 230 and 595. THROWM scored 134 and 456.](ten-minutes/scorecards.png)

Fresh servers reproduced all 11,996 decisions. The [verification record](ten-minutes/verified.json) gives the minute-by-minute peaks and the two original JPEG hashes behind each score. The images sit beside the two reports for each game. The four raw camera streams are local. These are points from two familiar practice games.

## What the camera changed

The controls say how to shoot and leave out the duration. In both games the old player issued 148 presses in one minute. Every one lasted 100 ms, including the start. The new player waits for four frames after a verified release. At the first different decision, one second into either game, the old player asked for another tap. The new one waited for the end of that measurement. Their first 24 pictures matched. [MORTAR camera check](episodes/mortar/0/capture.json) · [THROWM camera check](episodes/throwm/0/capture.json)

**THROWM** taught the player five directions. A 100 ms tap sent a shot left and down. At 400 ms it moved level, and at 600 ms it went up. At 12.2 seconds the player chose 750 ms to reach a target high on the left. One second later the shooter had moved up and the target had come down. The player switched to 600 ms. It used the measured directions for 48 presses, tried five durations and fell back to its earlier timing 42 times. [Every decision and measured direction](choices.json)

**MORTAR** produced shots 6, 8, 12 and 18 pixels wide on the 320-pixel view. The player used the widest observed shot for 44 presses after seven probes. It took 45.5 seconds to earn its first points. The new player measures width, so it can miss a better opportunity to fire sooner. [Read the code](release-aim.patch)

## How I checked the result

I used two familiar practice games and their [original instructions, seeds and viewport](../paired-controls/transfer/registration.json). I [froze both notebooks and the judging rules](https://github.com/lucronn/sdcp/issues/399#issuecomment-8221822856) after a development pilot. The games run at 20 frames per second. Each gets 60 seconds per player per condition. The relay delayed the first gameplay press once at frame 12. Its delivery moved from frame 16 to 20, 24, 28 or 32. Every subsequent reply used normal timing. These four extra runs per game measure timing sensitivity on the same layout.

The player uses the written scoring objective, one declared key, a hold that explicitly adjusts angle or range, and release to fire. It compares colored objects on successive JPEGs against the view at release. It checks how far a new object moved and how wide it was. For angle it compares measured directions with visible objects, favoring a close pass and a shorter hold. It ignores a shot when several objects fit or the camera skips a required frame. With an active key it sends `skip` so that the existing hold finishes.

In my first pilot the scores were 22 and 41. I could also put an extra block of color above a shot and trick that build into counting an existing projectile again. The final build treats an overloaded frame as unreadable and keeps the old rhythm when there is no usable direction. [Check all 37 cases](aim.json) · [Parent checks](parent-aim.json) · [Recreate the tests](test_aim.py)

One player matched a fresh instance on **9,568 decisions** across 32 earlier practice recordings. Thirty complete reply histories matched revision 44. Both shooting games first changed at frame 20. I used later pictures on those two recordings only to test reset behavior. All 315 reachable paired delays and 74 single delays matched. Two paired delays and 14 single delays fell beyond the changed input. [Replay audit](parity.json)

## Kaggle sample compatibility

One instance ran OFF_LINE, Blarglike, Cavebots and Asteroid Capitalist for 30 seconds each. Its **596 actions and 596 decision images** matched a previously scored notebook. There were zero input timeouts. The four sample control descriptions use other mechanics. Kaggle evaluates the full agent separately over 32 ten-minute games. [Sample comparison](sample.json) · [Previous notebook and archive](../../unfamiliar-game-coverage/README.md)

## Rebuild the player

Follow the [revision 44 rebuild](../returning-title/README.md#repeat-the-checks) through its instruction comparison. Keep the same shell, Python 3.12 environment, licenses, practice kit, source archive, support files and cache. Use a fresh output path for each new build.

```sh
cd "$BENCH/round-entry/release-aim"
R45="$OUT/r45/release"
BOOK45="$R45/sdcp-contest.ipynb"
PIN45=16800793c2210e11daf19b7857d4f5cd78bc26c71d680c99537fce223f3c1367
"$PY" -I -B qualify.py "$BOOK44" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" release-aim.patch "$OUT/r45" "$OUT/checks45"
cmp build.json "$R45/build.json"
cmp imports.json "$R45/imports.json"
cmp "$BOOK45" "$OUT/r45/copy/sdcp-contest.ipynb"
cmp "$BOOK45" "$OUT/checks45/normal.ipynb"
cmp checks/instructions-candidate.json "$OUT/checks45/instructions-candidate.json"
"$PY" -I -B test_aim.py "$BENCH" "$KIT" "$R44" "$PIN44" > "$OUT/parent-aim.json"
"$PY" -I -B test_aim.py "$BENCH" "$KIT" "$R45" "$PIN45" > "$OUT/aim.json"
cmp parent-aim.json "$OUT/parent-aim.json"
cmp aim.json "$OUT/aim.json"
"$PY" -I -B parity.py "$BENCH" "$KIT" "$R45" "$PIN45" > "$OUT/parity45.json"
cmp parity.json "$OUT/parity45.json"
```

The two patch builds and the normal builder produced the same 766,553 bytes. The 25 checks include 1,112 installed tests, 230 regressions, 13 restart checks and 77 road tests. Only the player module changed among the 34 installed modules. [Qualification](checks/qualification.json) · [Commands](checks/commands.jsonl)

## Replay the panel

The recorder and judge reuse the [licensed one-key practice kit](../one-key/README.md). The following commands use Bash. The first command after the array definition unpacks the saved cameras and runs fresh notebook servers. The second uses one player across all ten new recordings. It matched 2,970 decisions through nine clock resets. [Decision audit](choices.py)

```bash
common=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK44" "$BOOK45" "$PIN45")
"$PY" -I -B live.py check "${common[@]}" episodes
"$PY" -I -B choices.py "$BENCH" "$KIT" "$R45" episodes > "$OUT/choices.json"
cmp choices.json "$OUT/choices.json"
"$PY" -I -B film.py "$OUT/hold-to-aim.mp4" > "$OUT/film45.json"
```

The [video](../../../media/practice-demos/release-aim/hold-to-aim.mp4) uses the normal-speed runs as source material. The [edit list](film.json) records source hashes, game frames and playback speed. FFmpeg output can vary across builds. The lines on the paused images illustrate directions measured by the player. The live camera provides the original pixels.

## Repeat the live comparison

Use a fresh destination for the ten pairs. The recorder runs each arm in a separate process and alternates which player goes first. Within one output directory it keeps the first valid capture per arm and records failed attempts. Timings depend on the computer running the browser.

```bash
fresh="$OUT/paired45"
for game in mortar throwm
do
    for delay in 0 250 450 650 850
    do
        order=(parent candidate)
        case "$game-$delay" in
            mortar-250|mortar-650|throwm-0|throwm-450|throwm-850) order=(candidate parent) ;;
        esac
        for role in "${order[@]}"
        do
            "$PY" -I -B capture.py "${common[@]}" "$fresh" "$game" "$delay" "$role" || exit 1
        done
    done
done
"$PY" -I -B live.py pack "${common[@]}" "$fresh"
"$PY" -I -B live.py check "${common[@]}" "$fresh"
```

## Repeat the ten-minute follow-up

Use the same builds and paths as the one-minute panel. The [long-run script](duration.py) plays each notebook, checks the camera against the ordinary opening, reads the score and repeats every request through a new server. The check mode reuses the capture you made locally. Each of the four reports records the score history, relay times and hashes of the requests and replies.

```bash
for game in mortar throwm
do
    for role in parent candidate
    do
        "$PY" -I -B duration.py play "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK44" "$BOOK45" \
            "$OUT/long45" "$game" "$role" || exit 1
        "$PY" -I -B duration.py check "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK44" "$BOOK45" \
            "$OUT/long45" "$game" "$role" || exit 1
    done
done
```

## Repeat the Kaggle samples

Use the [returned control archive](https://github.com/lucronn/sdcp/releases/download/bar-redraw/mac-bar-returned.zip) as `RETURNED`. The [existing verifier](../../unfamiliar-game-coverage/verify_stock.py) checks its hash and reads the current build manifest. The browser version and platform can affect picture comparisons.

```sh
"$PY" -B "$SOURCE/practice_notebook.py" "$BOOK45" "$OUT/starters45" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$OUT/starters45" "$R45" "$OUT/sample45.json"
```
