# Playing past the start screen

The player already knew how to drag an object and where to aim at a moving target. Adding “Press Space to start” stopped it from doing either. The code that handled the menu kept control after the menu was gone.

[Watch the 30-second comparison](../../media/practice-demos/pointer-openings/after-start.mp4) · [Results](results.json) · [Issue 361](https://github.com/lucronn/sdcp/issues/361)

| Local browser game | Start | Previous | Revised |
| --- | --- | ---: | ---: |
| [Place the red ball on the blue square](drop.json) | Space | 0/8 | 8/8 |
| [Hit moving red targets](aim.json) | Pictured play button | 0/14 | 14/14 |

Both players started each game. The previous one waited through the remaining 148 decisions. The new player first acted on frame 12, four frames after the organizer applied the start. I counted a hit only after the correct light came on. For a drop I also checked the hold, path, release, and two pictures of the ball in place.

The two original fixtures run in a headless browser through the offline organizer. Each pair used the same briefing, starting picture, browser, 640 × 400 viewport, seed and 30-second clock. All four runs delivered 149 decisions and 596 pictures with zero interrupted gestures, rejected actions or missing receipts. The film shows both recordings at twice speed, including the pauses. These are local outcomes. The competition score comes from the separate ranked entry.

## What changed

The [player patch](opening.patch) recognizes one complete start instruction. It waits for a successful action receipt and a visible change in the playfield, then sends the remaining controls to the existing pointer planners. It checks the original title again on restart. It leaves a running gesture alone. Ambiguous instructions, an unconfirmed start or stale pictures keep the player waiting.

I pinned the revised notebook before drawing seed `252661220261563`. The two players then saw the same 104 new JPEG layouts. The previous player scored zero. The revision placed **56/56** objects and hit **48/48** targets. The test covered eight colors, three viewport sizes for aiming and 56 drag layouts with independently chosen dimensions, Space, Enter and a pictured play button with up to one second of extra delay. It checked 424 decisions with active input. All waited. [Detailed trials](handoff.json)

The player also passed 1,112 installed tests and 21 focused checks, matched the 334 movement cases, 144 previous targets, 232 previous drops and 1,189 recorded merge replies. The four starter games matched all 596 actions and pictures. The private CPU save returned all 34 source cells and seven compiled helpers. [Starter games](stock.json) · [Private run receipt](hosted.json)

## Reproducing the comparison

Use the [issue 360 build](../merge-timing/README.md) as `$PARENT` and a new output directory `$OUT`. The build takes the bar-redraw practice source in `$SOURCE`. The browser runs use its offline API 1.3 kit in `$KIT` and the local organizer run tree in `$RUNS`. From this folder, use Python 3.12.11 with Pillow 13 for practice. The layout test used Python 3.14 with Pillow 12. The private camera files stay with the original runs. The published comparisons contain the picture hashes, receipts and event frames.

```sh
python -B build_opening.py "$PARENT/sdcp-contest.ipynb" "$SOURCE" "$OUT/trial"
python3 -B transfer.py "$PARENT" "$OUT/trial" "$KIT" .. "$OUT/handoff.json" --seed 252661220261563
for game in drop aim
do
  python -B play_openings.py play "$RUNS" .. "$PARENT/sdcp-contest.ipynb" "$OUT/before/$game" "$game"
  python -B play_openings.py play "$RUNS" .. "$OUT/trial/sdcp-contest.ipynb" "$OUT/after/$game" "$game"
  python -B play_openings.py compare .. "$game" "$OUT/before/$game" "$OUT/after/$game"
done
python3 -B film.py "$OUT" "$OUT/after-start.mp4"
```
