# Cavebots with its temporary files in memory and on disk

A follow-up tested the software disk itself. The direct-read worker reached 4:08 with two browser restarts. The host-cached worker reached 7:28 with zero restarts. [Compare their disk traffic and game clocks](software-reads/)

## The stall also occurred when Cavebots played first

I ran the ten-minute target on a fresh four-core, 1.5 GiB worker with the usual memory-backed temporary directory. On the same seed that previously ended at 11.65 seconds as the third game, Cavebots reached **3:48.65** playing alone. The organizer reported one browser relaunch after 60 seconds without frames. It then hit its wall-clock limit. The game applied 1,060 replies across 1,143 turns reached, dropped one input and supplied no raw score. [Solo protocol](https://github.com/lucronn/sdcp/issues/49#issuecomment-7877667394) · [Original ten-minute attempt](memory-long.tar.xz) · [Recalculated outcome](solo.json)

![Available memory and I/O and memory stall time around the reported Cavebots browser relaunch](solo-pressure.png)

In the **59.4 seconds** before the organizer reported the relaunch, the guest recorded **45.9 seconds of I/O stalls**, **12.5 seconds of memory stalls** and **815 major page faults**. The two pressure counters can overlap. They cover the whole guest and do not identify which virtual disk or process caused a stall. Across 830 sampled seconds the guest's available memory reached a low of 37 MiB. Its out-of-memory kill counter stayed flat. [Guest and host totals](solo.json) · [Regenerate the plot](figure.py)

The corrected recorder reached the end of the evaluation and handled eight disappearing process entries. A separate host sample covered the final 475 seconds. During that window the VPS account recorded 121 memory-high events, 0.073 seconds of full memory pressure and zero out-of-memory kills. The recovered solo guest journal also contained zero matching kill, crash or hung-task messages in 1,257 entries. [Host samples](host-window.jsonl.gz) · [Solo guest journal check](solo-journal.json) · [Actual worker configuration](solo-machine.json)

## The four short games

All four stock games reached 30 seconds. Putting the gateway's temporary files on disk saved **2.4 seconds** in the first pair and cost **22.1 seconds** in the reverse pair. The disk option missed the registered 20% speed target. The standard launcher still uses tmpfs. [Comparison protocol](https://github.com/lucronn/sdcp/issues/49#issuecomment-7877567139) · [Recalculated results](results.json)

| Run order | Gateway /tmp | Wall time for 30 game seconds | Applied replies / scheduled | Peak shared memory in sampled interval |
| --- | --- | ---: | ---: | ---: |
| 1 | [tmpfs](memory-1.tar.xz) | 69.9 s | 146 / 149 | 22.9 MiB |
| 2 | [ext4](disk-1.tar.xz) | 67.5 s | 146 / 149 | 4.5 MiB |
| 3 | [ext4](disk-2.tar.xz) | 85.7 s | 148 / 149 | 4.5 MiB |
| 4 | [tmpfs](memory-2.tar.xz) | 63.6 s | 145 / 149 | 22.9 MiB |

One four-vCPU, 1.5 GiB KVM guest ran all four games in this order. Each trial started the same notebook in its own participant process, performed both ordinary saves, and used the same stock organizer, seed and software volume. The sampler read the actual browser mount type and whole-guest counters. The organizer supplied no raw score readings. [Running machine and software](machine.json) · [Check the original game outputs](check_trials.py)

The four organizer commands exited successfully. The first resource recorder stopped near the end of **each** run when Linux returned `EINVAL` for a departing Chromium process's mount namespace. It preserved 104.7–124.9 sampled seconds per game. The table's memory column covers those intervals. The worker script reported the recorder failure with exit 1. On Linux the corrected reader handled the same error from a real exited process and continued examining the surviving process. [First worker status](first-worker-exit.txt) · [Linux check](linux-departed.json) · [Updated recorder](guest_pressure.py)

The earlier full roster produced six Cavebots browser relaunches across two attempts. Its final game clock read 11.65 seconds. I recovered the original worker's journal from a read-only inspection copy of its boot disk. The recovery scanned 1,259 entries, including 679 kernel messages, and found no matching memory kill, segmentation fault or hung-task message. The journal leaves the cause of the frame stalls open. [Recovery record](prior-journal.json) · [Recovery command](read_journal.py) · [Original stock run](../worker-stock/gateway/process.log)

## Run one stock game

On the Linux contest machine, run the [public rehearsal command](../../../rehearse.py) with the contestant notebook, official dataset, Python environment, Playwright browsers and a fresh output directory.

```sh
python rehearse.py --game cavebots --minutes 0.5 NOTEBOOK PUBLIC_DATA VENV BROWSERS NEW_OUTPUT
```

Add `--gateway-disk-temp` to give only the gateway a private temporary directory on the output disk. The launcher removes that directory after the gateway exits. The ordinary short race and `--public-roster` retain their existing game selection and duration.

The persistent VPS checkout has the same launcher as `rehearse_public.py`. Its six-second Off Line run exercised the disk option through the installed command, performed both save layouts, applied 29 of 29 replies and left zero gateway temporary directories. [Installed command's original outputs](installed-race.tar.xz)

Run `python check_trials.py` here with Pillow, NumPy and Polars to recheck the four archives. `python -m unittest discover -s . -p 'test_*.py'` checks the original save, short-race and full-roster arguments and exercises cleanup after a gateway error.

Run `python check_long.py` to recheck the installed race, solo game, pressure windows and recorder outcome. On Linux, `python verify_departed.py` exercises the live and exited child processes. `python figure.py` reproduces the plot with Matplotlib.

To repeat the measurements with the corrected recorder, prepare a fresh [offline worker](../#reproduce-the-comparison) with the same software volume and account limits. In its input directory place the current `rehearse.py`, `retain.py`, `measure.py`, `capture.sh`, `guest_pressure.py` and the notebook digest in `notebook.sha256`. Copy the [four-trial schedule](short-schedule.tsv) or the [solo schedule](solo-schedule.tsv) as `schedule.tsv`. From this directory run `python build_worker.py FRESH/input/worker.sh`, then use the existing worker launcher. It publishes each completed trial as an archive in the worker's output directory.
