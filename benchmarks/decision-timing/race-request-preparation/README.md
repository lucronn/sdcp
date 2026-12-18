# Sending the same controls five times a second

The Off Line gateway sends a new observation and the descriptions of the available controls at every decision. Across two one-minute races, each machine delivered all 299 decisions and the car reached a pictured 349 points. The tool descriptions were identical in every saved request on both hosts. [Original Mac requests](mac-messages.tar.gz) · [Original Linux requests](linux-messages.tar.gz)

## Where the time went

| Measured in a stock practice race | Mac | Linux VM |
|---|---:|---:|
| Median request preparation | 1.58 ms | 1.52 ms |
| Median time serializing tools | 0.94 ms | 0.93 ms |
| Median time serializing the strip of pictures | 0.09 ms | 0.07 ms |
| Slowest complete preparation | 3.49 ms | 9.73 ms |

On Linux, 8.85 ms of the slowest request went into serializing tools. Garbage collection overlapped 1.28 ms of that interval. On the Mac, collection overlapped 1.83 ms of a 1.97 ms read of the observation metadata. The earlier Linux delay of 1.425 seconds did not recur. Its recording cannot identify a field. [Every timed Mac field and action](mac-fields.json.gz) · [Linux fields and actions](linux-fields.json.gz) · [Original missed decisions](../rpc-boundaries)

## Rebuilding original requests

The replay builder serializes every new game observation. It keeps the previous tools as an immutable, typed copy alongside their serialized form. An edit to the description, order, type or nested value builds a new catalog. Unsupported values go through the original client. [Builder](builder.py) · [Compatibility and ownership checks](check_client.py)

| Median calling-thread CPU | Stock | Reuse after the first call | Reduction |
|---|---:|---:|---:|
| Mac | 0.570 ms | 0.225 ms | 60.5% |
| Linux VM | 1.043 ms | 0.395 ms | 62.2% |

Each host replayed 16 actual messages in nine alternating passes. The numbers above include the cost of validating the catalog. The first call cost more with reuse. It went from 0.645 to 0.691 ms on Mac and from 1.339 to 1.565 ms on Linux. Both methods reproduced the complete original bytes every time. [Mac samples](mac-replay.json.gz) · [Linux samples](linux-replay.json.gz) · [Stock and candidate replay code](benchmark.py)

## Turning it on in real practice

I ran a stock race and a race with reuse on each host. Mac ran stock first and Linux ran reuse first. In all four races, 149 decisions arrived, the player made the same sequence of moves on identical pictures within each pair, and the racing HUD reached 169. After each game I rebuilt every request from its original input with the stock client. All 596 messages matched byte for byte. [Mac stock](mac-stock.json.gz) · [Mac reuse](mac-reuse.json.gz) · [Linux stock](linux-stock.json.gz) · [Linux reuse](linux-reuse.json.gz)

| Median in the paired live races | Mac stock | Mac reuse | Linux stock | Linux reuse |
|---|---:|---:|---:|---:|
| Gateway preparation CPU | 1.48 ms | 0.73 ms | 1.38 ms | 0.71 ms |
| Whole exchange, including the decision | 6.78 ms | 6.24 ms | 8.28 ms | 7.72 ms |

![Preparation CPU for every decision in four live races. The cached tool catalog lowers the median on both hosts.](preparation.png)

Both Mac runs saved the same final score picture. [See the 169-point finish](race-169.jpg)

The slow end did not improve in this comparison. The 95th-percentile exchange went from 7.63 to 8.86 ms on Mac and from 15.42 to 15.87 ms on Linux. There was one race in each configuration on each host. [Paired measurements](results.json)

The practice CLI uses the organizer's stock builder by default. Add `--reuse-tool-catalog` to opt in. The practice receipt records the setting. Here is a one-minute run from the contest project.

```sh
python practice_notebook.py runs/verified-notebooks/current.ipynb runs/catalog-race \
  --official /path/to/competition-data --game off_line --minutes 1 --reuse-tool-catalog
```

The switch is installed in the Mac and Linux practice runners. Both retained the same selected contest notebook. Their local test suites contained 335 and 275 tests, respectively, and both passed. Each host also passed the catalog controls, client fallback and 48 concurrent request checks. [Runner edits](stage.py) · [Mac install](mac-install.json) · [Linux install](linux-install.json) · [Mac test receipt](mac-tests.json) · [Linux test receipt](linux-tests.json)

## All four games with the installed switch

| Delivered out of 149 scheduled decisions | Mac | Linux VM |
|---|---:|---:|
| Off Line | 149 | 148 |
| Blarglike | 149 | 147 |
| Cavebots | 149 | 149 |
| Asteroid Capitalist | 149 | 149 |

The Linux racer missed frame 328 after a 150.0 ms exchange. The agent spent 4.7 ms deciding. The maze missed frame 24 after a 152.6 ms exchange, including 144.2 ms inside the agent. Another maze picture was missing at frame 220. All eight games finished. [Mac circuit](mac-circuit.json.gz) · [Linux circuit](linux-circuit.json.gz) · [Per-gap timings and acknowledgements](results.json)

I matched the first five maze pictures and moves to an earlier Linux run of the same selected notebook. On the fifth picture the earlier agent used 42.9 ms of CPU and received the next decision. This time the agent used 144.0 ms of CPU. The picture and action match gives a starting point for timing the maze reader and planner separately. [Five original JPEGs](maze-opening.tar.gz) · [Earlier selected-notebook circuit](../../cave-counter-reuse/linux/circuit.json.gz)

A fresh navigator replay returned all five recorded moves on both hosts. On the fifth picture Linux used a median 16.85 ms of CPU, including 16.82 ms inside scene reading. The live 144 ms spike did not repeat in this isolated test. [Five runs on each host and the reader breakdown](opening-profile)

## Reproduce the measurements

Run `python3 benchmarks/decision-timing/race-request-preparation/check.py` from the repository root to reconcile the game turns, original request hashes, field clocks, collection intervals and CPU samples. With the organizer kit and its dependencies installed, append `--official /path/to/competition-data` to decode and rebuild every saved request using the official serializer and the tested builder.

The field probe checks the current picture, strip of pictures, history strip, action receipt, pending program, controls and remaining observation fields. The two enclosing intervals account for constructing the complete observation and request. The trace retains the first turn, every twentieth delivered turn and the slowest preparation. [Probe](record.py) · [Receipt packer](pack.py) · [Checker](check.py)
