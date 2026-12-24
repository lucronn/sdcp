# Read the board rectangle after finding it once

At 6.20 seconds, the camera shows two newly placed discs. The player remeasured **2 squares** and reused the readings for the other **40** after comparing all their sampled RGB bytes. The green borders in the film show exactly which samples changed. [18-second replay](../../../../media/practice-demos/changed-disc-samples/read-the-board.mp4) · [Every original per-frame sample trace](https://github.com/lucronn/sdcp/releases/download/pictured-disc-samples/disc-sample-traces.tar.gz)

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
