# Can SDCP beat a metronome?

I gave my game player one key and timed it against a program that taps every 0.4 seconds. **The timer won four games. SDCP won one.** Both scored zero in FORFOUR.

SDCP got off the title screen in five of six games. Revision 8, my ranked Kaggle notebook #389 and revision 27 each waited through all 1,794 decisions. Revision 28 scored in three games. I used existing, independently written browser games for this test.

[Slow side-by-side replay](../../../media/practice-demos/one-key-timing/sdcp-vs-a-metronome.mp4) · [Declared method](https://github.com/lucronn/sdcp/issues/399#issuecomment-8203532653) · [Draw and order](https://github.com/lucronn/sdcp/issues/399#issuecomment-8203537234) · [Full results](summary.json)

## Six games drawn after I froze the player

| Game | Rev. 8 | #389 | Rev. 27 | One start | Timer | Rev. 28 |
|---|---:|---:|---:|---:|---:|---:|
| [JUMP ON](games/jumpon/result.json) | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 21 | 1 → 2 |
| [ZARTAN](games/zartan/result.json) | 0 → 0 | 0 → 0 | 0 → 0 | 76 → 76 | 72 → 72 | 0 → 0 |
| [FORFOUR](games/forfour/result.json) | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| [DESCENT S](games/descents/result.json) | 0 → 0 | 0 → 0 | 0 → 0 | 43 → 43 | 90 → 90 | 0 → 0 |
| [TEETER](games/teeter/result.json) | 0 → 0 | 0 → 0 | 0 → 0 | 18 → 35 | 13 → 27 | 10 → 31 |
| [FROOOOG](games/froooog/result.json) | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 5 → 5 | 3 → 4 |

Each cell shows the highest confirmed score after 30 seconds and 60 seconds. Each run lasted a minute including retries. The checkpoints end with the last complete observations at 29.8 and 59.8 seconds. Points belong to individual games.

| Revision 28 against | 30 s W / T / L | 60 s W / T / L | Won at 60 s | Lost at 60 s |
|---|---:|---:|---|---|
| Revision 8 | 3 / 3 / 0 | 3 / 3 / 0 | JUMP ON, TEETER, FROOOOG | — |
| Ranked #389 | 3 / 3 / 0 | 3 / 3 / 0 | JUMP ON, TEETER, FROOOOG | — |
| Revision 27 | 3 / 3 / 0 | 3 / 3 / 0 | JUMP ON, TEETER, FROOOOG | — |
| One start | 2 / 1 / 3 | 2 / 1 / 3 | JUMP ON, FROOOOG | ZARTAN, DESCENT S, TEETER |
| Fixed timer | 1 / 1 / 4 | 1 / 1 / 4 | TEETER | JUMP ON, ZARTAN, DESCENT S, FROOOOG |

I set the targets before the draw. Revision 28 beat revision 27 in three games and lost none, meeting the improvement target. It missed the other two targets by one game each. I wanted points in four games and two wins over the timer.

In TEETER the timer led 27–25 with less than four seconds left. A six-point landing put SDCP ahead 31–27. Starting the game and leaving the button alone scored 35.

In FROOOOG, SDCP tried holds of 1.3, 0.4 and 2.2 seconds. The 0.4-second hold kept the screen moving longest, so it tried that again and scored three. With a 0.5-second hold it scored four, then one on the next try. The timer already had five by the halfway mark. [Timing changes](games/froooog/replay.json)

In DESCENT S, holding thrust repeatedly brought the ship up against the score. The current counter was unreadable in 620 of 1,196 pictures. The highest confirmed score for SDCP was zero. The timer scored 90.

### When the score changes faster than the check

In ZARTAN, two pictures at 2.00 s and 2.05 s both show 72 for the timer. Its last three show 2,749, 2,751 and 2,754. I kept the declared two-picture rule. It credits 72 and makes a single start at 76 look better than the timer. Revision 28 stayed at zero throughout.

TEETER has a different edge case. Picture 596, the last one available for the 30-second comparison, shows SDCP at 14. Picture 597 confirms it, just beyond the cutoff. That puts SDCP behind 10–13 under the registered rule and ahead 14–13 if a single reading counts. At one minute both methods give the same wins, ties and losses for revision 28. [Counter samples and frame digests](peaks.json) · [Reader](counter.py) · [Extract the images](peaks.py)

## Two games used during development

In TAPPUMP, pressing Space every 0.4 seconds sent the player through the ceiling. Waiting too long sent it through the floor. Both routes paid the same.

I gave SDCP a way to compare jumps. It follows one moving patch, measures the change in vertical speed after an accepted tap and compares it with a fall. The next press reaches the game four frames later. The player allows for that delay. In UP SHOT it compares the positions of the runner and approaching objects in the first and last pictures in a packet. It can wait for a shot to line up.

| Development game, 30 seconds | Revision 27 | Start once | Tap every 0.4 s | Revision 28 |
|---|---:|---:|---:|---:|
| [TAPPUMP](calibration/tappump/result.json) | 0 | 0 | 0 | 12 |
| [UP SHOT](calibration/upshot/result.json) | 0 | 0 | 0 | 93 |

I used both games while developing the player. They are two of six games excluded from the draw. The other four were ZONE B, LADDER DROP, REVOLVE A and ZOOM IO. Regular taps scored 28 in REVOLVE A and zero in the other five. Starting once scored zero in all six. Each game has its own points system. [Control recordings](calibration/)

## Reading the replay

The side-by-side views show the same point on the game clock. The strips in the middle show when Space was down in the previous two seconds. The video’s development table counts commands sent, including the last turn. A following receipt is available for every turn except the last. The player runs on the same 20 Hz clock throughout. Playback ranges from half speed to one-eighth speed, with pauses on the decisions. [Replay](../../../media/practice-demos/one-key-timing/sdcp-vs-a-metronome.mp4) · [Measurements for the two development clips](moments.json)

- In TAPPUMP, SDCP sent a tap at 1.20 s. The key went down immediately after the picture at 1.40 s. The center of the tracked patch fell 10 pixels during that interval and one pixel during the next. Those are distances in its 224 × 140 working image. The next tap went out at 1.80 s.
- In UP SHOT, the red square was 48 pixels to the right of the runner at 9.05 s and 32 pixels away at 9.20 s. Projecting the same closing speed forward 0.20 s gave an 11-pixel gap. SDCP asked to hold Space for 1.3 s. At 9.40 s the same square was 16 pixels away. A different square had just entered at the top, 12 pixels off center. These distances use the original 640 × 400 scale. The first 10 points appeared on frames 199 and 200.

## A timing that taught the wrong lesson

In JUMP ON, SDCP learned which timing kept things moving longest. The judge read the score afterwards.

| Time between taps | Visible activity | Best current score | Pictures |
|---|---:|---:|---|
| 1.0 s | 14.65 s | 1 | 301 and 302 |
| 0.4 s | 8.65 s | 1 | 501 and 502 |
| 1.6 s | 10.75 s | 2 | 742 and 743 |
| 1.0 s again | 14.55 s | 1 | 930 and 931 |

The player went back to tapping once a second. It had no way to give the extra point any weight. At 30 seconds SDCP led the timer 1–0. At 60 seconds the timer led 21–2. [Actual presses and retries](games/jumpon/replay.json) · [Counter readings for each timing](peaks.json)

A trial here starts just after a start or retry takes effect and runs through the picture before the next retry takes effect. Visible activity runs only to the last detected change. This additional check reads the current counter after a twice-confirmed zero. A high score can carry over between attempts. The registered comparison uses both counters.

The instruction in ZARTAN read `[Hold] Hold rope`. The player rejected the second verb. All 299 decisions were skips, and all 1,196 pictures were identical. One tap to start earned 76. In FORFOUR, revision 28 sent 46 presses. All six players scored zero. [ZARTAN inputs](games/zartan/replay.json) · [FORFOUR results](games/forfour/result.json)

## How it picks a timing

A single button has to cover starting, acting and trying again. The player checks the four recent JPEGs, the last action receipt, the running program and the held keys. A late or failed receipt breaks the sequence. After movement starts, a second of stillness lets the player try again. Only fresh movement after a delivered retry can carry a result forward. Across attempts the player tries different intervals and favors those with longer visible activity. Motion can continue even when the score stays at zero. The score reader runs separately, after play. [Player changes](timing.patch) · [Tests](test_timing.py)

## The draw

The pool contains 172 existing programs from ABA Games. I pinned the original code and version 1.0.2 of the browser runtime. The filter kept single-button games with the standard view and score counters, leaving 48. After the six development games, 20 tap games and 22 hold games remain. The practice wrapper supplies the common Space binding and retry rule, followed by the author's control legend. The browser runs each game locally with audio and automatic demonstration playback disabled. The player gets the control brief and the organizer's observations. The game name is absent from the SDK metadata. [Original games](https://github.com/abagames/crisp-game-lib-games/tree/cfb39d2f988feb5918eb83697145b5a35adabf58) · [Games license](LICENSE.txt) · [Runtime license](runtime-LICENSE.txt)

Within each group, sort the lowercase hex SHA-256 of the decimal freeze comment ID, a colon and the original directory name, encoded in UTF-8. Take the first three in each group and alternate tap and hold. Start with revision 8, ranked notebook #389, revision 27, one start, regular taps and revision 28. Rotate that order left by one place per game. All six players use the same brief, seed and 60-second clock in each game. A retry of an invalid recording must preserve the failure evidence.

The targets at 60 seconds are four positive scores, at least one improvement with zero losses against revision 27 and at least two wins against regular taps. This external set measures one family of controls. Kaggle assigns the contest scores. [Freeze](freeze.json) · [Selection](panel.py) · [Registration](registry.py)

## Verification

The six players completed 36 separate one-minute runs. I checked 43,056 pictures, 10,728 delivery receipts and 90 pairs of opening sequences. The pictures matched through the point where the first different command could take effect. The slowest live reply took 20.131 ms against a 200 ms limit. Revision 28 peaked at 18.1 ms. Every first recording passed.

I restored all six archives, regraded them and replayed every request against the corresponding notebook. All 10,764 actions matched, including the final turn of every run. The six archives store 11,679 JPEGs, counting each distinct picture once per game, in 40.4 MB. [Original results and archived pictures](games/) · [Replay checks](verify.py) · [Summary](summary.json)

The private Kaggle download also repeated all 16,986 moves from revision 27 on 114 familiar practice games across six mechanics. On that test the first eight verified actions in each game count towards a maximum of 912. The score held at 745. [Replayed recordings](familiar.json) · [Earlier comparison](../board-openings/README.md)

## Notebook checks

Two builds and the installed builder produced the same notebook. The private Kaggle CPU save used 720,304 upload bytes with networking disabled. I checked all 36 returned cells, 34 emitted modules, eight compiled helpers and the placeholder output. The downloaded player repeated 447 puzzle decisions and all 298 decisions from the two development games above. [Build](build.json) · [Checks](qualified.json) · [Hosted result](returned/hosted.json)

## Check a pictured score

The offline runner sends the player four 640 × 400 JPEGs every 0.2 seconds. On the one-minute clock it draws 1,200 frames. The last complete observation ends at 59.8 seconds. I use frame 596 for the 30-second checkpoint and 1,196 for the 60-second checkpoint. The separate referee reads the upper-left current score and upper-right `HI` from these pictures. The generic gateway's placeholder zero carries no information about these games.

The score must start at zero on two consecutive pictures in the first packet. A record needs two consecutive readings of the same whole number from the same counter. The reader matches the entire six-by-six dot pattern for each digit in the renderer's pinned font. It requires a space after the left number or a full `HI` label on the right. It records obstructed current scores as missing and reports higher single-frame readings separately. Each result is a lower bound on the highest visible value.

Use the restored recording folder, the cache of verified game files and a new output folder. The following command copies the two original JPEGs and prints their frame numbers, seconds, counter values and SHA-256 digests.

```sh
python -I -B witness.py "$CACHE" "$RECORDING" 60 "$OUT/proof"
```

For a calibration check use the 30-second development run of REVOLVE A with regular taps. The upper left shows 28 at frames 273 and 274, 13.65 and 13.70 seconds. The right counter still shows zero. The bottom of the image and the floating plus signs do not enter the count. A single start scored zero. The clocks and the first 16 images agree across both controls.

## Rebuild and replay

Use the [original practice environment](../README.md#rebuild-and-replay) with Python 3.12. Set `PARENT` to notebook #397, `RANKED` to notebook #389, `RUNS` to the SDK runs directory and `OUT` to a new absolute directory. Work from this folder. The source fetch checks the pinned file tree, package, bundle and licenses. The remaining commands use local files.

```sh
set -e
mkdir -p "${OUT:?}"
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
CACHE="$OUT/cache"
python -I -B sources.py "$CACHE"
python -I -B ../readout/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$OUT/r8"
python -I -B ../board-openings/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$OUT/r27"
R8="$OUT/r8/sdcp-contest.ipynb"
R27="$OUT/r27/sdcp-contest.ipynb"
python -I -B build.py "$R27" "$SOURCE" "$KIT" ../.. "$OUT/r28"
R28="$OUT/r28/sdcp-contest.ipynb"
cmp build.json "$OUT/r28/build.json"
python -I -B restore.py ../.. "$SOURCE" "$OUT/r28" "$R27" > "$OUT/restore.json"
cmp restore.json "$OUT/restore.json"
python -I -B qualify.py ../.. . "$OUT/checked.json" --returned returned
cmp qualified.json "$OUT/checked.json"
python -I -B test_timing.py "$OUT/r28/modules" "$KIT" "$OUT/test.json"
cmp timing-tests.json "$OUT/test.json"
BOOKS="$OUT/books"
HOSTED="returned/hosted.json"
python -I -B registry.py prepare "$BOOKS" "$HOSTED" "$R8" "$RANKED" "$R27" "$R28"
python -I -B registry.py freeze ../.. "$KIT" "$SOURCE" "$CACHE" "$BOOKS" "$HOSTED" "$OUT/draw"
cmp freeze.json "$OUT/draw/freeze.json"
python -I -B calibration.py ../.. "$KIT" "$SOURCE" "$CACHE" "$R27" "$R28" "$BOOKS/r28.ipynb" "$OUT/r28/modules" calibration
```

Continue from that shell to repeat the draw, regrade all six games and replay each notebook. The published camera archives supply the inputs. Verification checks the hash of each original request, the action and all score records. Local replay timings can vary. The live timing in each result belongs to the original capture.

```sh
LOCK="a39aa5b0f2f74e8aa6b4feecafa4273239d7ceaad12ebfe1a7e5e1a2ec10e2ce"
PIN="34863c75ed54634abdeba76fa3ace1928330e31501071b84342e76dd65be2902"
python -I -B registry.py draw ../.. "$KIT" "$SOURCE" "$CACHE" "$BOOKS" "$HOSTED" "$OUT/draw" "$LOCK" 8203532653
cmp registration.json "$OUT/draw/registration.json"
python -I -B verify.py ../.. "$KIT" "$SOURCE" "$CACHE" "$BOOKS" "$HOSTED" registration.json "$PIN" "$OUT/r28/modules"
python -I -B summary.py . > "$OUT/summary.json"
cmp summary.json "$OUT/summary.json"
python -I -B peaks.py ../.. "$CACHE" . --images "$OUT/pictures" > "$OUT/peaks.json"
cmp peaks.json "$OUT/peaks.json"
python -I -B moments.py ../.. "$KIT" "$SOURCE" "$CACHE" "$OUT/r28/modules" calibration > "$OUT/moments.json"
cmp moments.json "$OUT/moments.json"
```

For the earlier six mechanics, rebuild revisions 19, 24, 25 and 26 with [the previous instructions](../board-openings/README.md#reproduce-the-comparison) and point the corresponding variables to those notebooks. The following check stops on the first different action.

```sh
python -I -B familiar.py . ../.. "$KIT" "$SOURCE" "$R19" "$R24" "$R25" "$R26" "$R27" "$BOOKS/r28.ipynb" > "$OUT/familiar.json"
cmp familiar.json "$OUT/familiar.json"
```
