# The first move after a clear

On the old board the player waited for 32.4 seconds. The [practice trial](README.md) turned the bar on the next move. I wanted to see that same turn come back from Kaggle.

[Watch the comparison](https://lucronn.github.io/sdcp/#replay-2e95ff8c8aa3aed0) · [Registered conditions](https://github.com/lucronn/sdcp/blob/057575d860bdc74dad583dcd3e79f9d4b67011dc/benchmarks/falling-blocks/cleared-entry/qualification.md) · [Checksums before the save](https://github.com/lucronn/sdcp/issues/340#issuecomment-8128228243) · [Issue 340](https://github.com/lucronn/sdcp/issues/340)

## What the saved player did

| Camera set | Decisions checked |
| --- | ---: |
| Racing and other starter games | 15,293 |
| Mixed games | 3,189 |
| Game instructions | 1,124 |
| Two earlier maze samples | 298 |
| Four full maze runs | 4,796 |
| Earlier falling-block recordings | 3,596 |
| Five new falling-block runs | 4,495 |
| **Total per copy** | **32,791** |

The old recording on E still shows the game after the original player waited. The trial changed 19 decisions on those pictures. The first change was Up at 132.60 seconds. Kaggle’s copy repeated all 19 changes. It also reproduced all 4,495 moves in the five games the trial actually played. I measured the gain from the [paired games](results.json). E went from 9 rows to 12. The four new boards tied at 41 rows apiece in total.

On the maze cameras the player repeated all 4,796 moves, including 133 confirmed steps. Those games use the [faster maze reader](../../maze-reserves/terrain-window/README.md). Across the full set I matched the command and its arguments on every turn. [Frozen decisions](controls.json) · [Serialized copy](preflight.json) · [Saved copy](delivery.json)

## What Kaggle saved

The [release](https://github.com/lucronn/sdcp/releases/tag/cleared-entry) has 1,103,917 bytes. The client sent 963,915 bytes and Kaggle returned 963,514. All 31 cells kept their order and source. I reconstructed the returned file byte for byte, checked the 29 Python files in the installed player and verified all seven native libraries. Private version 1 ran on CPU with Internet off and the competition files attached. The ordinary save produced one placeholder row in `submission.parquet`. [Upload receipt](serialization.json) · [Private save receipt](hosted.json) · [Release identity](selection.json)

The public package passed 1,088 tests. The separate development notebook passed 1,077 after installation and repeated the 4,495 moves on the new block cameras. [Development evidence](development.json)

## Four starter games

I compared the new and previous players on each host. Ubuntu used two fresh release downloads. On the Mac I compared the player Kaggle returned with the [saved player from the previous entry](../../maze-reserves/common-step/qualification.md). Both Ubuntu installations also ran all 31 cells with the competition files in each of the two supported locations.

| Visible result | Ubuntu before → after | Mac before → after |
| --- | ---: | ---: |
| Off Line points | 168 → 168 | 168 → 168 |
| Blarglike points | 9 → 9 | 9 → 9 |
| Cavebots seconds visible in battle, minimum | 29 → 29 | 29 → 29 |
| Asteroid Capitalist dollars | 570 → 570 | 590 → 590 |

Each game ran for 30 seconds on the game clock. On each host all 596 decision pictures and commands matched. Each four-game run had 592 clean receipts and zero input timeouts. The last command in each game has no following packet. The runner reported 0.0 separately for every game. [Ubuntu results](ubuntu.json) · [Mac results](entry.json) · [Control run](https://github.com/lucronn/sdcp/actions/runs/52157206265) · [Trial run](https://github.com/lucronn/sdcp/actions/runs/52157211280)

The first two local checks of the block and maze replays stopped because macOS reported one temporary directory under two paths. I resolved both paths before checking which code loaded and repeated those checks from the beginning.

## Entry rehearsal

I fetched the selected download, checked the active practice notebook against its 1,103,917 bytes and verified the output of the saved version again. The Kaggle client prepared the request for `submission.parquet` from version 1. I stopped the request before transport. This rehearsal used zero ranked submissions. [Client record](handoff.json) · [Rehearsal code](../../submission-output/first-ranked-entry/qualify.py) · [Fresh Ubuntu installation](https://github.com/lucronn/sdcp/actions/runs/52158676578)

## Replay the checks

Start in this directory in a full checkout. Use the [organizer environment and camera inputs](README.md#reproduce-the-comparison). Set CACHE to a writable folder. The checks download the [Ubuntu records](ubuntu-records.json) and [Mac archive](mac-entry-archive.json), then verify lengths and hashes.

```sh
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
