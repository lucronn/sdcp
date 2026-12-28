# Rendering with a busy CPU

I ran the same built-in Freedoom Phase 2 replay four times, once per condition, with each measurement lasting one minute. The timer and CPU worker model two demands on a future game player. The CPU worker repeatedly hashes a 64 KiB array on virtual CPU 3. The timer requests a wake every 8 ms. Neither process plays the game.

## What the counter measures

SDCP asked the compositor for a single 128 × 128 crop at (422, 224) on the top visible surface. The compositor recorded the surface and the presentation. Each subsequent request returned the fingerprint of that same patch on the latest committed output. A heartbeat can report that output again. I counted a change only when both the output serial and the patch digest changed. The first second uses the last observation from the warm-up as its reference.

This is a lower bound. The game can move outside the patch. If a serial is missing, the checker credits at most one observed change across the gap. `skipped_fronts` counts gaps between observed serials, and `invalid` counts unsupported checks. The samples contain timestamps, hashes and counters. The hashes use a fixed crop identity within each run, so compare them only within that run.

## Recheck the results

Run `python3 check.py` from this directory with Python 3.11 or newer. It reads the [compressed samples](samples.json.gz) and compares every field against the [results](result.json). The checker uses only the standard library.

- Each `samples` row gives the committed output serial, presentation and check times in guest monotonic nanoseconds, and the patch digest. The file includes a warm-up and a short tail. The checker bins presentations in `[start_ns, stop_ns)`.
- `cpu` samples contain the first eight Linux `/proc/stat` counters per CPU. Busy time combines user, nice, system, IRQ and soft IRQ ticks. The denominator also includes idle, I/O wait and steal time. Observer time covers the reader process. Compositor work contributes to the guest totals.
- `perception` reports the extra worker's CPU time and affinity. `timer` records the scheduled and actual wake times. The 99th percentile uses nearest rank. It measures the timer alone, before any input work.

## Runtime

Linux x86-64 with QEMU 8.2.2 and KVM, 4 virtual CPUs, 2 GiB RAM, virtio 2D and a 1280 × 720 wlroots 0.20.2 headless output. Pixman and SDL rendered in software. Every run started a fresh copy of Chocolate Doom 3.1.1-1, playing `demo2` from Freedoom 0.13.0-3. Each run waited three seconds after mapping the game window, then allowed a second for the reader and workers to start. The guest was offline. [Core build and prior restore check](../phase-1.json)

Freedoom Phase 2 WAD SHA-256 `487d63ebd8a5aacbeac9a1ddf7c1ff9404440779264e4b362b4710e9b2aa34c9`. [Measurement question](https://github.com/lucronn/sdcp/issues/348)
