# Seven libraries and one finish on each host

Both Linux hosts compiled **all seven native libraries**. Off Line completed ten minutes on both. Blarglike, Cavebots and Asteroid Capitalist ran out of wall time on both. That makes **one of four games qualified per host**. I’m keeping the full-clock issue open. [First run](https://github.com/lucronn/sdcp/actions/runs/52118338176) · [Test plan](registration.md) · [Issue 94](https://github.com/lucronn/sdcp/issues/94)

![Minutes completed in each game and average CPU use for the participant and organizer on both Linux machines](clocks.png)

| Game | x86-64 seconds | ARM64 seconds | x86-64 applied / reached | ARM64 applied / reached |
| --- | ---: | ---: | ---: | ---: |
| Off Line | 600.00 | 600.00 | 2,999 / 2,999 | 2,999 / 2,999 |
| Blarglike | 308.25 | 416.65 | 1,540 / 1,540 | 2,082 / 2,082 |
| Cavebots | 331.40 | 469.20 | 1,655 / 1,656 | 2,344 / 2,345 |
| Asteroid Capitalist | 341.05 | 402.15 | 1,704 / 1,704 | 2,009 / 2,009 |

## Where the missing moves went

The eight schedules allowed 23,992 moves. The games stopped before **6,658** of those moves could take effect. Of the remaining 17,334 opportunities, **17,332** got an applied reply. Each Cavebots run ended one short. All eight had zero callback errors, refusals, drops, input timeouts, retries and browser relaunches. [Per-game clocks and deliveries](results.json)

The organizer can ask for a move just before the game stops. Counting opportunities to request a move gives 17,338. The gateway recorded 17,336 predictions, including four with no following application recorded. The application count above uses the reached game clock. Each ten-minute game needs at least 99% of the **full** 2,999, all 12,000 drawn frames and a clean clock. [Timing rules](../../../submission-output/submission_output.py) · [Counting application slots](../../../pictured-minefield/responsive-grid/stock-clock/cadence.py)

During the six shortened games SDCP used an average of **0.010–0.023 CPU cores** per game. The organizer, including the browser, averaged **1.80–2.60 cores**. The measurements covered at least 99.4% of every game on both hosts. They combine browser, game and gateway costs. I can’t tell from those totals which part limited the clock. [Counter collection](../../../submission-output/public-roster/hosted-linux/cpu_watch.py) · [Coverage checks](../../../moving-lanes/transfer/departure-window/selection/stock-clock/cpu_windows.py)

The [earlier six-library rehearsal](../../../moving-lanes/transfer/departure-window/selection/stock-clock/README.md) also finished one of four games on each host. Total simulated time fell from 2,046.05 to 1,580.70 seconds on x86-64 and from 1,894.80 to 1,888.00 on ARM64. The two releases used different hosted machines and images. The seeds and browser digests matched within each architecture. This comparison can’t isolate the effect of a code change.

## What actually built

I pinned [the selected player](../selection.json) and checked all 102 organizer files, including 62 game assets. Both hosts rebuilt the same notebook and source. Each save layout produced its single placeholder row. Each participant loaded one agent and produced four Parquet rows. All eight raw scores were unavailable and the saved score fields were 0.0. [Release and required helpers](inputs.json) · [Notebook build receipt](../package.json)

The earlier environment requested a C compiler and checked for six libraries. The sliding-puzzle solver uses C++17. I added the C++ compiler and took the required names from the verified notebook’s build cell. Both save layouts and the participant reported the same seven names. The verifier checked every participant binary against the host architecture. I also tested older archives with the seventh helper required. Both failed that check and passed under their original six-helper requirements. [Build image](../../../submission-output/public-roster/hosted-linux/Dockerfile) · [Release pinning](../../../submission-output/public-roster/hosted-linux/resolve_release.py) · [Archive verifier](../../../submission-output/public-roster/hosted-linux/check.py)

## Reproduce the measurements

The original [x86-64 archive](stock-x86_64.zip) and [ARM64 archive](stock-aarch64.zip) match their [GitHub digests](archives.json). From this directory in a full checkout, use the [practice dependencies](../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt) and run `python -B report.py --check`. The [report](report.py) compares the original Parquet, raw organizer details, player receipts, helper binaries’ recorded hashes and CPU samples across both current and both previous archives.

To redraw the figure with Matplotlib, run the following from this directory.

```sh
python -B - <<'PY'
from pathlib import Path
from runpy import run_path
import json
data = json.loads(Path("results.json").read_bytes())
draw = run_path("../../../moving-lanes/transfer/departure-window/selection/stock-clock/plot.py")["plot"]
draw({arch: pair["current"] for arch, pair in data.items()}, Path("clocks.png"))
PY
```
