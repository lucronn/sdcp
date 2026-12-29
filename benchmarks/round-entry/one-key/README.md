# Can SDCP beat a metronome?

In TAPPUMP, pressing Space every 0.4 seconds sent the player through the ceiling. Waiting too long sent it through the floor. Both routes paid the same.

I gave SDCP a way to compare jumps. It follows one moving patch, measures the change in vertical speed after an accepted tap and compares it with a fall. The next press reaches the game four frames later. The player allows for that delay. In UP SHOT it compares the positions of the runner and approaching objects in the first and last pictures in a packet. It can wait for a shot to line up.

| Development game, 30 seconds | Revision 27 | Start once | Tap every 0.4 s | Revision 28 |
|---|---:|---:|---:|---:|
| [TAPPUMP](calibration/tappump/result.json) | 0 | 0 | 0 | 12 |
| [UP SHOT](calibration/upshot/result.json) | 0 | 0 | 0 | 93 |

I used both games while developing the player. They are two of six games excluded from the draw. The other four were ZONE B, LADDER DROP, REVOLVE A and ZOOM IO. Regular taps scored 28 in REVOLVE A and zero in the other five. Starting once scored zero in all six. Each game has its own points system. [Control recordings](calibration/)

## How it picks a timing

A single button has to cover starting, acting and trying again. The player checks the four recent JPEGs, the last action receipt, the running program and the held keys. A late or failed receipt breaks the sequence. After movement starts, a second of stillness lets the player try again. Only fresh movement after a delivered retry can carry a result forward. Across attempts the player tries different intervals and favors those with longer visible activity. Motion can continue even when the score stays at zero. The score reader runs separately, after play. [Player changes](timing.patch) · [Tests](test_timing.py)

## The draw

The pool contains 172 existing programs from ABA Games. I pinned the original code and version 1.0.2 of the browser runtime. The filter kept single-button games with the standard view and score counters, leaving 48. After the six development games, 20 tap games and 22 hold games remain. The practice wrapper supplies the common Space binding and retry rule, followed by the author's control legend. The browser runs each game locally with audio and automatic demonstration playback disabled. The player gets the control brief and the organizer's observations. The game name is absent from the SDK metadata. [Original games](https://github.com/abagames/crisp-game-lib-games/tree/cfb39d2f988feb5918eb83697145b5a35adabf58) · [Games license](LICENSE.txt) · [Runtime license](runtime-LICENSE.txt)

Within each group, sort the lowercase hex SHA-256 of the decimal freeze comment ID, a colon and the original directory name, encoded in UTF-8. Take the first three in each group and alternate tap and hold. Start with revision 8, ranked notebook #389, revision 27, one start, regular taps and revision 28. Rotate that order left by one place per game. All six players use the same brief, seed and 60-second clock in each game. A retry of an invalid recording must preserve the failure evidence.

The targets at 60 seconds are four positive scores, at least one improvement with zero losses against revision 27 and at least two wins against regular taps. This external set measures one family of controls. Kaggle assigns the contest scores. [Freeze](freeze.json) · [Selection](panel.py) · [Registration](registry.py)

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
