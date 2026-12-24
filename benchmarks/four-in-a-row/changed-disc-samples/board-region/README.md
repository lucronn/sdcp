# Read the board rectangle after finding it once

At 6.20 seconds, two of the 42 squares have changed since the previous camera reading. The player remeasured **2 squares** and reused the readings for the other **40** after comparing all their sampled RGB bytes. The green borders in the film show exactly which samples changed. [18-second replay](../../../../media/practice-demos/changed-disc-samples/read-the-board.mp4) · [Every original per-frame sample trace](https://github.com/lucronn/sdcp/releases/download/pictured-disc-samples/disc-sample-traces.tar.gz)

The first picture locates the grid in a full thumbnail. Subsequent pictures use the existing bilinear resize routine for the rectangle covering the disc centers. It retains the full thumbnail’s coordinate system and filter neighbors. A missing region or a changed aspect ratio takes the existing full-thumbnail path. The player still receives the complete JPEG. This change reduces the resized output and repeated color measurements inside the participant. The policy continues to check the board, gravity and pending drop on each turn. [Participant source patch](reader.patch) · [Exactness and fallback tests](test_disc_samples.py)

Across the original two games, **12,516 of 12,516 cell colors** matched scalar readings of the full thumbnails on both systems. Every freshly produced rectangle was also compared byte for byte to the corresponding full-thumbnail crop. All 298 original controls matched. The dashed board’s first 35 decisions produced 1.20 million thumbnail output pixels, previously 10.08 million. The canvas board’s first 15 produced 0.41 million, previously 4.05 million. [Per-board counts](pixels.json) · [Independent scalar check](../measure.py)

| Board and clock | Earlier Mac | Revised Mac | Earlier Ubuntu | Revised Ubuntu |
| --- | ---: | ---: | ---: | ---: |
| Dashed grid through the last drop | 319 ms | 228 ms | 719 ms | 375 ms |
| Canvas board through the last drop | 91 ms | 83 ms | 193 ms | 149 ms |
| Dashed grid, full round | 798 ms | 388 ms | 2,064 ms | 636 ms |
| Canvas board, full round | 238 ms | 86 ms | 676 ms | 157 ms |

These are medians from six alternating pairs per board and host, timing CPU inside the full SDK decision. Active play includes the last issued drop. First-turn CPU on Mac rose from 14.4 to 15.9 ms on the dashed board and from 17.8 to 18.0 ms on canvas. Both Linux opening medians fell slightly. The original move search received the same photographed board states and used the same budget. Separate profiling records its CPU cost. [Mac samples](mac-timing.json) · [Ubuntu samples](ubuntu-timing.json) · [Search profile](search-profile.json) · [Registered follow-up](registration.md)

To reproduce the timing panel, extract the [original paired camera archive](https://github.com/lucronn/sdcp/releases/download/pictured-winning-disc/earlier-original-games.tar.zst), install the two [pinned releases](releases.json) and their native helpers, then run the command below. The [Ubuntu driver](linux.py) stages the same public files and verifies the archive digest.

```sh
python ../measure.py panel EARLIER_SOURCE REVISED_SOURCE ORGANIZER_KIT ORIGINAL_CAMERAS --study .
```

Both releases won all three fresh live pairs. On the new 1100 × 820 board, the opening grid was 50 native pixels farther right. Both players landed 18 drops, won on frame 146 and made the same 149 decisions. Six replay pairs on this wider board put Mac decision CPU through the final drop at **305 ms before and 242 ms after**. All 6,258 cell readings matched. [Fresh live outcomes](live-results.json) · [Wider board timings](wide-timing.json) · [Wider board pixel trace](wide-pixels.json.gz) · [Original cameras and inputs for six games](https://github.com/lucronn/sdcp/releases/download/pictured-disc-samples/board-region-games.tar.zst)

The revised canvas run missed three scheduled updates after winning. Both slow requests carried an unchanged end-screen picture. The native receipts show how long the replies took. [Measured delays and registered repeat](relay-check.md)

Both timed canvas pairs subsequently won, completed all 149 decisions per run and agreed on every control. The slowest revised reply was 29.6 ms. The first run did not record the separate player and relay clocks, so the cause of its two long replies is still open. The earlier notebook remains selected for practice under the registered rule. The revised notebook is available to run. [Four repeat traces and grader](relay-check.md) · [Download the revised notebook](https://github.com/lucronn/sdcp/releases/download/pictured-disc-samples/sdcp-contest.ipynb)

On each of Mac and Ubuntu, four standard games produced the same **596 decisions and 596 camera hashes** across the two notebooks. The local development workspace rebuilt the released notebook byte for byte and passed 811 tests. Fresh installs passed 792 tests for the earlier participant and 797 for the revision. Kaggle ran the private CPU notebook with the competition input, compiled its six native helpers and wrote the ordinary placeholder save. [Qualification record](qualification.json) · [Mac results](mac-stock.json) · [Ubuntu results and both save layouts](ubuntu-stock.json) · [GitHub run](https://github.com/lucronn/sdcp/actions/runs/51601571492) · [Kaggle receipt](kaggle-save.json) · [Archive downloads and checksums](archives.json)
