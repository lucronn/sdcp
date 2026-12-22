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
