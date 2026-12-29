# I made room for more game skills

I had 13,216 bytes left in Kaggle’s 1 MiB upload. I packed seven more Python files and got **127,483 bytes free**. The module files produced by the notebook match the earlier player byte for byte. [Test plan](protocol.md) · [Issue 375](https://github.com/lucronn/sdcp/issues/375)

| What I measured | Previous | Compact |
| --- | ---: | ---: |
| Bytes in the Kaggle client’s notebook text | 1,035,360 | 921,093 |
| Room left under 1,048,576 bytes | 13,216 | 127,483 |
| Files packed out of 34 | 5 | 12 |
| Median time to write all 34 files in a fresh folder | 59.1 ms | 52.1 ms |
| Median time to overwrite stale files | 57.3 ms | 51.0 ms |

I intercepted the request from Kaggle CLI 2.2.6 locally, twice per notebook. The two runs agreed. The client reformats the notebook before upload, so I counted its outgoing UTF-8 text. The saving was **114,267 bytes** against a target of 102,400. [Request measurements](measurement.json)

The [builder change](builder.patch) adds `card_pairs.py`, `crate_puzzle.py`, `falling_blocks.py`, `flash_sequence.py`, `growing_trail.py`, `jpeg_rows.py` and `thrust_flight.py` to the existing zlib packing step. The agent, native setup and server cells match the [previous build](../rewritten-controls/build.json).

I built each candidate twice. Both pairs matched byte for byte. For each source tree I ran five pairs of IPython setups, alternating which version ran first. I checked every filename and byte, planted stale files, then ran all the source cells again. The timings cover writing the files on my Mac. [34-file run](source-cells.json) · [28-file development run](dev-cells.json) · [1,112 practice tests](source-tests.json) · [1,106 development tests](dev-tests.json)

## Did the player do the same thing?

- I ran the four public starter games again. All **596 moves and 596 pictures** matched, with zero input timeouts. I checked the previous run and the archived scored copy. [Starter results](stock-comparison.json)
- I replayed the [four recorded games](../rewritten-controls/README.md) from 2,684 pictures. All **671 moves** matched. [Replay](local-replay.json)
- I replayed both wording tests. The player matched **44 of 48** rewritten controls and **36 of 48** rewritten goals. Every first difference also repeated at the same turn, with the same action and arguments. All eight original 40-move openings in each set matched. [Controls](controls.json) · [Goals](objectives.json)

Kaggle completed the private CPU run after the first access check failed. Version 1 ran offline. I compared all 36 source cells and the seven unpacked files, then ran the downloaded notebook on the same 2,684 pictures. It repeated **671 of 671 moves**. I chose the compact build for hosted practice. The submission rehearsal used a local mock. [Hosted run](hosted.json) · [Seven files](returned-files.json) · [Download replay](download.json) · [Rehearsal](rehearsal.json) · [Hosted status](hosted-status.json) · [Local results](qualification.json)

## Reproduce

From this directory, run the receipt comparison with Python 3.12.

```sh
python -I -B compare.py . ../rewritten-controls
```

For a fresh run, first [rebuild the issue 374 notebook](../rewritten-controls/README.md#reproduce) and extract its two recording archives. Extract the [goal openings](../rewritten-objectives/openings.tar.xz) under `../rewritten-objectives`. Use the same installed practice source directory for `SOURCE` and the organizer’s GGA 1.3 kit for `KIT`. The environment needs the practice dependencies, IPython, a C/C++ compiler, Kaggle CLI 2.2.6 and Kaggle SDK 0.1.40. The measurement uses an in-memory transport.

```sh
parent=../rewritten-controls/trial/sdcp-contest.ipynb
python -I -B build.py "$parent" "$SOURCE" "$KIT" .. trial
book=trial/sdcp-contest.ipynb
python -I -B measure.py "$parent" "$book" .. payload
cmp payload/measurement.json measurement.json
cp "$SOURCE/notebook_imports.py" trial/modules/
python -I -B verify_cells.py "$parent" "$book" trial/modules trial/checked.json
python -I -B replay.py ../rewritten-controls .. "$KIT" "$book" trial/replay.json
python -I -B ../rewritten-controls/transfer.py .. ../rewritten-controls/openings "$KIT" "$book" trial/controls.json --challenge ../rewritten-controls/controls.json
python -I -B ../rewritten-objectives/transfer.py .. ../rewritten-objectives/openings "$KIT" "$book" trial/objectives.json --challenge ../rewritten-objectives/descriptions.json
```

Compare `games` and `modules` in the replay and `cases` for both wording tests. Setup timings vary. On macOS the compiler embeds temporary paths in the eight helper libraries. Two builds had matching machine code and different binary hashes. I kept the hashes from each run. Use `--downloaded` with the returned notebook to verify the same code cells after a Kaggle save.

To repeat the public starters, use the same practice runner and [scored archive](../falling-blocks/bar-redraw/mac-entry-archive.json). Set `ARCHIVE` to that ZIP file.

```sh
python "$SOURCE/practice_notebook.py" "$book" starters --official "$KIT" --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 --reuse-tool-catalog --hash-frames
python -B ../unfamiliar-game-coverage/verify_stock.py .. "$ARCHIVE" starters trial trial/stock.json
```
