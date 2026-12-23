# Where a game picture spends its time

On x86-64 Ubuntu, the typical maze picture took **61 ms** to get from the end of a game update to Chromium's picture timestamp. It took another **24 ms** to arrive in Python. In the space game those intervals were **54 ms** and **10 ms**. Chromium records that timestamp before it prepares and encodes the JPEG. [Watch the two games and clocks](game-picture-clocks.mp4#t=0.1) · [Chromium's capture and encoding code](https://github.com/chromium/chromium/blob/148.0.7778.96/content/browser/devtools/protocol/page_handler.cc#L1699-L1741)

## Follow one frame

The observer matched the exact JPEG object returned by the organizer to its original browser event for **2,400 of 2,400 frames**. Each diagnostic run reproduced all 596 delivered pictures, 149 decisions and 148 returned input-effect acknowledgments from the first ordinary run on its architecture. The game camera showed 20 points in Blarglike and $540 in Asteroid Capitalist. These are practice readings. The public organizer supplied no raw score and saved 0.0.

| Linux worker | Game | Game update to Chromium's stamp, median | Stamp to Python, median | Python arrival to end of picture wait, median |
| --- | --- | ---: | ---: | ---: |
| x86-64 | Blarglike | 61.0 ms | 24.1 ms | 1.5 ms |
| x86-64 | Asteroid Capitalist | 53.7 ms | 9.9 ms | 0.7 ms |
| ARM64 | Blarglike | 51.9 ms | 22.3 ms | 1.6 ms |
| ARM64 | Asteroid Capitalist | 58.5 ms | 11.3 ms | 0.8 ms |

Across the four openings, **71–84%** of the elapsed time from game update to Python receipt came before Chromium's stamp. The remaining interval includes bitmap preparation, JPEG encoding and transport. The game-update clock has millisecond resolution. The offset between the host wall and monotonic clocks varied by at most 0.04 ms during any run. [x86-64 frame clocks and controls](x86_64-events.json) · [ARM64 frame clocks and controls](aarch64-events.json) · [Measurement method](event-clocks.md)

The ten-minute organizer allows 840 real seconds, an average of 42 seconds per 30 seconds of play. Subtracting the entire stamp-to-Python interval from each diagnostic opening would still leave **45.2–52.2 seconds** if everything else took the same time. Those are estimates from the four short runs. [Full-length time budget](../../../first-person-maze/opening-bounds/stock-clock/registration.md)

## Test a different drawing schedule

On each Linux worker I played each game four times with the released notebook. The standard shell and the trial alternated order across two pairs. The trial used Chromium's `--run-all-compositor-stages-before-draw` switch. The organizer, participant, browser binary, renderer and other launch options matched within each pair. [Registered thresholds](registration.md) · [Released notebook](https://github.com/lucronn/sdcp/releases/tag/longer-corridor-first)

| Linux worker | Game | Pair A, standard → trial | Pair B, standard → trial |
| --- | --- | ---: | ---: |
| x86-64 | Blarglike | 61.3 → 61.2 s | 60.6 → 61.0 s |
| x86-64 | Asteroid Capitalist | 59.0 → 58.9 s | 58.7 → 59.0 s |
| ARM64 | Blarglike | 57.5 → 57.5 s | 56.9 → 57.4 s |
| ARM64 | Asteroid Capitalist | 58.9 → 59.0 s | 59.0 → 59.0 s |

These are real seconds to play 30 game seconds, excluding startup. All **4,768 paired pictures** and **1,192 moves** matched. The typical picture wait improved in zero of eight pairs. The largest wall-clock saving was 0.1 seconds. No pair reached the 10% thresholds, so the test stopped at 30 game seconds. The standard browser remains selected. [x86-64 comparisons](x86_64.json) · [ARM64 comparisons](aarch64.json) · [Native comparison](https://github.com/lucronn/sdcp/actions/runs/51258090742) · [Separate timestamp runs](https://github.com/lucronn/sdcp/actions/runs/51258467235)

## Reproduce the measurements

The four original Linux archives totaled 442.7 MB. The combined 46.1 MB download stores each of 920 distinct JPEGs once and restores all 3,868 original file paths byte for byte. With the pinned practice dependencies installed, run `python ../restore.py CACHE_DIRECTORY --trial draw-stages` from this directory to rebuild the contestant and reproduce both hosts’ timing and camera reports. [Original clocks, recordings and score files](https://github.com/lucronn/sdcp/releases/tag/chromium-game-picture-clocks) · [Archive digests](archives.json)
