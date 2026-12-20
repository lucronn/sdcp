# Four public games on ARM Linux

The stock organizer finished four 30-second games in **3m 20s** on a dedicated Debian ARM64 VM on an Apple M4. The same notebook and launcher took **6m 19s** on the shared x86 VPS desktop. Both runs delivered the same number of accepted controls and deliberate skips in every game. [Short run](short/) · [x86 comparison](../linux/) · [Verified results](results.json)

![Wall seconds needed to play 30 seconds in each of the four public games](roster-times.png)

| Game | x86 desktop wall seconds | ARM worker wall seconds | Replies on each host |
| --- | ---: | ---: | ---: |
| Off Line | 30.2 | 30.0 | 149 / 149 |
| Blarglike | 86.9 | 31.7 | 149 / 149 |
| Cavebots | 88.6 | 31.6 | 149 / 149 |
| Asteroid Capitalist | 82.9 | 39.2 | 149 / 149 |

The table measures the episode clock. The total also includes game startup and the organizer's load holds. The ARM worker delivered all 2,400 scheduled frames and all 596 replies, including 294 deliberate skips. Both notebook saves produced their expected placeholder. Each public score file contained four zeroes and each raw game score was null.

The ARM worker had six virtual CPUs and 5 GiB of RAM. Both hosts used Chromium 148 headless. Chromium reported SwiftShader on ARM and Mesa llvmpipe on the four-vCPU x86 desktop. Processor, renderer and workload sharing all changed together. [ARM system and browser](short/machine.json) · [Original game records](short/gateway/gga_run_details.json)

The organizer allows 840 wall seconds for 600 game seconds. The short qualification required each 30-second episode to finish within 42 wall seconds with a clean control channel and at least 99% of scheduled replies applied. All four games qualified for a full run. [Thresholds registered before play](https://github.com/lucronn/sdcp/issues/49#issuecomment-7893571062)

## Reproduce the comparison

Run `python check.py --short` from this directory with Polars installed. It reads the original Parquet and organizer JSON, matches notebook entry receipts across hosts, checks both save layouts, compares all 62 verified organizer assets and reconciles the schedule with the independent registry. Run `python plot.py` with Matplotlib to draw the short comparison.

For fresh games, create a Debian 13 ARM64 guest. This run used Lima's `debian-13` template, Apple Virtualization, six vCPUs, 5 GiB of RAM, a 10 GiB virtual disk and no host directory mounts. Install `bubblewrap gcc libc6-dev libjpeg-dev python3-venv python3-dev unzip`. In a new working directory, place the official competition ZIP at `generalist-gaming-agent.zip`, extract it into `official/` and copy the [selected notebook](../../../../racing-health/color-planes/owned/candidate.ipynb) to `current.ipynb`. Copy [rehearse.py](../../../rehearse.py), [retain.py](../../retain.py), [capture.py](capture.py) and [requirements.txt](requirements.txt) to that directory. Run the following commands in that directory.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
sudo .venv/bin/python -m playwright install-deps chromium
.venv/bin/python -m playwright install chromium --only-shell
.venv/bin/python capture.py . short
.venv/bin/python capture.py . full
```

The launcher keeps the participant on its SDK-only mount and runs each schedule in an offline namespace. It executes both save layouts before starting one participant for all four games. `capture.py` records the exit status and run time, then copies the original game, notebook and score files into a fresh proof directory.
