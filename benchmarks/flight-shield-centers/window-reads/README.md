# Checking shields without making 17,513 image crops

A shield is a small white icon. The installed flight player made separate image crops to compare its color with nearby pixels. On 447 Mac playfield frames it made **17,513 crops** inside that check. The new reader examined the same pixels directly and made **zero**. Both readers saw shields on the same 28 playfield frames. [Watch the 12-second replay](checking-a-shield.mp4) · [Crop counts](crop-counts.json)

| Measured CPU per frame | Mac installed | Mac direct | Linux installed | Linux direct |
| --- | ---: | ---: | ---: | ---: |
| Shield check | 80.5 µs | 17.6 µs | 166.1 µs | 40.8 µs |
| Current-picture decision, including JPEG decoding | 854.0 µs | 800.0 µs | 1,917.2 µs | 1,752.0 µs |

The median paired CPU reduction for the complete current-picture decision was **6.5% on Mac** and **9.0% on Debian**. The shield check alone used **78.1% and 75.8% less CPU**. These are calling-thread measurements across twelve alternating pairs over 449 original frames on each host. They include the same two menu frames when timing the isolated reader. The crop count covers actual playfield frames, where the notebook calls the shield reader during play.

All 898 shield sets, movement keys, pointer positions and decision reasons matched. Turning off the new optional helper also reproduced them all. Both hosts built notebook `d08e6569` and passed all 410 source tests. I installed this notebook on Mac and the Debian guest after the four-game and stock checks. [Mac timings](mac-timing.json) · [Debian timings](linux-timing.json) · [Implementation and regression tests](reader.patch) · [Registered conditions](https://github.com/lucronn/sdcp/issues/69)

## Four-game release check

The trial answered **596 of 596 turns on each host**. On each machine, all 596 pictures and full input requests matched its installed baseline across racing, maze, mining and flight. The scores matched as well. On Debian the notebook also saved successfully in both organizer layouts, and the stock gateway accepted all 29 replies in a six-second race. The Mac editable source rebuilt the selected notebook byte for byte and passed all 410 tests. [Release decision and outcomes](qualification.json) · [Mac installation](mac-installed.json) · [Debian installation](linux-installed.json) · [Stock organizer receipts](retained-stock/)

## Live round-trip times

I compared the 149 flight requests on each host with its earlier qualified run. Each pair had identical pictures and inputs. On Mac, the median time from the gateway preparing a request to receiving the reply fell from **3.74 to 3.21 ms**. The 95th percentile rose from **5.49 to 7.69 ms**. On Debian the median went from **13.04 to 12.89 ms**, and the 95th percentile from **26.36 to 24.52 ms**. Each notebook played one live flight per host. The twelve-pair CPU experiment above used the same photos repeatedly to isolate the reader's cost. [All live clock measurements](live-times.json) · [Mac clock records](mac-flight-clocks.jsonl.gz) · [Debian clock records](linux-flight-clocks.jsonl.gz)

## Reproduce

From the repository root, use Python 3.12, Pillow 13.0.0, NumPy 2.5.5 and a C compiler. The replay builds each notebook's embedded libraries in a separate interpreter. The check verifies the original archive's recorded game and every frame's SHA-256, then replays the two notebooks and checks the archived timing arithmetic. Omit `--check` to measure CPU on your own machine. The host option selects the photographed flight.

```sh
gh release download flight-navigation-evidence --pattern mac-navigation-pictures.tar.gz
gh release download flight-shield-recheck-evidence --pattern linux-full-pictures.tar.gz
study=benchmarks/flight-shield-centers/window-reads
parent=benchmarks/flood-input-recovery/startup/candidate.ipynb
python "$study/benchmark.py" "$parent" "$study/candidate.ipynb" mac-navigation-pictures.tar.gz --host mac --check "$study/mac-timing.json"
python "$study/benchmark.py" "$parent" "$study/candidate.ipynb" linux-full-pictures.tar.gz --host linux --check "$study/linux-timing.json"
python "$study/crop_counts.py" "$parent" "$study/candidate.ipynb" mac-navigation-pictures.tar.gz --check "$study/crop-counts.json"
```

With Polars installed, run `python benchmarks/flight-shield-centers/window-reads/qualification.py --check` to check the four-game receipts, stock organizer output and both installation records.
