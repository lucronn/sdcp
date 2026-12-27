# Two steps to the stairs

The trial cut repeat moves on November 13 and improved the score by **127** on both Mac and Ubuntu. It tied on two other boards and lost **31** on the fourth. I kept [the current practice notebook](../../ring-stacking/brief/selection.json). The trial needed a gain on a fresh board and no loss in any of the four matched Ubuntu games. [Rules set before play](protocol.md)

[Watch both recordings side by side](../../../media/practice-demos/maze-nearby-exit/short-way-down.mp4) · [Measured scores and landings](results.json) · [Camera frames in the film](film.json) · [Issue 315](https://github.com/lucronn/sdcp/issues/315)

## What changed

My player spent three moves crossing the same two empty squares. The stairs were two steps away. Now it checks for that pattern before it goes back again. If each step cost one charge and earned nothing, it checks for a clear path to the exit within three steps. If the charge planner agrees, the player takes one step and looks again. [Decision code](walk.patch) · [Tests](test_nearby_exit.py)

At **115.4 seconds** in the Mac game the two players had the same picture, 35 charge and 22 nutrients. The current player went up. The trial went down. The game showed the new positions at 115.8 seconds. The trial reached floor 16 at **116.2 seconds** with 33 charge. The current player arrived at **118.4 seconds** with 27. Both kept all 22 nutrients. There was another correction on floor 18, so the full score reflects more than the first turn. [November 13 pictures and moves](mac-nov13.json)

The arrows go from the current notebook to the trial. I measured the highest score visible before each cutoff, using the first game for each player. The dates identify practice boards in 2035. The organizer returned 0.0 for each practice row. The scores below come from the counters on the screen.

| Practice board | 200 seconds | 240 seconds | Change | Corrections | First change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nov 13 · Mac | 1,000 → 1,092 | 1,392 → 1,519 | +127 | 2 | 115.4 s |
| Nov 13 · Ubuntu | 1,000 → 1,092 | 1,392 → 1,519 | +127 | 2 | 115.4 s |
| Nov 18 · Ubuntu | 936 → 962 | 1,320 → 1,320 | 0 | 1 | 193.6 s |
| Nov 25 · Ubuntu | 1,269 → 1,269 | 1,612 → 1,612 | 0 | 0 | Same moves |
| Nov 26 · Ubuntu | 875 → 825 | 1,333 → 1,302 | -31 | 1 | 13.6 s |

## Measured outcomes

On November 13, the number of arrows that sent the player back over an empty stretch fell from **22 to 6** on both systems. I counted each return after four alternating landings above 24 charge, with the same exit and nutrient count and no adjacent pickup. A single loop can account for several arrows. The count describes the moves each player made during its own game.

Mac and Ubuntu produced different JPEGs at every single decision on that board. The detected positions, maze layouts, counters and resulting commands matched across **2,398 paired decisions**, including the same gaps in visible counters. Each machine independently reached 29 × 48 = 1,392 with the current notebook and 31 × 49 = 1,519 with the trial. [Cross-platform checks and repeat counts](results.json)

On November 18 the earlier trial went for the stairs 20 steps away. This one kept the original move. Its first change came at 193.6 seconds, three clear steps from the exit. It reached floor 26 **1.8 seconds earlier** with four more units of charge and the same 36 nutrients. The 26-point lead at 200 seconds disappeared. Both reached **1,320** within the full four minutes. [November 18 scorecard](ubuntu-nov18.json)

On November 25 neither player repeated an empty walk. They made the same 1,199 decisions. On November 26, repeat moves fell from **12 to 3**. A correction on the first floor helped the trial reach floor 2 **4.2 seconds sooner** with 10 more charge. By floor 3 it had three nutrients to the current player's four. Both reached floor 31 with 0.2 seconds left. The trial had **42 nutrients**, the current player **43**. At that floor the difference was worth 31 points. [November 25](ubuntu-nov25.json) · [November 26](ubuntu-nov26.json)

## The last 0.60 seconds

The first replay of November 26 failed at frame 4,788 for both players. Both had one step left to the stairs and a budget of 12 frames. The organizer rounds time remaining to two decimal places before it sends the picture. I had reconstructed it by subtracting 239.4 from 240. That produces 0.5999999999999943 in floating point, just short of 12 frames at 20 frames per second. The replay kept its ordinary arrow. Both live players had pressed Up.

I corrected the replay clock to match the organizer. I checked all 1,199 clock values and replayed the same four Ubuntu pairs from the first recorded pictures. The original three passing scorecards matched in full. The last pair reproduced both Up commands and the pictures showing both arrivals on floor 31 at 239.8 seconds. [First records and errors](first.json) · [Clock correction](https://github.com/lucronn/sdcp/commit/fc3243bc6a69864a8aebcf77dc72e5007b931b1a) · [Replay of the original cameras](https://github.com/lucronn/sdcp/actions/runs/52092195819)

All **11,990 replies** matched the ten original games. Each game had 1,199 replies and 1,198 confirmations in the following pictures. The six corrections across the five pairs all produced the expected landings. [Check the moves](check.py) · [Original game archives](archives.json)

## How I checked each move

I used the four-minute peak shown by the game. Each replay reads the JPEGs, verifies their hashes, recomputes the score from the floor and nutrient counters, and feeds the same pictures, clock and action receipts back into the installed player. I checked the first changed command against the common picture and all later interventions against their own landings. The independent path check searches the recorded grid up to three steps and treats flowers as blocked. [Scorer](../repeated-walk/score.py) · [Path and receipt checks](check.py) · [Comparison rules](protocol.md)

The [first Ubuntu setup](https://github.com/lucronn/sdcp/actions/runs/52089047954) stopped before play. Its installer expected exactly six compiled libraries. The selected and trial notebooks both declare seven. I corrected the installer to compare the result with the declared source list. It compiled six libraries from the earlier maze notebook and seven each from these two. A missing library, a substituted name, a failed compilation result and an empty map each failed the check. [Installer change](https://github.com/lucronn/sdcp/commit/6849fc67dcd00facacbe643caa1ff7d696d1dc0c) · [Four setup records](setup.json) · [First games](https://github.com/lucronn/sdcp/actions/runs/52089403010)

The installed practice package passed **1,040 tests**. I checked the same trial against **19,904 earlier decisions**. All 15,442 racing and companion decisions, 3,338 ring and public starter decisions and 1,124 setup decisions matched the earlier requests and commands. [Trial identities and comparisons](controls.json) · [Trial notebook, source, pictures and receipts](https://github.com/lucronn/sdcp/releases/tag/maze-nearby-exit)

## What the previous cameras tell us

The earlier experiment also had a profitable intervention **13 steps** from the exit on November 19. The new rule passes it up. Replaying all 1,199 decisions from that day's original player produced identical commands. The new player also matched all 1,199 commands from the earlier successful November 13 trial. The check stops comparing at the first different command, because the next picture belongs to the recorded player. [Seven original camera checks](earlier.json) · [Prefix check](earlier.py) · [Earlier results](../repeated-walk/)

## Reproduce

Use Python 3.12, GitHub CLI, Zstandard, the [organizer dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), a C and C++ toolchain and libjpeg. The following commands run from this directory. The first restores a single pair, checks the pinned kit and participant digests and replays both sets of commands. Replace the label with a key from the [archive index](archives.json) to check another pair in a fresh folder. The second makes the video with FFmpeg. The last three commands download the compact game records and check all five scorecards. The eligibility decision is the value of `gameplay_passed` in [results.json](results.json).

```sh
python -B restore.py mac-nov13 assets restored
python -B film.py restored mac-nov13 short-way-down.mp4
gh release download maze-nearby-exit -R lucronn/sdcp -p '*-practice-records.tar.gz' -D receipts
python -B check.py receipts > checked.json
diff -u results.json checked.json
```

To rebuild the practice notebook, run `python -B build.py "$PARENT_ARCHIVE" "$KIT" rebuilt` with `practice-source.tar.gz` from [ring-setup-instructions](https://github.com/lucronn/sdcp/releases/tag/ring-setup-instructions) and the staged organizer kit. The [agent patch](walk.patch) and [boundary tests](test_nearby_exit.py) are the two additions. The [registered study](study.json) sets the order for each date.

To repeat the broader comparisons, use the [ring replay setup](../../ring-stacking/brief/README.md#reproduce-the-checks) with the new trial notebook. Use [instructions.py](instructions.py) for the six instruction games and pass the trial notebook, previous practice reader, kit and folder containing both instruction archives. Use the [racing replay](../../racing-health/visible-bottom/replay_release.py) with its original practice reader.
