# Two new shuffles for the faster tile reader

Both notebooks solved two fresh Linux puzzles with the same **27 moves on the 3×3** and **94 moves on the 4×4**. I checked every move against the next picture. They finished at the same game times, 6.0 and 19.4 seconds. On the earlier timed recordings, the new reader used **18% and 33% less decision CPU**. I selected it for the practice notebook.

| Board | Notebook | Solved | Confirmed moves | Game seconds |
| --- | --- | ---: | ---: | ---: |
| 3×3 | Released | Yes | 27 | 6.0 |
| 3×3 | Exact tile reuse | Yes | 27 | 6.0 |
| 4×4 | Released | Yes | 94 | 19.4 |
| 4×4 | Exact tile reuse | Yes | 94 | 19.4 |

The CPU savings came from the earlier replay of 81 decisions. Each film below runs on the game's 5 Hz observation clock. The independent observer checked every pictured move against the next board. Each player saw the same starting picture on each board.

The hosted runner used Ubuntu 24.04.5 LTS and Chromium 148.0.7778.96. 4 of the four full source suites passed across the ordinary and font-minimal profiles. The first runner stopped during system package installation before opening either board. The measured run used the same registered shuffles and frozen notebooks. [First setup log](https://github.com/lucronn/sdcp/actions/runs/50868764700) · [Hosted games](https://github.com/lucronn/sdcp/actions/runs/50869096241)

[4×4 comparison](same-4x4.mp4) · [3×3 comparison](same-3x3.mp4) · [Original pictures, controls and process logs](linux-live.tar.gz) · [Results and release decision](results.json) · [Original CPU comparison](../)

[Download this notebook](https://github.com/lucronn/sdcp/releases/download/identical-puzzle-tiles/sdcp-contest.ipynb) · [Matching build source](../practice-source.tar.gz)
