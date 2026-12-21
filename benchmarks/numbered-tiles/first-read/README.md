# Reading a numbered board for the first time

The trial uses the existing grayscale byte lookup while reading printed tiles. The base and the candidate receive the same original JPEG in fresh Python processes. The timed section includes decoding it, finding the board and producing the tile positions. Each notebook builds its own reference digits during the read. [Registered conditions](registration.md) · [Frozen notebook and source identities](frozen.json) · [Experiment](https://github.com/lucronn/sdcp/issues/93)

On a Mac, the base spent 52.2 ms and 75.9 ms on the first 3×3 and 4×4 reads. With references already built, the same reads took 19.6 ms and 28.4 ms. That diagnostic moved work outside the timer. The comparison measures both contestants cold. [Diagnostic observations](baseline-setup-diagnostic.json)

The candidate adds 121 notebook bytes. Two independent builds passed 494 source tests. [Source archive](practice-source.tar.gz) · [First suite](candidate-suite.txt) · [Rebuilt suite](rebuilt-suite.txt)

To repeat the Linux measurement, install Pillow 13.0.0, NumPy, a C compiler and libjpeg development headers. From this directory run the following.

```sh
python measure.py . ../portable-digits linux-readings.json
```

## First Linux result

The previous notebook and the revision both read **32 of 32 original boards** in each Linux font profile. Every generated numeric reference matched, including its bit pattern, aspect ratio and label. With the optional fonts unavailable, the revision used less CPU in all 18 paired first reads. It saved **13.53% on the 3×3 board** and **15.07% on the 4×4**. I set a 15% minimum for each board before the run. I kept the current notebook. [Original Linux measurements](linux-readings.json) · [Selection record](decision.json) · [Scored hosted run](https://github.com/lucronn/sdcp/actions/runs/50847449225)

| Linux font profile | Board | Previous CPU | Trial CPU | Previous elapsed | Trial elapsed | Paired CPU wins |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Minimal | 3×3 | 203.1 ms | 175.7 ms | 50.4 ms | 43.8 ms | 9/9 |
| Minimal | 4×4 | 277.7 ms | 235.9 ms | 71.4 ms | 59.3 ms | 9/9 |
| Ordinary | 3×3 | 270.9 ms | 235.8 ms | 69.6 ms | 59.5 ms | 9/9 |
| Ordinary | 4×4 | 291.1 ms | 280.3 ms | 96.6 ms | 81.6 ms | 7/9 |

Each time is the median of nine fresh processes. CPU time sums work across the process’s threads. Elapsed time measures how long the caller waited for the board. On the Mac with ordinary fonts the CPU savings were 13.55% and 20.05% and all positions matched. The Mac ran alongside a separate practice VM. [Mac observations](mac-readings.json) · [Recompute both hosts from the individual samples](verify_result.py)

![Nine paired cold reads on each Linux board, with medians of 203 to 176 milliseconds and 278 to 236 milliseconds of CPU.](first-read-times.png)

The first hosted launch stopped before timing because its native JPEG helper could not build. Installing the JPEG development library let both frozen notebooks compile all six helpers. The first completed timing run supplied the numbers above. [Original prerequisite failure](https://github.com/lucronn/sdcp/actions/runs/50847292693) · [Compiler dependency fix](https://github.com/lucronn/sdcp/commit/3ab592587afa3719324c35ea615a42e4b87bd7cb)
