# Letting go of old maze rooms

The maze player predicts where it can catch a moving flower. It keeps forecasts for the eight most recent rooms. In an 18-room replay, the old code held on to all 10 discarded forecasts until Python could clean them up. The fix released all 10 immediately. With Python’s cyclic garbage collector paused for measurement, the forecast code held **43% less memory on Mac and 46% less on Linux**. The player chose the same **4,000 moves** across two recorded games. I installed the change on Mac and Linux after both returned all 596 public-game replies and matched all four game outcomes. [Play the maze replay](room-memory.mp4)

The installed cache drops its least-recently-used room when a ninth arrives. A recursive scoring function kept the old room’s probability cache alive until Python collected the cycle. The new callable owns that cache and holds a weak reference on the recursive path. The last caller can still use a forecast after eviction. Letting go of that caller releases the forecast immediately on the tested CPython runtimes. [Source change](ownership.patch) · [Ownership tests](test_lifetime.py)

## Measurements

| April replay, installed → candidate | Mac | Linux |
| --- | ---: | ---: |
| Retired forecasts, cyclic collection paused | 10 → 0 | 10 → 0 |
| Retained Python allocations, MiB | 4.20 → 2.37 | 4.60 → 2.47 |
| Isolated forecast CPU, ms | 15.43 → 15.59 | 33.02 → 31.74 |
| Retired forecasts at end of isolated queries, default collector | 10 → 0 | 9 → 0 |
| Retired forecasts at end of full navigator replay, default collector | 3 → 0 | 10 → 0 |
| Peak observed at room entry during full replay, default collector | 7 → 0 | 10 → 0 |

The memory measurement covers the isolated flower calculation in a fresh Python process with collection temporarily paused. The CPU row is the median of seven alternating fresh-process pairs with normal collection. With normal collection, the old player ended the 2,000-move April replay still holding three discarded forecasts on Mac and ten on Linux. The new player ended with zero on both. The four-game check below measures actual play. [Mac samples](mac-pairs.json) · [Linux samples](linux-pairs.json) · [Thresholds posted before the trial](https://github.com/lucronn/sdcp/issues/22#issuecomment-7895920865)

The April game supplied 18 distinct pictured layouts, 48 room requests and 268 actual catch probabilities. The June check supplied 7 layouts and 246 catch probabilities in 2,000 matching decisions. Each forecast matched to the last floating-point bit. The replay uses the original opening JPEGs and the previously recorded board and counter readings. The video draws those readings and the measured Mac cache counts. [April query stream](april-11.json.gz) · [June query stream](june-08.json.gz) · [Video frame checks](video.json)

The exploratory replay originally counted 22 rooms. The 22nd appeared on the first move that differed from the historical recording. The registered April comparison stops at 2,000 matching moves and covers 18 rooms. [Replay boundaries](april-preview.json) · [Correction on the issue](https://github.com/lucronn/sdcp/issues/22#issuecomment-7896010519)

## Public practice and release

| Host | Delivered turns | Race points | Maze points | Cavebots seconds | Ship cash |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mac | 596 → 596 | 169 → 169 | 20 → 20 | 29.0 → 29.0 | 540 → 540 |
| Linux | 596 → 596 | 169 → 169 | 20 → 20 | 29.0 → 29.0 | 550 → 550 |

Each host passed its full 394-test suite. The registry receipts identify the notebook installed on each machine. [Qualification](qualification.json) · [Mac build and registry](mac-build.json) · [Linux build and registry](linux-build.json) · [Selected contest notebook](selected.ipynb)

Run `python verify.py` with Python 3.11+, NumPy, Pillow and Polars to rebuild the candidate, repeat the exact probability and lifetime checks, and reconcile the recorded public games. Run `python check_movie.py` with FFmpeg installed to check the decoded video against the original board readings. [Protocol](protocol.md) · [Lifetime measurement](measure.py) · [Full navigator observer](during_game.py)
