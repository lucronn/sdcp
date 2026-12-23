# Why was a color puzzle looking for an airplane?

The shortcut missed its 25% CPU target on both Linux boards. The old path called the flight handler 149 times per game, but decoded **zero** flight pictures. Both versions still requested all 149 board thumbnails. In a fresh game on Ubuntu, all 149 controls and 596 camera frames matched. Both scored 27. Median time from request to reply was **5.074 ms** for the original, **5.079 ms** for the trial. The original steering notebook remains selected. [Native clocks and moves](results.json) · [Original Ubuntu cameras and both trial files](https://github.com/lucronn/sdcp/releases/tag/rotating-puzzle-dispatch-trial)

| Host and recorded board | Original CPU per episode | Direct dispatch CPU per episode |
| --- | ---: | ---: |
| Mac, December | 171.3 ms | 169.2 ms |
| Mac, March | 162.6 ms | 169.6 ms |
| Ubuntu, December | 335.9 ms | 434.1 ms |
| Ubuntu, March | 326.8 ms | 424.5 ms |

Each entry is the median of eight passes through 149 original decisions. The participants used separate processes and alternated which ran first. In the fresh March game the participant used 2.714 and 2.703 ms of CPU per median decision respectively. The replay timings and the live gateway readings measure different runs. [Every Mac timing pass](mac-cpu.json) · [Every Ubuntu timing pass](ubuntu-cpu.json) · [Flight and board image calls](image-calls-release.json)

## Registered timing trial

The original puzzle notebook asked its flight handler about each of the 149 March decisions. The handler checks the controls before requesting flight pixels. This trial sends a documented rotating puzzle directly to its board reader. The timing receipts use `flight_scans` for the number of calls to the handler. A separate counter measures whether it actually invokes the flight image reader. [Participant change](player.patch) · [Image-read counters](image_calls.py) · [Frozen notebook identities](builds.json)

Replay the original December and March Mac camera streams. Time the actual participant decision on Mac and Ubuntu. Alternate which participant runs first, prepare input before each timed episode, and report the first decision separately. Require identical decisions, no flight scans on either board and at least 25% lower median CPU per 149-decision episode on both Ubuntu boards. Keep the slow result if the change misses that mark.
