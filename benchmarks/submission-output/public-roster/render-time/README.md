# Running the contest maze on its own VPS worker

The same 30-second maze took about **90 wall seconds on the desktop guest and 54 on the separate contest worker**. The two paired reductions were **39% and 41%**. Every run saw the same opening picture, reached 35 points and recorded zero player errors, refusals or drops. [Recalculated results](results.json) · [Both running machines and software identities](machines.json)

![Time taken to play thirty seconds in each of the four maze runs](maze-times.jpg)

| Run | Elapsed | Browser advancing frames | Waiting for pictures | Player callbacks | Replies out of 149 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Desktop 1 | 89.6 s | 17.4 s | 70.7 s | 3.4 s | 149 |
| Worker 1 | 54.4 s | 13.1 s | 40.3 s | 2.1 s | 148 |
| Worker 2 | 53.3 s | 12.9 s | 39.4 s | 1.8 s | 149 |
| Desktop 2 | 90.7 s | 18.2 s | 71.0 s | 4.0 s | 146 |

The largest measured reduction was the time waiting for frame pictures, down **30.4 and 31.6 seconds**. Most callback time overlapped rendering. Both environments used the same Chromium build and software renderer. The desktop guest used a 7.3.8 Debian kernel and 6 GiB of RAM. The separate guest used kernel 7.3.5 and 1.5 GiB. The comparison measures the combined worker configuration. [Desktop 1](desktop-1.tar.xz) · [Worker 1](worker-1.tar.xz) · [Worker 2](worker-2.tar.xz) · [Desktop 2](desktop-2.tar.xz)

## What happened over four full-length games

A follow-up ran Cavebots first on a fresh worker. Its browser stalled again, and the game clock reached 3:48.65. In the minute before the relaunch the guest recorded 45.9 seconds of I/O stalls. [See the guest pressure during the solo game](cave-worker/)

The separate worker gained **63 seconds of game time across the four games**. Racing finished on both machines. The maze gained 3:02 and flight gained 2:31. Cavebots lost 4:30. The new run lasted 64.2 wall minutes, including the organizer's second Cavebots attempt. Each game had a ten-minute target. [Recalculated comparison](full.json) · [Original worker outputs](worker-stock/) · [Original desktop outputs](../linux/)

| Game | Desktop game clock | Worker game clock | Worker replies / turns reached |
| --- | ---: | ---: | ---: |
| Off Line | 10:00.0 | 10:00.0 | 2,999 / 2,999 |
| Blarglike | 4:35.5 | 7:37.8 | 2,287 / 2,288 |
| Cavebots | 4:41.5 | 0:11.65 | 3 / 58 |
| Asteroid Capitalist | 4:57.3 | 7:27.85 | 2,235 / 2,239 |

Cavebots logged six browser relaunches across two attempts. The first attempt failed after the browser stopped producing frames. The organizer reported the second as `ok` with three applied replies and two dropped inputs. A three-second host sample during those restarts recorded zero new out-of-memory kills or major faults. It cannot identify what stalled inside the guest. [Organizer's log](worker-stock/gateway/process.log) · [Original game counters](worker-stock/gateway/gga_run_details.json) · [Host sample](cave-restarts-memory.json)

One notebook served all four games. Its log contained zero callback errors. The games counted 7,524 replies in 7,584 turns reached, and 4,412 of the 11,996 scheduled turns went unplayed. All four raw score readings were missing. Run `python compare_stock.py` with Pillow, NumPy and Polars to recheck the two original runs. The practice command can now time the frames and player separately. [Practice command and original short runs](practice/)

The four-CPU desktop VM reached 4:35.5 in the original ten-minute maze. This comparison keeps the desktop live and runs the same software-rendered game on a separate four-vCPU KVM guest on the same eight-CPU VPS. The contest worker boots an immutable Debian image with 1.5 GiB of memory, a read-only SquashFS software disk, a 1 GiB sparse work disk, virtio-2d and no external network adapter. [Original cutoff](../linux/gateway/gga_run_details.json) · [Plan recorded before the first game](https://github.com/lucronn/sdcp/issues/49#issuecomment-7876344425)

I stopped a 6 GiB worker during setup before it played a game. The QEMU service account reached its existing 8 GiB memory-high threshold. Its counters recorded 247 high events and 728 major faults in three seconds. The live desktop timed out once and answered again after I stopped that worker. In the subsequent three-second sample, its Chromium processes used 2.95 of the desktop's four virtual CPUs. [Memory readings](first-setup-memory.json) · [Desktop CPU sample](desktop-idle.json) · [Setup change recorded before the worker played](https://github.com/lucronn/sdcp/issues/49#issuecomment-7876500633)

## What the clocks measure

Each maze runs for 30 game seconds. The organizer advances 600 pictured frames at 20 frames per game second. The evaluator records the elapsed time to advance each frame and then wait for its picture. The notebook's normal practice timer records the entry and return of each player callback on the machine's monotonic clock. The checker joins the callback to its gateway request by session and frame, checks the original best-score JPEG, and calculates the intersection of frame and callback intervals. Callback time can overlap the browser's work. [Frame timer](measure.py) · [Independent checker](compare.py)

## Reproduce the comparison

Run `python compare.py` from this directory with Pillow, NumPy and Polars. For one archived run, pass `--run desktop-1.tar.xz`. `python figure.py` draws the comparison from the retained games.

For fresh runs, use the paths in `capture.sh` and `worker.sh` for the Linux practice checkout and its installed browsers. From the existing desktop guest run the capture first, then run it a second time after both worker games. Each output directory must be new.

```sh
sh capture.sh PROJECT SELECTED_NOTEBOOK NEW_RUN
```

On the KVM host, prepare an empty directory with `input` and `output` subdirectories owned by its QEMU service account. Place `measure.py`, `capture.sh`, `worker.sh`, the [archived launcher](../rehearse-20261219.py) copied as `rehearse.py`, and `../retain.py` under `input`. Write the notebook’s 64-character SHA-256 in `input/notebook.sha256`. Run the first command on the desktop guest and stream its standard output to the second command in the new worker directory on the host. The packaged software stays on the VPS.

```sh
python3 bundle.py PROJECT SELECTED_NOTEBOOK BROWSER_DIRECTORY
mksquashfs - runtime.sqfs -tar -noappend -comp zstd -Xcompression-level 2 -processors 1 -mem 64M
bash launch.sh DEBIAN_BASE_QCOW2 NEW_WORKER_DIRECTORY
```

The launch uses the unmodified base image and a fresh overlay. Each worker maze writes its compact archive under `output`. With the four archives in this directory, run the comparison. Placing an empty `run-stock` file under the worker’s read-only input share starts both saves and the complete public schedule after the short mazes. Placing `stop` there ends the worker after the short games. Keep the stock receipt and worker exit status before reclaiming the temporary disks.
