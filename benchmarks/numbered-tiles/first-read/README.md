# Reading a numbered board for the first time

The trial uses the existing grayscale byte lookup while reading printed tiles. The base and the candidate receive the same original JPEG in fresh Python processes. The timed section includes decoding it, finding the board and producing the tile positions. Each notebook builds its own reference digits during the read. [Registered conditions](registration.md) · [Frozen notebook and source identities](frozen.json) · [Experiment](https://github.com/lucronn/sdcp/issues/93)

On a Mac, the base spent 52.2 ms and 75.9 ms on the first 3×3 and 4×4 reads. With references already built, the same reads took 19.6 ms and 28.4 ms. That diagnostic moved work outside the timer. The comparison measures both contestants cold. [Diagnostic observations](baseline-setup-diagnostic.json)

The candidate adds 121 notebook bytes. Two independent builds passed 494 source tests. [Source archive](practice-source.tar.gz) · [First suite](candidate-suite.txt) · [Rebuilt suite](rebuilt-suite.txt)

To repeat the Linux measurement, install Pillow 13.0.0, NumPy, a C compiler and libjpeg development headers. From this directory run the following.

```sh
python measure.py . ../portable-digits linux-readings.json
```
