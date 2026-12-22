# The first point in Simon

Sergio Soriano’s game lights up four pads. The player has to watch the order and click it back. The released contest notebook made zero clicks in two 30-second games. A separate prototype watched the same openings, clicked blue in one game and yellow in the other, and earned a point on both. It stops after its first answer. [Watch both games](first-answer.mp4) · [Original upstream game](https://github.com/sergiss/simon/tree/c617a162eef46b5817b7e7ed59f50ae7aefe4fab)

| First-answer test | December opening | January opening |
| --- | ---: | ---: |
| Released notebook, highest pictured counter in 30 s | 0 | 0 |
| Released notebook, clicks / replies | 0 / 149 | 0 / 149 |
| Prototype’s answer | Blue | Yellow |
| Prototype, first pictured 1 | 2.80 s | 2.80 s |
| Consecutive pictures with a 1 | 181 | 181 |
| Prototype, clicks / replies in 12 s | 2 / 59 | 2 / 59 |

Both participants received the same corrected instructions, the original game and the same seed within each pair. The public organizer ran headless Chromium on an Apple Silicon Mac at 20 frames per game second. It delivered four pictures per decision. The participant saw rendered pictures and the test-authored player brief. The organizer withheld its game ID, genre and title. The game’s own SIMON heading remained visible. The organizer provided no raw score and wrote 0.0 to its Parquet row for every run. The points above come from the original pictured counter. [Counter transcriptions](counter-readings.png) · [Scorecards and applied click frames](results.json)

The prototype finds the four colored pads in a small copy of the picture. It learns how bright each pad looks when lit and unlit. Once it clicks the start pad named in the instructions, it watches the recent pictures for the last pad lit on its own. After the lights stay dark it clicks that pad. In both runs the gateway applied the answer at 2.65 seconds and the counter changed 0.15 seconds later. Replaying all 118 prototype decisions from their original pictures reproduced both choices. [Prototype](first_answer.py) · [Exact replay](replay_first.py)

## Checking the instructions

I wrote the first brief and got the start control wrong. Both first attempts stayed at 0. On the same December seed a separate participant clicked the middle once. All 236 camera pictures matched the untouched opening. Clicking the yellow pad once changed the picture at 2.00 seconds. The counter remained at 0 until a participant answered the flash. [Registered checks](registration.md) · [One-click control](control.py)

Two attempted repeats inherited the original center-click brief. The archive keeps these as `revised-a` and `revised-b`. The actual corrected runs are `yellow-a` and `yellow-b`. The verifier checks the instructions delivered in the first camera packet for every run. The prototype has only been tested through its first answer on these two openings. [All ten original runs](records.tar.zst) · [Archive checksums](archive.json) · [Open multi-flash test](https://github.com/lucronn/sdcp/issues/133)

## Reproduce

Run these commands from this directory with Python 3.12, the pinned practice requirements, and the standard zstd program. The archive contains the camera timeline, original JPEGs, replies, organizer records and Parquet file for each game.

```sh
python -m pip install -r ../submission-output/public-roster/owned-reader/arm-linux/requirements.txt
mkdir records
zstd -dc records.tar.zst | tar -xf - -C records
python verify.py records --check
```

For the exact participant replay, use the released notebook and an extracted copy of the organizer kit at revision `f610df2b725f7e4cbb3c44183455a10e7abed0c7`. The stage script verifies the 36 SDK files and the game archive before creating the practice directory. The notebook builder checks the downloaded release before replacing its participant cell. [Released notebook](https://github.com/lucronn/sdcp/releases/download/flight-player-manual/sdcp-contest.ipynb) · [Practice source](https://github.com/lucronn/sdcp/releases/download/flight-player-manual/practice-source.tar.gz) · [Pinned organizer kit](https://github.com/YohanJaya/generalist-gaming-agent/tree/f610df2b725f7e4cbb3c44183455a10e7abed0c7)

```sh
python stage.py /path/to/organizer-kit yellow-kit --pad-start
python replay_first.py records yellow-kit /path/to/sdcp-contest.ipynb
python control.py /path/to/sdcp-contest.ipynb first.ipynb --first-answer
```

For a fresh browser game, install the matching Chromium with `python -m playwright install chromium`, extract the release practice source, and run the comparison. Use `b` for the January seed.

```sh
python play.py /path/to/practice-source yellow-kit /path/to/sdcp-contest.ipynb release-game a
python play.py /path/to/practice-source yellow-kit first.ipynb prototype-game a --first-answer
```

The game artwork and code are by Sergio Soriano. [Upstream license](upstream-LICENSE)
