# Read the button before the first flash

The camera keeps running while the player reads the opening menu. If the first reply takes too long, the organizer can skip the next decision and forward older pictures in the following request. In the older notebook, one English reader checked each button at ordinary and higher contrast, one view after the other. The new notebook gives the second view its own reader. SDCP still checks the other button for a duplicate before clicking.

The green and blue bars in the film show the actual native read intervals. The menus, camera updates, and clicks came from the organizer. The last scene uses the first registered Ubuntu game pair. [Watch the 15-second trace and replay](https://lucronn.github.io/sdcp/#replay-f5f585fae4b8b27c) · [Download the notebook, source and original games](https://github.com/lucronn/sdcp/releases/tag/paired-menu-views)

![Actual time spent reading the original menu on one paired Ubuntu start](native-intervals.png)

## What the public player can do today

Two fresh downloads ran against the same organizer game, instructions, opening pixels and seed on Mac. The start buttons had new labels and a different font. The current practice download made zero clicks for 30 seconds. The experimental notebook clicked the requested button and cleared six rounds. Both received all 596 pictures. This comparison includes the earlier work on finding buttons and confirming text. The serial-versus-paired tests below isolate the change in this release. [Watch the 16-second side-by-side](https://lucronn.github.io/sdcp/#replay-01c4c704f1e4e5c0) · [Actual camera and control counts](public-game.json) · [Download both cameras](https://github.com/lucronn/sdcp/releases/download/paired-menu-views/public-game.tar.gz)

## Fresh processes, same picture

Eight paired openings on each host ran in alternating order. All four native inputs, all four native outputs and the click were identical within each pair. The new reader finished sooner in every pair on both hosts. In the Mac check a missing companion and a companion that exited mid-read both yielded the original click and withheld all twelve absent or ambiguous choices. All 895 installed tests passed. [Implementation](worker.patch) · [Fault checks](mac-recovery.json) · [Installed tests](installed-tests.txt)

| Median per fresh reader | Serial | Paired |
| --- | ---: | ---: |
| Time to locate the button on Ubuntu | 59.2 ms | 41.5 ms |
| Time spent preparing readers before the game on Ubuntu | 90.0 ms | 109.8 ms |
| Combined reader CPU on Ubuntu | 35 ms | 40 ms |
| Proportional resident memory of readers on Ubuntu | 32.1 MiB | 56.7 MiB |
| Time to locate the button on Mac | 43.0 ms | 28.7 ms |

The native calls overlapped for a median of 19.5 ms on Ubuntu. Across the separate 24-picture menu panel both players found 10 of 12 available targets and withheld all 12 ambiguous or absent choices. With the English model removed both found 2 of 12 available targets and withheld all 12 negatives. [Ubuntu calls and panel](ubuntu-readings.json) · [Mac calls and panel](mac-readings.json) · [Original menu picture](../ubuntu-opening.jpg)

## Four Ubuntu games per player

Each row used its own Ubuntu VM. Within a row the notebooks played the same seed with the same opening. A complete game required the next decision on frame 8, all 596 camera pictures, all 149 decisions and at least three camera-confirmed rounds. Median first replies were 135 and 116 ms. The serial player met the complete-game requirement 2/4 times and the paired player 2/4 times. Both players received every picture and cleared six rounds in all four runs. In the initial game and A, their frame-12 requests carried pictures 5–8. The separate duplicate-label game produced 0 and 0 clicks respectively.

| Ubuntu start | Serial read · pictures · rounds | Paired reads · pictures · rounds |
| --- | --- | --- |
| serif | 151 ms · 596/596 · 6 rounds | 139 ms · 596/596 · 6 rounds |
| repeat-a | 149 ms · 596/596 · 6 rounds | 131 ms · 596/596 · 6 rounds |
| repeat-b | 122 ms · 596/596 · 6 rounds | 102 ms · 596/596 · 6 rounds |
| repeat-c | 84 ms · 596/596 · 6 rounds | 71 ms · 596/596 · 6 rounds |

The registered target was at least three complete paired-reader games and more complete games than the serial reader. It missed that target and stays an experimental download. The missed decision is recorded separately from picture availability. All four current unique games shared the same seed, so the comparison measures timing variation across machines on one opening. [Recomputed outcomes](ubuntu-games.json) · [Clock and machine records](https://github.com/lucronn/sdcp/actions/runs/51714825031) · [Registered thresholds](registration.md)

On Mac both versions cleared six rounds on the unique menu and withheld every click on the duplicate. An independent, private Kaggle CPU save completed offline with all 30 notebook cells and six compiled helpers. [Mac games](mac-games.json) · [Kaggle save receipt](hosted.json)

## Other games and selection

The four stock games matched all 596 pictures and all 596 controls per host against the current public practice release. The two Ubuntu save layouts passed. The new notebook stays experimental because the fresh Ubuntu game comparison missed the registered repeatability requirement. The 32-episode boundary replay was not run for this release. [Mac stock games](mac-stock.json) · [Ubuntu stock games](ubuntu-stock.json) · [Selection checks](qualification.json) · [Verified release downloads](archives.json)

## Reproduce

Apply the patch to the pinned serial source and build the notebook with `build.py PARENT_SOURCE KIT OUT`. The test runner in the parent directory accepts `--paired-views`. For the game audit and timing film, set `PYTHONPATH` to the pinned organizer kit. Download the five game archives and `scores.tar.gz` from the release, unpack `scores.tar.gz` beside them, then run `audit.py ARCHIVE_DIR results.json`. To render the film, unpack `serif.tar.gz` into an empty directory and run `film.py EXTRACTED before-the-flash.mp4 trace.png`.

For the public-download comparison use the parent directory’s `public_game.py` with `--paired-views`. Unpack `public-game.tar.gz` and run `public_film.py EXTRACTED/serif the-renamed-button.mp4` to render both organizer cameras.

[Correction and verification of the organizer’s original request history](https://github.com/lucronn/sdcp/tree/main/benchmarks/four-color-memory/camera-history)
