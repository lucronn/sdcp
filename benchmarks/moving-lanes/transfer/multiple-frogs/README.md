# Four frogs home on the same traffic

On the same 90-second Frogger practice course, both notebooks got the first frog home at 26.8 seconds. The earlier notebook then mistook the frog at the bridge and the frog at the start for two possible players. It made no more moves. The revision reads the occupied bays first, finds the frog still on the course and steers toward an empty bay. [Watch the synchronized excerpts](four-frogs-home.mp4) · [Fourth landing in the original camera](four-home.jpg)

| March practice game | Earlier player | Revised player |
| --- | ---: | ---: |
| Bays occupied at 90 seconds | 1 of 5 | 4 of 5 |
| Confirmed arrivals, seconds | 26.8 | 26.8, 34.6, 69.8, 79.8 |
| Decisions returned | 449 of 449 | 449 of 449 |
| Refused actions or callback errors | 0 | 0 |

The first 329-frame crossing was identical. The next three arrivals each have an unbroken camera track through all eleven rows, ending with a frog in a new bay and the next frog on the starting bank. The leftmost bay was still open when the clock ran out. The movie keeps both clocks synchronized and runs each of its three excerpts at real speed. [Earlier scorecard](old-march-90.json) · [Revised scorecard](new-march-90.json) · [Camera referee](score.py)

The revision passed 639 source tests. It made the same 298 decisions on the two earlier monochrome recordings. The first decision it changed on the March recording was to move right at 27.0 seconds. The source patch rebuilds the exact practice notebook from the combined Minesweeper release. Its SHA-256 is `606f0474e4accfd4213e1a177a0223f3d48c4cf753783e0caec575198125bda3`. [Reader and tests](reader.patch) · [Release source](https://github.com/lucronn/sdcp/releases/download/combined-minefield-reader/practice-source.tar.gz) · [Fresh-course registration](https://github.com/lucronn/sdcp/issues/143#issuecomment-7965723924)

The four-frog notebook also played the four standard 30-second games on Ubuntu 24.04. It matched the selected release on all 596 controls and all 596 pictures. Both save layouts passed, along with the release’s 628 tests and the candidate’s 639. The check was repeated after downloading the public archive. [Scorecards](native-stock.json) · [Originals](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/four-frog-stock-ubuntu.tar.zst) · [Archive checksum](native-stock-archive.json) · [Hosted run](https://github.com/lucronn/sdcp/actions/runs/51156833142)

## The fresh course

The same two notebooks played a new 90-second course. All four road lanes looked different before the first move. Both players reached river lane four and finished with **0 of 5 bays**. The earlier player received 448 of 449 turns. The revision answered all 449 and skipped its extra turn at 82.8 seconds. All 448 shared decisions and all 1,792 shared camera pictures were identical. The camera shows *Game Over* at 83.05 seconds. [Earlier scorecard](old-may-90.json) · [Revised scorecard](new-may-90.json) · [Original game-over picture](fresh-game-over.jpg)

The archive contains both notebooks, the four original organizer reports, Parquet outputs, controls, and every delivered camera picture. After extracting it, run the following command from this directory with Python 3.12, NumPy and Pillow. [Download the four games](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/multiple-frogs-90s.tar.zst) · [Size and SHA-256](archive.json)

```sh
python pairs.py /path/to/extracted-archive --check paired-results.json
```
