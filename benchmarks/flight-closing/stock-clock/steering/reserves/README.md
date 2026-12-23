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

### Timing the same reserve-only read

Start with the game JPEG and the 200-pixel-wide image already decoded for steering. The full-size path reads the native 750 × 45 rectangle using the compiled JPEG helper, then executes the released HUD function through the ship count. The smaller path reads up to 51 samples from the existing image. Cash recognition is outside both timers. The native count had to match the recorded full-size count on every picture. Run order alternates by picture and reverses on the second pass. The first ten calls per pass warm both readers. Timing covers this additional observation on the Mac.

```sh
python timing.py updated-source first-stock-flight --stock-holdout
```

## Timing the flight reserve counter on the same game pictures

Across four recordings and **7,210 timed calls per reader** on the Mac, the extra work to read the reserve counter fell from a median of **0.61–0.69 ms** using the native HUD crop to **0.013–0.015 ms** using the existing steering picture. That is a **46–47×** difference for this one observation. Both timers ended as soon as the ship count was available. The reduced-image reader matched 3,621 counts and left four blank. [Median and 95th-percentile times](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/reserves/reserve-only-times.json) · [Two-order timing method](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/reserves/timing.py)
