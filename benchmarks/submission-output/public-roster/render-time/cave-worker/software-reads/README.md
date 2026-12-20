# Cavebots and the software disk

The VPS ran the same ten-minute Cavebots game twice. With direct reads the game clock reached **4:08** and the browser restarted twice. With host caching it reached **7:28** with zero restarts. Both runs used their 14-minute wall-clock allowance. Neither completed the ten-minute game. [Original game records with direct reads](direct-stock.tar.xz) · [Original game records with host caching](cached-stock.tar.xz)

| Measure | Direct reads | Host caching |
| --- | ---: | ---: |
| Game time | 248.05 s | 448.25 s |
| Decisions applied out of 2,999 scheduled | 1,181 | 2,235 |
| Dropped inputs / browser restarts | 1 / 2 | 0 / 0 |
| Guest reads from the software disk | 12.03 GiB | 4.44 GiB |
| Host storage reads charged to QEMU | 12.05 GiB | 0.67 GiB |

![Cumulative guest software reads and host storage reads in both Cavebots attempts](software-reads.png)

In the minute before each restart notice, the direct worker read **1.65 GiB** from the software disk. The guest's full I/O stall counter advanced by **54.3 seconds** in the first window and **53.4 seconds** in the second. During the sampled portion of the cached game, a median **9.66%** of the software image was resident in host memory. Each configuration ran once, direct first, without flushing the host cache. [Device and guest measurements](results.json)

The direct counters end when the host saw the organizer finish. The cached worker's live log missed that notice, so its counters run through guest worker exit. The original organizer archive records both outcomes, and the guest pressure sampler saw evaluation finish in both. The cached attempt missed the game target by **2:32**. The public four-game VPS qualification remains open. The [Mac practice run](mac-practice.md) covers the full ten minutes.

## Reproduce the comparison

Use the [previous offline worker](../../#reproduce-the-comparison), its immutable SquashFS software disk and the [ten-minute single-game input](../solo-schedule.tsv). Make a fresh directory for each launch and reuse the exact same guest inputs. The two workers run sequentially. They use four KVM vCPUs, 1.5 GiB of guest RAM, no network adapter and the existing SDCP service account limits. Every run starts its own notebook participant and performs both ordinary saves. [Study protocol](https://github.com/lucronn/sdcp/issues/49#issuecomment-7879183958)

Run `python prepare.py ../../launch.sh direct NEW/launch.sh` for the control. Use `cached` to allow host page caching on the read-only software drive. Run the generated launcher with the original immutable base and the fresh worker directory. Use the existing service account and slice. Place [capture_machine.py](../capture_machine.py) beside `observe.py` or add its parent directory to `PYTHONPATH`. Once QEMU opens its local socket, run `python observe.py WORKER SOFTWARE_IMAGE UNIT GATE_EVIDENCE direct` on the host, substituting `cached` for the second worker.

The observer reads QEMU's block inventory and cumulative block statistics once a second. It also checks the access flags on the open software file descriptor, the running guest's arguments, and the six predecessor gate receipts. The guest supplies its original pressure measurements. A separate host process records each QEMU unit's memory and out-of-memory counter. The stock game, notebook and organizer receive no telemetry from these readers.

Partway through the second run, `observe_cache.py` began checking which pages of the software file were resident in host memory every ten seconds. It uses Linux `mincore` without reading the mapped pages. These samples cover part of the cached run. The refault counter covers all files charged to the QEMU unit.

The game interval begins when the host first sees the organizer announce Cavebots and ends when it sees evaluation complete. The guest mirrors the organizer log about every three seconds. A relaunch window ends at the first host observation of the notice. Some device requests run concurrently, so their accumulated request times can exceed wall time. The six virtual disk counters cover block devices. The separate host-process counter includes storage reads charged to QEMU and has a different scope.

Run `python check.py` with NumPy, Pillow and Polars to recheck the original stock and device measurements. Use `python figure.py` with Matplotlib to redraw the chart. The independent [Mac practice protocol](https://github.com/lucronn/sdcp/issues/49#issuecomment-7879230349) uses the regular practice runner and a different renderer. Run `python mac_cave.py` to verify its clocks and pictured payments.
