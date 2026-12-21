# The downloaded racing notebook on the Linux contest clock

I downloaded the racing release, rebuilt its 18-cell notebook byte for byte, and ran both save layouts and the organizer's four public games. One participant served **11,888 of 11,996** scheduled replies in **39 minutes 38.7 seconds** of game time. The gateway ran for 49 minutes 26 seconds on a six-vCPU Debian ARM64 guest with 5 GiB of RAM.

**Two of four games met every registered condition.** Off Line and Cavebots passed. Blarglike reached ten minutes and returned all 2,999 replies, but its picture counter recorded 11,999 of 12,000 frames and one slow draw. Asteroid Capitalist stopped 21.3 game seconds early. Both saves produced the expected single placeholder row. The participant logged zero callback errors. The organizer recorded zero refused or dropped replies, input timeouts, browser restarts or game retries. [Original guest files](linux-originals.tar.gz) · [Verified results](results.json) · [Tested notebook](https://github.com/lucronn/sdcp/releases/tag/bounded-racing-car-search)

| Game | Game seconds out of 600 | Replies applied out of 2,999 | Frames drawn out of 12,000 | Organizer wall seconds |
|---|---:|---:|---:|---:|
| Off Line | 600 | 2,999 | 12,000 | 616.3 |
| Blarglike | 600 | 2,999 | 11,999 | 771.8 |
| Cavebots | 600 | 2,998 | 12,000 | 764.4 |
| Asteroid Capitalist | 578.7 | 2,892 | 11,574 | 810.4 |

Cavebots recorded one decision behind schedule and still met the 99% reply threshold. The last game's log lists 2,893 steps and its cadence counter lists 2,892 applied replies. All four raw score readings were null and all four public Parquet scores were 0.0.

## Which process used the CPU

In the last game, Chrome's software graphics process averaged **1.527 cores** and the contestant averaged **0.013 cores**. The whole guest averaged 2.07 busy cores. The Mac host had ten logical CPUs. Its one-minute load ranged from 6.55 to 18.83 during this game. These are observations from one run on a shared host. [Host profile](host.json) · [Host load and power log](power.jsonl)

![Average CPU cores used by the contest notebook, Chrome and the other launcher processes during four Linux games](cpu-cores.png)

| Game | Notebook cores | Chrome renderer cores | Chrome GPU process cores | Whole guest busy cores | Observed wall time |
|---|---:|---:|---:|---:|---:|
| Off Line | 0.018 | 0.318 | 0.040 | 0.71 | 99.32% |
| Blarglike | 0.033 | 0.435 | 1.620 | 2.67 | 99.53% |
| Cavebots | 0.014 | 0.090 | 2.176 | 2.79 | 99.71% |
| Asteroid Capitalist | 0.013 | 0.115 | 1.527 | 2.07 | 99.60% |

The observer took 991 samples over 49 minutes 30.6 seconds, with zero sampling errors. Its own process clock advanced 4.023 CPU seconds. Each game met the separate requirements for CPU coverage, sampling gaps and process sightings. The 198 host power observations all reported AC. The original guest archive is 56,680 bytes.

## Three runs of the last game

All three releases drew seed 708411611 on the six-vCPU guest profile. The previous notebook stopped at 568.85 game seconds. The current notebook reached 578.7. The current browser had 794.1 active seconds after loading and the stop reserve. To finish 600 game seconds in that window, it needed 0.756 game seconds per real second. It advanced at 0.729. That leaves a **3.68%** rate increase to reach the deadline at the measured load time. Only this latest run includes per-process CPU observations. [Earlier completed run](../../../card-pairs/linux-release/powered-repeat/) · [Previous cutoff](../../../numbered-tiles/portable-digits/browser-regular/stock-run/)

| Notebook on the final game | Game seconds | Active real seconds used | Active real seconds available | Game seconds per active real second |
|---|---:|---:|---:|---:|
| AC-powered card release (`183308aa`) | 600 | 787 | 794.4 | 0.762 |
| Portable digit release (`0e12b554`) | 568.85 | 794.5 | 794.5 | 0.716 |
| Downloaded racing release (`0bbab79b`) | 578.7 | 794.1 | 794.1 | 0.729 |

## What the clocks measure

The organizer keeps 30 seconds of its 840-second wall allowance for stopping the game. Loading also comes out of that allowance. With a 15.5-second load, the browser gets 794.5 real seconds to advance the game by 600 seconds. The distributed clock code matches the pinned public source byte for byte. [Organizer timer](https://github.com/YohanJaya/generalist-gaming-agent/blob/f610df2b725f7e4cbb3c44183455a10e7abed0c7/gga/game.py#L232-L270)

Every three seconds, a separate guest process reads Linux CPU counters and the stock organizer's game-start and finish messages. It sums user and system CPU ticks for launch descendants present at both ends of the interval. The per-process totals are lower bounds because short-lived processes can fall between reads. The averages include loading and come from intervals entirely inside one game's window. One average core means one CPU second used per real second. Chrome's GPU process runs software rendering on this guest. The whole-guest measurement also includes the observer and other guest processes. [Sampler](observe.py) · [Window calculation](summarize_cpu.py)

The notebook sees the original contest inputs. The observer, host power log and scoring checks run outside the participant. The first attempt is retained even if a deadline is missed. The two save files, gateway score file and individual game clocks come from the organizer. [Registered criteria](https://github.com/lucronn/sdcp/issues/94#issuecomment-7924936059) · [Original guest files](linux-originals.tar.gz)

Kaggle uses a notebook save to produce the placeholder file. Submitting that saved version starts its separate 32-game evaluation. [Competition notebook instructions](https://www.kaggle.com/competitions/generalist-gaming-agent/data)

## Reproduce the checks

From the public repository root, use Python 3.12 or newer.

```sh
python -m pip install polars==2.2.0 nbformat==5.10.4
study=benchmarks/racing-health/car-ink-bounds/stock-linux
python -m unittest discover -s "$study" -p 'test_*.py'
python "$study/check.py" "$study" .
```

The verifier rebuilds the notebook from its frozen release source, validates the Jupyter notebook format, checks both Parquet saves and all four stock score rows, and recalculates the CPU averages and wall budgets. To check the clock formula against a local copy of the official kit, add `--clock-source /path/to/gga/game.py`. To render the chart, install Matplotlib and run `python "$study/plot_clocks.py" "$study/results.json" cpu-cores.png`.

For a fresh rehearsal, prepare the six-vCPU Debian ARM64 guest and copy the stock capture, retention and rehearsal scripts into a new directory using the original setup instructions. Put the downloaded notebook there as `current.ipynb`. Copy `observe.py`, `run_first.py` and `inputs.json` from this study beside it. Run `.venv/bin/python run_first.py run`. This writes the sample log and packages the original guest evidence. The Mac's power observations for the published attempt are available separately. [Guest setup](../../../submission-output/public-roster/owned-reader/arm-linux/#reproduce-the-comparison) · [Tested download](https://github.com/lucronn/sdcp/releases/tag/bounded-racing-car-search) · [Host observations](power.jsonl)
