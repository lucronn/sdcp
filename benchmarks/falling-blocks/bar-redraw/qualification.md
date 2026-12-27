# Twelve seconds and two more rows

On one board, the pictures matched after each of the first nine clears. The ninth brought both players to 12 rows. The previous player had 4.35 seconds left. The new one had 16.95. It cleared two more rows.

[Watch the 37-second comparison](https://lucronn.github.io/sdcp/#replay-3d5a0b20a2cf12b1) · [Film measurements](comparison/film.json) · [Before the private save](https://github.com/lucronn/sdcp/issues/346#issuecomment-8132458891) · [Registered conditions](https://github.com/lucronn/sdcp/blob/be6d4d9c67174b54957085308a51b7453ec1ac83/benchmarks/falling-blocks/bar-redraw/qualification.md) · [All 16 first games](https://github.com/lucronn/sdcp/actions/runs/52182459812) · [Issue 346](https://github.com/lucronn/sdcp/issues/346)

## Eight new boards

I compared the [previous contest selection](../cleared-entry/selection.json) with [this release](selection.json). The three changes teach the player to [recognize a landing from one picture](../landing-frame/README.md), [wait for a delayed drop to show up](../delayed-drop/README.md) and [remember a landing when four cells briefly disappear](README.md). The notebooks differ in one of 31 cells.

Each player got one attempt per board and three minutes on the game clock. I alternated which player went first and used the same seed within each pair. The pictures and inputs matched up to the first different command. In every pair the first difference was a Down press from the previous player while the new player waited.

| Board | Rows before → after | Pieces before → after | First different move |
| --- | ---: | ---: | ---: |
| AD | 12 → 12 | 34 → 35 | 2.80 s |
| AE | 11 → 11 | 34 → 37 | 2.80 s |
| AF | 12 → 13 | 33 → 36 | 2.80 s |
| AG | 12 → 13 | 33 → 35 | 2.80 s |
| AH | 11 → 11 | 34 → 36 | 2.80 s |
| AI | 11 → 13 | 34 → 36 | 2.80 s |
| AJ | 12 → 14 | 33 → 36 | 2.80 s |
| AK | 11 → 13 | 33 → 35 | 5.80 s |
| **Total** | **92 → 100** | **268 → 286** | |

The new player placed more pieces on every board and cleared more rows on five. All 16 games reached the clock limit. Across the eight pairs I checked **57,536 pictures, 14,384 replies and 14,368 following receipts**. The largest measured reply took 131.94 ms. There were zero input timeouts. The last move in a game has no following packet.

I counted rows disappearing on camera. Each removes ten cells. The number of removed cells plus the final fixed pile, divided by four, gives the number of placed pieces. The practice gateway recorded a placeholder 0.0. These results measure visible play on eight boards. The four-cell recovery from the previous film never fired on them, so this comparison measures the three changes together.

[All boards and checks](comparison/results.json) · [Previous commands](comparison/live-selected.json) · [Trial commands](comparison/live-trial.json) · [Scorer](comparison/score_pairs.py)

## What changed on AJ

Both cameras recorded the same picture after row 12. The previous player got there at 175.65 seconds. The new one got there at 163.05, then cleared rows at 172.25 and 178.25. The film first pauses on matching clears. It then shows both games at the same game time, playing at double speed between pauses. [Previous camera](comparison/aj-selected.tar.xz) · [Trial camera](comparison/aj-trial.tar.xz) · [Film code](comparison/film.py)

## What Kaggle saved

I verified 31 ordered cells in the 1,111,605-byte public notebook, the 970,539-byte upload and the 970,138-byte private download. Version 1 completed on CPU with the competition attached and Internet disabled. I rebuilt the returned notebook byte for byte, checked all 29 installed modules and found the expected seven compiled helpers. The ordinary save produced one placeholder row in `submission.parquet`. [Upload receipt](serialization.json) · [Private save receipt](hosted.json)

| Recordings | Decisions per copy |
| --- | ---: |
| Starter games, mixed games, instructions and mazes | 24,700 |
| Alternate layout | 897 |
| 30 earlier falling-block games | 26,970 |
| Eight new falling-block games | 7,192 |
| **Total** | **59,759** |

The three copies gave the same commands and arguments on every recorded decision. The earlier cameras still show the earlier player’s actions. I used those pictures to check repeatability and counted gains only in live pairs. All 1,112 release tests and the separate 1,106 development tests passed. [Historical reference](historical-controls.json) · [Historical upload](historical-upload.json) · [Complete reference](controls.json) · [Serialized replay](preflight.json) · [Returned player](delivery.json) · [Development receipt](development.json)

## Four starter games

I compared each player with its predecessor on the same host. Both fresh Ubuntu installations passed the two supported save layouts with all 102 organizer files checked. On the Mac I used the downloaded private players. Each run used one participant for four 30-second games. All 596 decision pictures and commands matched on each host, with 592 clean following receipts and zero timeouts per run.

| Visible result | Ubuntu before → after | Mac before → after |
| --- | ---: | ---: |
| Off Line points | 168 → 168 | 168 → 168 |
| Blarglike points | 9 → 9 | 9 → 9 |
| Cavebots seconds visible in battle, minimum | 29 → 29 | 29 → 29 |
| Asteroid Capitalist dollars | 570 → 570 | 590 → 590 |

The new player had higher median reply times on all four Mac starters in this run. On Ubuntu the medians went down on three and up on one. The 12.6 seconds in the film measure how soon the player reached the same board position. The game clock keeps running while the player waits for a piece to move.

[Ubuntu comparison](ubuntu.json) · [Ubuntu archives](ubuntu-records.json) · [Mac comparison](entry.json) · [Mac archive](mac-entry-archive.json) · [Ubuntu control](https://github.com/lucronn/sdcp/actions/runs/52182459824) · [Ubuntu trial](https://github.com/lucronn/sdcp/actions/runs/52182461110)

## Contest download

The official client prepared the version 1 request for `submission.parquet` from the verified private save. I intercepted the request locally before transport. The rehearsal used zero ranked submissions. The [release](https://github.com/lucronn/sdcp/releases/tag/bar-redraw) holds the source, notebook and starter records. [Local rehearsal](local-rehearsal.json) · [Client code](../../submission-output/first-ranked-entry/qualify.py) · [Published download checks](https://github.com/lucronn/sdcp/issues/346)

## Replay the comparison

Start in this directory with the [practice dependencies](README.md#replay-the-checks). The [workflow](../../../.github/workflows/compare-bar-release.yml) staged both notebook downloads and their sources. Use the installed directories from those releases as SELECTED and TRIAL. Each should sit beside its own `sdcp-contest.ipynb`. KIT is the verified practice kit. Set CACHE to a writable directory for starter archives. The [run receipt](comparison/run.json) lists the original artifacts and file hashes.

```sh
python -B comparison/replay_pairs.py "$SELECTED" "$KIT" selected | cmp - comparison/live-selected.json
python -B comparison/replay_pairs.py "$TRIAL" "$KIT" trial | cmp - comparison/live-trial.json
python -B comparison/score_pairs.py --check
python -B comparison/film.py /tmp/twelve-seconds.mp4
python -B check_starters.py "$CACHE" --ubuntu --check
python -B check_starters.py "$CACHE" --check
```

For the three notebook replays, use the [original readers and recordings](../first-shift/README.md#replay-the-measurements) with the public download, client upload and private download in turn. BOOK is the exact notebook file. Use a fresh OUT per copy. IDENTITY is a JSON file with the SHA-256 of that copy in the `notebook` field. For the last pass, add `--participant "$PARTICIPANT"` to installed_games.py to use the notebook directory left by the Mac run.

```sh
python -B ../../racing-health/visible-bottom/replay_release.py "$BOOK" "$RACING_READER" "$KIT" --trace-maze > "$OUT/racing.json"
python -B ../../maze-reserves/nearby-exit/instructions.py "$BOOK" "$READER" "$KIT" "$INSTRUCTIONS" --package "$IDENTITY" > "$OUT/instructions.json"
python -B installed_games.py "$BOOK" "$READER" "$KIT" "$CACHE" > "$OUT/installed-games.json"
```

Use the output folder for each matching copy below. The final command checks the 31 cells, the running participant and the two delivered copies against the public reference.

```sh
python -B check_controls.py "$PUBLIC_OUT" --mixed "$RELEASE" "$READER" "$KIT" "$RINGS" "$STARTERS" "$LARGER" > "$CACHE/baseline.json"
diff -u controls.json "$CACHE/baseline.json"
python -B check_controls.py "$UPLOAD_OUT" --receipt serialization.json --mixed "$UPLOAD" "$READER" "$KIT" "$RINGS" "$STARTERS" "$LARGER"
python -B check_controls.py "$SAVED_OUT" --receipt hosted.json --mixed "$RETURNED" "$READER" "$KIT" "$RINGS" "$STARTERS" "$LARGER"
python -B check_delivery.py "$RELEASE" "$UPLOAD" "$RETURNED" "$PARTICIPANT" "$UPLOAD_OUT" "$SAVED_OUT" --check
```
