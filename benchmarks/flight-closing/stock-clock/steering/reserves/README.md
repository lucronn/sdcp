# Counting reserve ships in the existing flight picture

The released player already reads a 200-pixel-wide image to find its ship. This optical trial tests the game’s eight reserve icons and the printed dollar sign by reading up to 51 RGB samples from that image. The native-size HUD supplies the independent comparison. [Frozen reader and thresholds](registration.md)

| Recording | Decisions | Unique pictures absent from calibration | Native readable | Matched | Blank | Different | Median on Mac |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [stock-holdout](stock-holdout.json) | 2148 | 2148 | 2139 | 2136 | 3 | 0 | 13.46 µs |
| [ubuntu-minute](ubuntu-minute.json) | 299 | 299 | 297 | 297 | 0 | 0 | 14.58 µs |
| [fresh-trial](fresh-trial.json) | 599 | 599 | 593 | 592 | 1 | 0 | 13.08 µs |
| [fresh-released](fresh-released.json) | 599 | 599 | 596 | 596 | 0 | 0 | 14.71 µs |

Each JSON lists the original JPEG hashes, times and full-size readings for every exception. The recording labelled Ubuntu was made on Ubuntu. All the optical comparisons and timings above were run on the Mac. The two fresh games share one seed and their early pictures can overlap.

Use the unpacked practice source and complete stock game from the [stock recording release](https://github.com/lucronn/sdcp/releases/tag/stock-flight-balance-pictures) and the uncompressed cases from the [six flight recordings](https://github.com/lucronn/sdcp/releases/tag/flight-visible-position-trials). Run the check from this directory.

```sh
python verify.py updated-source first-stock-flight first-stock-flight --stock-holdout
python verify.py updated-source first-stock-flight full-first
python verify.py updated-source first-stock-flight fresh-trial
python verify.py updated-source first-stock-flight fresh-released
```

## Reading the flight reserve counter in 51 pixels

The small reader matched **3,621 of 3,625** readable full-size ship counts. It left 4 blank and disagreed on 0. It returned a number on 0 of 14 menu pictures. On the Mac the extra work took a median of 13.1–14.7 microseconds per recording, after the normal steering image had been decoded. The 3,645 observations cover the stock holdout, the Ubuntu recording and both first attempts on a fresh course. The reader met the registered conditions on each source. [All four source recordings and exceptions](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/reserves/README.md) [Watch the game cameras](reserve-icons.mp4#t=0.1)
