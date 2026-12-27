# One picture for two checks

At 8.6 seconds in a new Cavebots game, the camera showed that the iron had gone and the stone counter had gone from two to three. On the same turn the player clicked another block. The recorder previously opened the current JPEG once for the resource bar, again for the old block and a third time for the new one. It now reads the three areas together. [Observer change](observer.patch) · [Regression tests](test_shared_picture.py) · [Registered conditions](https://github.com/lucronn/sdcp/issues/313)

![The original block and counter at frame 140, followed by the empty square and increased stone at frames 171 and 172](iron.png)

## Three recorded games

I ran six pairs on each Mac recording, alternating which version ran first. Each pass started with fresh observers. I measured thread CPU for both observers together after the player replied, with the original JPEGs in memory and evidence writes disabled. The two time columns show medians across each version’s six passes. The last column gives the median saving calculated within pairs. [Measurements and camera hashes](timings.json) · [Timing code](measure.py)

| Practice board | Turns | Current JPEG reads | Before | Shared | CPU saved |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2032-01-14 | 224 | 357 → 224 | 530 ms | 364 ms | 31.4% |
| 2032-03-04 | 149 | 268 → 149 | 398 ms | 247 ms | 38.0% |
| 2026-11-03 | 299 | 488 → 299 | 716 ms | 479 ms | 33.0% |

The two observers agreed on all 672 turns. The earlier code read the current picture three times on 22 turns. The new code read it once on every turn. Both versions read 46 earlier pictures separately to verify changes. Of 48 potential digs, each version confirmed 40, left seven unverified and finished with one still pending. Both saw the same five building purchases.

I also ran the complete recorder twice on each camera with dig verification enabled and disabled. I supplied a fixed zero for the original relay duration to both copies. Each pair produced byte-identical files, including 40 dig sheets. All six pairs covered 450 files per version. [File comparisons](files.json) · [Recorder check](compare_files.py)

## A fresh organizer game

The [selected player](../../ring-stacking/brief/selection.json) answered all 149 decisions in a 30-second game. I checked all 148 available previous-input receipts. It had ten confirmed digs, two unverified clicks and one pending at the end. It bought a generator for six stone. The battle was visible for at least 29 seconds. The gateway returned zero for its score row. [Practice report](april.json) · [Original receipts and pictures](https://github.com/lucronn/sdcp/releases/download/cave-practice-rows/april-evidence.tar.gz)

The original endpoint test exposed an issue in my first edit. The recorder bypassed the existing picture reader with dig checks off. I restored that call path. The patched release tree passed 1,033 tests and the development tree passed 1,015. The development recorder has the change. The selected notebook digest is recorded in the practice report.

## Replay

Use Python 3.12, the [practice packages](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), libjpeg development headers, a C compiler and Zstandard. My timing host was an Apple M4 with Python 3.12.11 and Pillow 13.0.0. From a fresh directory set `study` to the absolute path of this folder. The [January](../sampled-block-votes/archives.json), [March](../sampled-block-votes/dig-rows/nearby/archives.json) and [November and April](archives.json) files have recorded SHA-256 values. Both earlier archives use hard links between picture directories. Extract each entire archive.

```sh
gh release download ring-setup-instructions -R lucronn/sdcp -p practice-source.tar.gz -p sdcp-contest.ipynb
gh release download cave-sampled-block-votes -R lucronn/sdcp -p cave-votes-mac.tar.gz
gh release download nearby-cave-dig -R lucronn/sdcp -p cave-dig-march-mac.tar.zst
gh release download cave-practice-rows -R lucronn/sdcp -p november-readback.tar.zst
mkdir original january march november
tar -xzf practice-source.tar.gz -C original
python -B original/jpeg_rows.py
cp -R original trial
git -C trial apply "$study/observer.patch"
cp "$study/test_shared_picture.py" trial/tests/
tar -xzf cave-votes-mac.tar.gz -C january
tar -xf cave-dig-march-mac.tar.zst -C march
tar -xf november-readback.tar.zst -C november
python -B "$study/measure.py" original trial january/live-trial march/live-trial november
python -B "$study/compare_files.py" original trial january/live-trial march/live-trial november
```

Compare the ledger and event hashes, read counts and file manifest hashes. Times and local folder names will vary. To play a fresh game, set `KIT` to the extracted [organizer kit](../../submission-output/public-roster/hosted-linux/inputs.json) and install Playwright Chromium.

```sh
python -Bu trial/practice_notebook.py sdcp-contest.ipynb new-game --official "$KIT" --games cavebots --minutes .5 --practice-date 2032-04-17 --practice-seed-salt practice-picture-rows --cave-digs --hash-frames
```
