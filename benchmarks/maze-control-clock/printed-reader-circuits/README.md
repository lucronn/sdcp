# Where the maze lost two turns

Both downloads chose the down arrow on exactly the same picture. The default answered in 7 ms. The menu reader answered in 175 ms and missed the next turn. By frame 156 their camera pictures and moves differed. The original game ended 20–16. [Watch the annotated game frames](https://lucronn.github.io/sdcp/#replay-2ea59bd59512beba) · [Every original interval](original.json)

The practice runner now reconciles missed turns after each game. It matches each receipt to the decision thread and the gateway, checks their monotonic timestamps, then computes each missed turn's deadline from the organizer's frame rate and handout range. Missing or inconsistent evidence stays unattributed. The change lives in the practice runner. The competition notebook rebuilt byte for byte. [Source patch](practice-report.patch) · [Installable practice source](https://github.com/lucronn/sdcp/releases/download/mac-stock-clock-comparison/practice-source.tar.gz)

| Decision frame | Missed frames | Exchange, ms | Outside callback, ms | Decision thread CPU, ms |
| ---: | :--- | ---: | ---: | ---: |
| 148 | 152 | 174.8 | 40.6 | 16.3 |
| 280 | 284 | 181.7 | 114.6 | 27.0 |
| 460 | 464 | 153.7 | 21.5 | 18.2 |
| 552 | 556, 560 | 463.2 | 254.3 | 17.1 |

At frame 552, the first missed turn was due in 150 ms and the second in 350 ms. The exchange alone took 463 ms. Subtract the 17 ms spent on the decision thread and 446 ms remain. Across the original five missed turns, this arithmetic still put four past their deadlines with every other interval held fixed. The clocks cannot distinguish waiting for another thread from I/O, scheduling or work elsewhere. [Original candidate circuit](https://github.com/lucronn/sdcp/releases/download/printed-menu-regions/mac-stock.tar.gz) · [Original default circuit](https://github.com/lucronn/sdcp/releases/download/recurring-color-readings/mac-stock.tar.gz)

## Two fresh pairs

The order and passing rule were published before play. Each player used its own verified public notebook and the same organizer, seed, camera size and launcher. Every entry went through the stock comparator. A matching game requires 149 decisions, matching pictures, moves, score and clean acknowledgments.

| Fresh Mac run, in order | Maze points | Maze turns | All turns | Games matching reference |
| --- | ---: | ---: | ---: | ---: |
| A · default first | 20 | 149/149 | 595/596 | 3/4 |
| A · menu reader second | 20 | 149/149 | 596/596 | 4/4 |
| B · menu reader first | 20 | 149/149 | 596/596 | 4/4 |
| B · default second | 20 | 149/149 | 596/596 | 4/4 |

Comparing the two downloads directly, 3/4 games matched in pair A and 4/4 in pair B. Full circuits matched the original in 3/4 fresh runs. The menu reader matched all four reference games in both of its runs. The default player missed race frame 172 in pair A and still scored 168 points. The registered test required all four runs to match, so the current download stays on recurring color readings. [Registered design](registration.md) · [Scores, missed frames and first differences](results.json) · [All archived runs](https://github.com/lucronn/sdcp/releases/tag/mac-stock-clock-comparison)

## Calibration and reproduction

On Ubuntu, the ordinary race ran once without a pause and once with a deliberate 450 ms sleep in each of two places. The report measured 450.5 ms preparing the first delayed request, and 452.5 ms inside the other decision with 2.5 ms of decision-thread CPU. The installed archive compiled six native helpers and passed 904 tests. An initial collector stopped after looking in the wrong evidence directory. On the first full calibration the race had already drawn all four missed decision frames by the time the two replies arrived, so the earlier report discarded both stage measurements. Its clock-only calibration target failed. The revised report retains measured stages and distinguishes already-drawn turns from those that have a bounded wall-clock deadline. The original clock-only target is still scored separately in the JSON. [First complete attempt](https://github.com/lucronn/sdcp/releases/download/mac-stock-clock-comparison/ubuntu-rendered-before.tar.gz). [Calibration](calibration.json) · [Installation](package.json) · [Ubuntu job](https://github.com/lucronn/sdcp/actions/runs/51725063593)

Use Python 3.12 with the organizer's [pinned environment](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), Chromium and the native English text reader. Run `python build.py PARENT_SOURCE KIT OUT` from this directory with the [original menu source](https://github.com/lucronn/sdcp/releases/download/printed-menu-regions/practice-source.tar.gz). To analyze the published attempts, put the four new Mac archives and machine.json in one directory. Run `python analyze.py ORIGINAL_DEFAULT ORIGINAL_MENU OUT/installed REPORT_DIR --runs RUNS_DIR`. To play fresh circuits, `python circuits.py NEW_DIR STAGED_DEFAULT STAGED_MENU KIT ORIGINAL_INSTALLED` checks both public notebooks and all 102 organizer files before play. Run `python verify_calibration.py EVIDENCE_DIR` on the Ubuntu archive with practice-source.tar.gz alongside calibration.json to independently reproduce the reports and notebook digest. Render the film with `python film.py opening-pictures.tar.gz output.mp4`. [Download files](https://github.com/lucronn/sdcp/releases/tag/mac-stock-clock-comparison) · [File digests](archives.json)
