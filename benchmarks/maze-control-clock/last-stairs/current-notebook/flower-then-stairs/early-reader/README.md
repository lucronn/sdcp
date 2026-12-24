# A second chance at the last flower

A previous maze player collected one more flower when it could still reach the stairs before time ran out. It gained 48 points on the May board and 26 in November on Mac and Ubuntu. In two ten-minute January games its comparison driver missed scheduled turns. Both contestants in this experiment start the picture reader before play, as the currently selected notebook does. [Previous results](../qualification.json) · [Reader timings](../../../../../decision-timing/ordinary-practice/maze-opening/) · [Frozen contestants](builds.json)

## Live results

The notebook selected at the start of the test held **9,102** points on the January maze. The candidate held **9,225**. Each answered all 2,999 scheduled moves and drew 12,000 game frames. With 123 nutrients each, they reached floors 74 and 75. These are practice scores read from the screen. The public kit returned no score reading and saved 0 for both. A single final picture showed 9,348. The table requires two consecutive decision pictures. [Watch the final turns](maze-finish.mp4) · [January scorecard](native/repeat/january/scores.json)

Across six boards the candidate won 4, tied 2 and lost 0. On Ubuntu, the confirmed score went from 360 to 408 in May and 416 to 442 in November. On the previously unused March board it went from 384 to 408. With 2.4 seconds left, the candidate turned right where the selected player went up. Both had 24 nutrients. The candidate reached floor 17 and the selected player finished on floor 16. I selected the combined maze notebook after it completed the four standard games and both Kaggle save layouts. [All six decisions](qualification.json) · [Selection](selection.json) · [Public recordings](https://github.com/lucronn/sdcp/releases/tag/maze-warm-flower-trial)

Both notebooks answered all 596 turns of the four-game circuit on each system. On the three games outside the maze, every move matched. A fresh Ubuntu install of the public download answered all 596 turns and wrote both contest save layouts. The first Ubuntu checker failed after play. I recovered its original scores and fixed the reader lookup before repeating the check. [Mac games](mac-stock.json) · [Ubuntu games and saves](ubuntu-stock.json) · [First Ubuntu run](ubuntu-stock-first.json) · [Public-download rehearsal](public-rehearsal.json)

The earlier January control took 206 and 415 ms for its first two replies. In this run the selected notebook took 8.8 and 14.2 ms. Each turn was due every 200 ms. On the same 42nd picture in the first Mac pair, the candidate replied in 9.2 ms. The current notebook took 427 ms. On the repeat, the same notebook saw the same first 42 pictures, made the same moves and answered that turn in 8.6 ms. [Both new reply clocks](reconstruction.json) · [Earlier January clock](../january-repeats.json)

The first 42 moves and game pictures in the current Mac run matched two older recordings. At 8.4 seconds its reply took 427 ms. The older replies took 11 and 9 ms. [First 42 moves](matched-opening.json)

Keeping the earlier January recording let me save the first pair in 1.79 MB of additional storage. The same pair takes 510.3 MB on its own. Reconstruction reproduced every picture and turn. [Exact byte counts](camera-storage.json) · [Rebuild the recording](local_recording.py)

| Board | Selected score | Flower-and-stairs score | Replies, selected / trial | Complete comparison |
| --- | ---: | ---: | ---: | --- |
| January | 9,102 | 9,225 | 2,999 / 2,999 | Yes |
| October | 300 | 300 | 599 / 599 | Yes |
| May | 360 | 408 | 599 / 599 | Yes |
| November | 416 | 442 | 599 / 599 | Yes |
| August | 504 | 504 | 599 / 599 | Yes |
| March | 384 | 408 | 599 / 599 | Yes |

The table counts the highest score held on two consecutive decision pictures. The native scorecards also retain the last visible reading, the organizer’s raw score and its saved Parquet value. [Board and notebook checks](qualification.py) · [Source of every pictured result](native/)

The candidate passed 775 tests after installation. Applying the same four files to a copy of the contest workspace passed 777 tests and reproduced the notebook byte for byte. [Public install](public-install.json) · [Workspace tests](workspace-preview.json)

## Registered test

Play January for ten minutes on a native Mac, selected contestant first. Require every one of the 2,999 decisions and 12,000 drawn frames from both players, and at least the former 123-point gain on scores held over two successive decision pictures. Retain the final picture score separately. [January opening and clock](../january-schedule.json)

Play October, May, November, August and a previously unused March 7, 2029 board for two minutes each on native Ubuntu. Both entrants must answer every one of 599 decisions on the same opening. Preserve scores on all five boards and improve on May or November. Retain the original attempts and allow one paired repeat for an incomplete clock. Four ordinary games and both notebook save layouts must pass before the combined entrant can replace the current download. [Boards and play order](short.json)

The candidate gained 48 points on May, 26 on November and 24 on the previously unused March maze. October tied at 300. Both players answered all 599 turns in the August repeat. The current notebook scored 504 and the candidate scored 504. I checked the scores against the full public recordings, including both attempts on August. [Five Ubuntu boards](ubuntu.json) · [Original-camera checks](ubuntu-reconstruction.json) · [First August clock](native/first/august/scores.json) · [Second August clock](native/repeat/august/scores.json)

## March finish

Both players saw the same picture with 2.4 seconds left. The selected notebook went up and finished on floor 16. The candidate went right and reached floor 17. Both collected 24 nutrients. [Watch the turn](march-finish.mp4) · [Original scores and moves](native/first/march/scores.json) · [Recording checks](march-replay.json)

To regenerate the clip, save the closing pictures as `clips/first/march.tar.gz`, then run `python replay.py clips PLAYER/source PLAYER/kit march-finish.mp4 --board march` with the installed practice player and competition kit. [Closing pictures and controls](https://github.com/lucronn/sdcp/releases/download/maze-warm-flower-trial/closing-first-march.tar.gz) · [Full original game pair](https://github.com/lucronn/sdcp/releases/download/maze-warm-flower-trial/first-march.tar.zst)

## Reproduce

Use Python 3.12, the [organizer requirements](../../../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), libjpeg, zstd and FFmpeg. The space-bounded network verifier also uses `zstandard==0.25.0`. From this directory, stage the two immutable public notebooks. The stage command downloads the pinned organizer kit and rebuilds the notebook before accepting it.

```sh
work=/tmp/warm-maze-exit
python ../../../../../submission-output/public-roster/hosted-linux/prepare.py "$work/released" --release-file control.json
python ../../../../../submission-output/public-roster/hosted-linux/prepare.py "$work/trial" --release-file download.json
python verify_recording.py "$work" may
python verify_recording.py "$work" january
python qualification.py
```

`verify_recording.py` streams the original archive twice. It checks each compressed byte count and SHA-256, restores the turn journals, checks picture identities, reads the pictured scores and compares the full result with the native runner’s scorecard. Use `--attempt repeat` for a recorded second attempt. The release also contains the raw archives for offline checks using [audit_archive.py](../../audit_archive.py).

To rebuild the candidate itself, download `flower-then-stairs-source.tar.gz` from the [earlier maze release](https://github.com/lucronn/sdcp/releases/tag/maze-current-deadline) and run `python freeze.py flower-then-stairs-source.tar.gz "$work/released/kit" "$work/rebuilt"`. The [package receipt](package.json) identifies the expected source and notebook. Each native job’s closing excerpt can be recreated from its full recording by putting the unpacked game folders in `$work/pair/games`, copying the native scorecard to `$work/pair/evidence/scores.json` and running `python closing.py "$work/pair" BOARD closing.tar.gz`. For the film, place the verified original excerpt downloads in `$work/clips/ATTEMPT/BOARD.tar.gz` and run `python replay.py "$work/clips" "$work/trial/source" "$work/trial/kit" maze-finish.mp4`.

### Rebuild the compact Mac recording

The Mac recorder hashed each newly delivered JPEG. When an identical picture already existed in the earlier January archive, it recorded that reference. It retained the full bytes of every other picture, every decision and both final frames. Each attempt can also be downloaded as a standalone recording. [Earlier January camera](https://github.com/lucronn/sdcp/releases/download/maze-current-deadline/mac-local-january-flower-pair.tar.zst) · [Compact and standalone attempts](https://github.com/lucronn/sdcp/releases/tag/maze-warm-flower-trial)

Place the earlier camera and the first compact attempt in `$work`, then run the commands below. The verifier checks both archives, restores every original camera path, rebuilds both notebook players, scores the restored games and creates `$work/restored/evidence/first-january.tar.zst`. The output archive matches the published [standalone recording receipt](native/first/january/archive.json).

```sh
base="$work/mac-local-january-flower-pair.tar.zst"
delta="$work/mac-first-camera-delta.tar.zst"
digest=$(python -c 'import json; print(json.load(open("native/first/january/host.json"))["delta"]["sha256"])')
python local_recording.py verify "$work/restored" "$delta" "$base" "$digest" --attempt first
python match_opening.py "$work/restored/evidence/first-january.tar.zst" "$base" --repeat https://github.com/lucronn/sdcp/releases/download/maze-warm-flower-trial/repeat-january.tar.zst
python camera_storage.py
```

### Check the four-game comparison

Download [the Ubuntu games and saves](https://github.com/lucronn/sdcp/releases/download/maze-warm-flower-trial/ubuntu-stock-originals.zip) and unpack them into `$work/ubuntu-stock`. Run `python stock.py "$work/ubuntu-stock" --participant "$work/released"` to check the notebooks, all four games, the pictured maze scores, both packaged test logs and both save layouts against the archived result. The [Mac games](https://github.com/lucronn/sdcp/releases/download/maze-warm-flower-trial/mac-stock.tar.zst) include the original turn journals, pictured maze scores and organizer output for both players.
