# Reading the same Simon board with less CPU

Across three 30-second Simon boards, the player made the same **447 moves** while decoding **228 pictures instead of 372**. CPU time inside its decisions fell **28%**, from 490 to 354 milliseconds across the three boards. [Watch the two decode counts as the board flashes](repeated-pictures.mp4#t=0.75) · [See the final timing](repeated-pictures.mp4#t=29.8)

The original reader already skipped consecutive duplicates. The trial remembers the four pad brightness readings for the last eight distinct JPEGs that fit its 32 KiB per-picture limit. When exactly the same bytes return, it uses those readings and applies the current bright and dark thresholds. The organizer still delivers each JPEG. Every camera timestamp and click receipt goes through the sequence player. The extra JPEG storage is bounded at 256 KiB per board. [Reader change](reuse.patch) · [Eviction and recalibration tests](test_reused_flash_pictures.py)

| Board | JPEG decodes, previous → trial | CPU inside 149 decisions, previous → trial |
| --- | ---: | ---: |
| A | 124 → 71 | 165.0 → 112.1 ms |
| B | 124 → 74 | 163.0 → 118.2 ms |
| C | 124 → 83 | 162.1 → 123.2 ms |

Each timing is the median of nine replays of the original 30-second native Linux camera feed. The two players alternated order on one x86-64 worker. Each incoming picture had a fresh byte object. A thread CPU clock covered each complete call to the player. Rendering and transport occur outside that call. An untimed replay also matched all 1,788 light observations and all 447 actions. [Raw per-turn timings](https://github.com/lucronn/sdcp/releases/download/reused-flash-pictures/cpu.tar.zst) · [Reproduction code](replay_cpu.py) · [Frozen thresholds](registration.md)

On the fresh board, both notebooks completed **seven rounds in 29.2 game seconds** and made the same 149 moves. The organizer ran Sergio Soriano’s original browser game with the same written start instruction as the previous three boards. Both notebooks made the same 596 moves and received the same 596 decision pictures in the four 30-second stock games. I released the new notebook after checking the four pictured outcomes, the installed suite and both Linux notebook save layouts. [Original game](https://github.com/sergiss/simon/tree/c617a162eef46b5817b7e7ed59f50ae7aefe4fab) · [Game license](../upstream-LICENSE) · [Fresh board](https://github.com/lucronn/sdcp/releases/download/reused-flash-pictures/fresh.tar.zst) · [Four-game circuit](https://github.com/lucronn/sdcp/releases/download/reused-flash-pictures/stock.tar.zst) · [Scores and original file identities](results.json) · [Native comparisons](https://github.com/lucronn/sdcp/actions/runs/51066718485) · [Independent package and saves](https://github.com/lucronn/sdcp/actions/runs/51067087128)

## Reproduce

From the public repository, use Python 3.12, a C compiler, libjpeg, patch and zstd. The verifier checks the published downloads, rebuilds both notebooks, runs their source tests, and recomputes the tables from the original files.

```sh
python -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python benchmarks/four-color-memory/repeated-views/verify_evidence.py /tmp/check-repeated-flash-pictures
```

[Download the release and original records](https://github.com/lucronn/sdcp/releases/tag/reused-flash-pictures) · [Full ten-minute test of this release](stock-clock/) · [Full ten-minute test of the preceding pictured-flash-sequences release](https://github.com/lucronn/sdcp/issues/94)
