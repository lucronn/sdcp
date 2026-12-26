# Reading the same 2048 tile once

The 2048 player used to read the number on a tile again even when it had seen the exact same pixels. I adapted the lookup already used for ordered puzzles. The player keeps up to 64 tile images and their confirmed readings. It reuses a reading only when every RGB byte and both dimensions match. Otherwise it reads the tile, trying a wider crop if the digit is unclear. The player still checks the board geometry, animation and the last input before choosing a move. [Reader patch](reader.patch) · [Regression tests](test_merge_face_readings.py)

In the first 30-second recording, digit reads fell from **2,305 to 574**. The whole player used **2.7% less CPU on Ubuntu**. [Watch the recorded face checks](https://lucronn.github.io/sdcp/#replay-31b9cb70b04eef3b) · [Criteria registered before implementation](registration.md)

| Saved camera | Turns | Ordinary digit reads | Revised digit reads | Mac CPU saved | Ubuntu CPU saved |
| --- | ---: | ---: | ---: | ---: | ---: |
| 30-second opening | 149 | 2,305 | 574 | 3.79% | 2.74% |
| 90-second game A | 448 | 6,245 | 1,784 | 0.69% | 2.72% |
| 90-second game B | 449 | 3,729 | 1,080 | 0.79% | 2.89% |

The two notebooks gave identical answers on all **1,046** recorded organizer requests per host. On Ubuntu, all **1,285** board reads, including failed readings, matched. Each cell crop was checked for identical size, original bytes, and result in a separate instrumented run. Each CPU figure compares the median summed decision-thread time across six alternating pairs of fresh participant processes. Time spent restoring the archived requests is outside the clock. [Mac readings and medians](mac.json) · [Ubuntu readings and medians](ubuntu.json)

The timing gate required a 5% whole-player CPU reduction on two Ubuntu cameras and at most a 3% slowdown on any. This revision missed the gate and remains experimental. [Experimental notebook, source and original game records](https://github.com/lucronn/sdcp/releases/tag/reused-merge-faces) · [Selected player](https://github.com/lucronn/sdcp/releases/tag/movement-instructions)

## Fresh games

| Host and seed | Verified slides, previous / revised | Highest agreeing pictured score, previous / revised | Missed decisions, previous / revised |
| --- | ---: | ---: | ---: |
| Mac, 479420281 | 41 / 43 | 452 / 460 | 1 / 0 |
| Mac, 2451331226 | 41 / 41 | 448 / 448 | 0 / 0 |
| Ubuntu, 479420281 | 43 / 43 | 460 / 460 | 0 / 0 |
| Ubuntu, 2451331226 | 41 / 41 | 448 / 448 | 0 / 0 |

Each host played two pairs of fresh 30-second games with the organizer’s runner. Each pair used the same seed and starting board. Each verified slide required an acknowledged key and a compatible change on the pictured board. Other keys can have unresolved or different transitions. Score values are the highest corroborated by both pictured score counters. The practice gateway wrote zero to the score file. Each host report includes the missing frame numbers and all move outcome categories. [Ubuntu jobs](https://github.com/lucronn/sdcp/actions/runs/51878428988) · [Release asset checksums](archives.json)

## Reproduce

Download the selected and experimental notebooks’ matching source packages. Build the six native helpers in each installed source with the notebook’s native-helper cell. The public hosted runner stages those exact sources, downloads the pinned organizer kit and verifies the three camera archives. Run `python run.py FRESH_DIRECTORY opening`, or replace `opening` with `crowded-a`, `crowded-b`, or one of `seed-1-previous`, `seed-1-trial`, `seed-2-previous`, `seed-2-trial`. [Pinned cameras](cameras.json) · [Hosted workflow](../../../.github/workflows/measure-merge-faces.yml) · [Paired timing and cell audit](measure.py)

Each host’s readings archive contains both players’ tile readings for all three recordings and the timelines for its four fresh runs. Each fresh game also has its own organizer archive on the release. Extract the host readings and run `python evaluate.py READINGS HOST output.json` to reapply the thresholds. To recreate the film, extract the original opening camera from the URL in `cameras.json` and run `python film.py OPENING_CAMERA UBUNTU_READINGS/opening output.mp4 frames.json`.
