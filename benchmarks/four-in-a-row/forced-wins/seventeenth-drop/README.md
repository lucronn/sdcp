# The move that turned a draw into a win

At 3.4 seconds, two versions of SDCP received the same four-in-a-row picture. Sixteen discs were already on the board. The previous version clicked column 2. The revised version clicked column 5. It was the only column from which the player could force a win. [Watch the 20-second replay](https://lucronn.github.io/sdcp/#replay-28298e07592258a6) · [Frame, clicks and finishes](live.json) · [Grades for all seven columns](diagnosis.json)

| Outside opponent | Previous release | Revised release |
| --- | --- | --- |
| Dashed-grid game | Draw after 42 discs, 8.60 game seconds | Win after 35 discs, 7.30 game seconds |
| Second author's canvas game | Win on the eighth player drop, 3.55 seconds | Win on the eighth player drop, 3.35 seconds |

These are the first four runs. The revised player answered all 149 scheduled turns against each opponent. The previous release missed frame 8 on the second game when its opening reply arrived at frame 9. All 55 player clicks across the four runs matched accepted inputs and visible drops. [First timing miss and repeat rule](repeat.md)

## What changed

The notebook reads discs from the game camera, then searches legal replies locally. The previous release waited for 18 visible discs before checking whether a move could guarantee a win or draw. This one starts at 16 and allows up to 24,000 search visits per decision, up from 6,000. When the budget expires it keeps its fallback move. At move 17 the old player returned its click in 8.6 ms. The revised player took 52.4 ms and found the win within the 200 ms between turns. The two numbers were chosen after studying the drawn game. Neither the opponent nor the winning column appears in the change. [Two-line player patch](player.patch) · [Frozen rules and player identities](registration.md)

The original camera and click logs show the same inputs up to the first different move. An offline referee graded every column on that board. With best defense, the old move could lose and the new move wins. In the game the first opponent played, the old player drew and the revised player finished with four dark discs across. Both games ran to the organizer's full 30 seconds. The second author was already known from earlier trials. These are two practice opponents. All scores in the exported organizer rows were 0.0. [Both opponent sources](../../README.md) · [Original JPEGs and organizer records](https://github.com/lucronn/sdcp/releases/download/pictured-winning-disc/earlier-original-games.tar.zst)

On 240 previous endgames and 48 additional positions from the registered fresh seed, both versions made an optimal first move on **288/288**. An independent referee using a different board representation checked each legal root move. The additional search changed the live game. It contributed no additional correct answers on this set. [Every group with CPU timings](tactics.json) · [Two-referee comparison](grade_earlier.py)

## Why the default download stays on the previous release

One full repeat reversed which notebook ran first. Again the previous player drew in 8.6 seconds and the trial won in 7.3. At move 17 the trial took 52.1 ms, after 52.4 ms in the first comparison. The trial also won against the second author, but its opening reply arrived while frame 8 was being rendered. It answered **148 of 149** turns in that game. The baseline had missed the same frame in the first comparison. The trial missed the registered timing requirement. The default remains `pictured-disc-endgames`. [Repeat outcomes](repeat.json) · [Opening timing for all four canvas runs](opening.json) · [Second set of original cameras](https://github.com/lucronn/sdcp/releases/download/pictured-winning-disc/earlier-repeat-games.tar.zst) · [Selection receipt](selection.json)

The downloadable trial passed its 789 source tests, built all six native helpers and completed a private, unscored Kaggle CPU save. Kaggle executed the 26 released notebook cells and wrote its single expected placeholder row. [Trial download](https://github.com/lucronn/sdcp/releases/tag/pictured-winning-disc) · [Kaggle receipt](kaggle-save.json) · [Kaggle output](kaggle-save.parquet) · [Camera archive checksums](archives.json)

The independently started Ubuntu compatibility run also finished. Both downloads made identical moves and received identical pictures on all 596 turns across the four official games. Both flat and nested notebook saves passed. The missed opening turn on the outside opponent still determines the release decision. [Ubuntu result](ubuntu-stock.json) · [Original stock receipts](https://github.com/lucronn/sdcp/releases/download/pictured-winning-disc/ubuntu-stock-receipts.tar.zst) · [CI run](https://github.com/lucronn/sdcp/actions/runs/51552730028) · [Opening-turn investigation](https://github.com/lucronn/sdcp/issues/194)

## Reproduce

Run `python3 reproduce.py` with Python 3.12 or newer to download the two frozen notebooks, verify their identities, rebuild the 288 legal positions and grade both players. To inspect the live result, extract the original game archive and run the following commands from this directory. The camera check uses Pillow and PyArrow. The offline referee uses a C++17 compiler and the video uses FFmpeg.

```sh
python3 audit_game.py originals replay-results.json
python3 diagnose.py originals column-grades.json
python3 make_replay.py originals replay.mp4
python3 opening.py originals repeated-originals opening-result.json
```

The camera check reconstructs the drops from original JPEGs and requires an accepted click in the pictured column. The diagnostic also checks its answers against every legal move on 48 reference boards. [Tracking issue](https://github.com/lucronn/sdcp/issues/193)
