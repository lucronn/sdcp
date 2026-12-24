# Why the full game clock still stops early

Both Linux machines completed the 10-minute race. The other three games reached **6 minutes 42 seconds to 8 minutes 9 seconds** before the organizer's wall-time cutoff. The player supplied an applied move for **19,693 of the 19,694 decision slots** the games reached. Another **4,298 slots** lay beyond the last simulated frame. [Original targets](registration.md) · [Eight current and eight earlier game records](results.json)

![Game time reached and independent player and organizer CPU on two native Linux workers](clocks.png)

| Ten-minute stock game | x86-64 game time | ARM64 game time | x86-64 replies / reached | ARM64 replies / reached |
| --- | ---: | ---: | ---: | ---: |
| Off Line | 600.00 s | 600.00 s | 2,999 / 2,999 | 2,999 / 2,999 |
| Blarglike | 489.00 s | 422.35 s | 2,443 / 2,444 | 2,110 / 2,110 |
| Cavebots | 473.00 s | 470.10 s | 2,364 / 2,364 | 2,349 / 2,349 |
| Asteroid Capitalist | 484.05 s | 402.35 s | 2,419 / 2,419 | 2,010 / 2,010 |

On each machine **one of four** games met the registered full-clock conditions. All eight raw scores were unavailable. The official Parquet carried a numeric 0.0 for each. Both machines rebuilt the same notebook and all 102 organizer files, ran both save layouts, and loaded one participant for the full roster with zero callback errors. There were no dropped inputs, browser restarts or input timeouts. [The full hosted run](https://github.com/lucronn/sdcp/actions/runs/51621098177) · [Frozen notebook and source](inputs.json)

## Where the CPU went

During the six games that stopped early the player averaged **0.010–0.026 CPU cores**. The organizer, including Chromium, averaged **1.78–2.38 cores**. These are separate container CPU counters. The samples covered 99.43–99.89% of logged play across the eight games, with no missing counters, restarts or gaps above ten seconds. This places the bulk of CPU consumption on the organizer side. The counter includes the browser, game and gateway and cannot isolate time in one of them. [CPU measurement and rejection conditions](cpu_windows.py) · [Outside observer](../../../../../submission-output/public-roster/hosted-linux/cpu_watch.py)

The dispatched notebook was the December 24 river release, `b17b6bc94a57`. Both hosts were pinned to it before the faster road player became the practice download. The earlier full-clock reference also qualified on one of four games per host. Each run used a separate hosted machine. [Earlier full-clock results](../../../../../submission-output/kaggle-practice/) · [Current road player's short-game qualification](../../../color-reads/learned-bounds/road-margins/)

## Reproduce the result

This directory contains both original GitHub job archives, their server digests and the report. Download the two earlier reference archives into one directory and run `python report.py EARLIER_DIRECTORY --check` with the practice Python dependencies. The report reads the actual Parquet, organizer clocks, container counters, player receipts, saved notebook and compiled-helper records. `python plot.py` draws the figure from the verified result. [Current ARM64 original](stock-aarch64.zip) · [Current x86-64 original](stock-x86_64.zip) · [GitHub artifact digests](archives.json) · [Earlier ARM64 original](https://github.com/lucronn/sdcp/releases/download/kaggle-public-games-20261224/stock-aarch64.zip) · [Earlier x86-64 original](https://github.com/lucronn/sdcp/releases/download/kaggle-public-games-20261224/stock-x86_64.zip)
