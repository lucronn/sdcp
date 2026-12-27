# Can the saved notebook play the same way?

I downloaded the copy Kaggle saved. It matched the trial on **28,296 of 28,296 decisions**. I made [maze-common-step](selection.json) the selected contest notebook. [Watch the 37-second comparison](https://lucronn.github.io/sdcp/#replay-11904f0812dff702) · [Four fresh boards](README.md) · [Conditions registered before the run](https://github.com/lucronn/sdcp/blob/3f87493eba1b7621590e38713acc2fa792ed69fc/benchmarks/maze-reserves/common-step/qualification.md)

## What I compared

| Recorded inputs | Decisions | Reference |
| --- | ---: | --- |
| Racing and other starter games | 15,293 | Previous selection |
| Mixed games | 3,189 | Previous selection |
| Game instructions | 1,124 | Previous selection |
| Four falling-block games | 3,596 | Previous selection |
| Two older maze samples | 298 | Candidate on those pictures |
| Four new maze games | 4,796 | Candidate on its own runs |

The trial and [previous selection](../../falling-blocks/first-shift/selection.json) agreed on all **23,202 decisions outside the maze**. In the older maze samples, the trial changed 9 of 149 replies in one and 14 of 149 in the other. I compared both players on the same old pictures. The real scores come from new games where each player's moves could affect what happened next. [Decision checks](controls.json) · [Checksums recorded before the save](https://github.com/lucronn/sdcp/issues/337#issuecomment-8126169617)

I saved private version 1 on CPU with Internet off and the competition files attached. The public notebook was 1,099,435 bytes. The client sent 960,057 bytes. Kaggle returned 959,656. All 31 cells matched in order and content. I rebuilt the returned file byte for byte, checked the 29 Python files in the running player and verified the seven native libraries. The ordinary save produced a single placeholder row. [Upload](serialization.json) · [Replay before saving](preflight.json) · [Kaggle receipt](hosted.json) · [Delivery](delivery.json)

## What happened live

I gave each player 30 game seconds per starter game. The [Ubuntu comparison](ubuntu.json) used the public downloads. The [Mac comparison](entry.json) used the notebooks Kaggle returned. Both Linux input layouts ran all 31 cells. I checked all 102 organizer files.

| Starter | Ubuntu, previous → new | Mac, previous → new |
| --- | ---: | ---: |
| Off Line | 168 → 168 | 168 → 168 |
| Blarglike | 9 → 9 | 9 → 9 |
| Cavebots | 29 → 29 | 29 → 29 |
| Asteroid Capitalist | 570 → 570 | 590 → 590 |

On both hosts the players matched all 447 pictures and commands outside the maze. They first disagreed in the maze at **19.4 seconds**. The trial pressed Down while the old player waited. They still reached the same score. Each circuit finished with 596 decisions, 592 following acknowledgments and zero timeouts. The last decision in each game has no following picture.

Sending the key a turn earlier helped on the longer maze runs. The time to answer a single request varied. In the short maze run, the 95th percentile went from 26.3 to 19.7 ms on Ubuntu and from 11.8 to 13.4 ms on the Mac. Other replay checks were running alongside the Mac trial.

The separate [development build](development.json) passed 1,056 tests before the change, 1,065 in staging and 1,065 after installation. Only the agent cell changed. I checked the four new mazes against the installed build again. All 4,796 replies matched. The frozen [practice package](package.json) passed 1,076 tests.

## Rehearsing the entry

I installed the [public download](https://github.com/lucronn/sdcp/releases/download/maze-common-step/sdcp-contest.ipynb) and checked it against all 1,099,435 bytes in the active practice entry. I fetched the private version again and verified its output. The Kaggle client prepared a request for `submission.parquet` from version 1. I stopped the request locally, using zero ranked submissions. [Rehearsal record](handoff.json) · [Client check](../../submission-output/first-ranked-entry/qualify.py) · [Issue 337](https://github.com/lucronn/sdcp/issues/337)

## Reproduce the checks

Use the [practice environment and camera archives](../../falling-blocks/first-shift/README.md#replay-the-measurements). Start in this directory. The [Ubuntu archives](ubuntu-records.json) and the Mac archives contain the original practice records. The checker verifies their lengths and hashes before reading them.

```sh
python -B check_starters.py "$CACHE" --ubuntu --check
python -B check_starters.py "$CACHE" --check
```

Run the commands below once per notebook copy. Use a different output folder each time. BOOK is the original download, the serialized upload or the returned notebook. IDENTITY is a JSON file with the SHA-256 of that copy in its `notebook` field. Use the original racing reader and the first-shift reader for the other games. For the returned copy, pass `--participant "$PARTICIPANT"` to installed_games.py to reuse the player from the Mac run.

```sh
python -B ../../racing-health/visible-bottom/replay_release.py "$BOOK" "$RACING_READER" "$KIT" --trace-maze > "$OUT/racing.json"
python -B ../nearby-exit/instructions.py "$BOOK" "$READER" "$KIT" "$INSTRUCTIONS" --package "$IDENTITY" > "$OUT/instructions.json"
python -B installed_games.py "$BOOK" "$READER" "$KIT" "$CACHE" > "$OUT/installed-games.json"
```

For the mixed cameras, run the corresponding command for each copy. Set OUT to the matching directory for each copy. Run the first command for the public download, then repeat with the indicated receipt for each other copy. The final check reads both result directories and the Mac participant.

```sh
python -B check_controls.py "$OUT" --mixed "$BOOK" "$READER" "$KIT" "$RINGS" "$STARTERS" "$LARGER" > baseline.json
diff -u controls.json baseline.json
python -B check_controls.py "$UPLOAD_OUT" --receipt serialization.json --mixed "$UPLOAD" "$READER" "$KIT" "$RINGS" "$STARTERS" "$LARGER"
python -B check_controls.py "$SAVED_OUT" --receipt hosted.json --mixed "$RETURNED" "$READER" "$KIT" "$RINGS" "$STARTERS" "$LARGER"
python -B check_delivery.py "$RELEASE" "$UPLOAD" "$RETURNED" "$PARTICIPANT" "$UPLOAD_OUT" "$SAVED_OUT" --check
```
