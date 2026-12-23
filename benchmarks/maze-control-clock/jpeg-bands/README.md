# Which parts of a maze JPEG need decoding again?

The released player spent 1.706 of 2.619 profiled seconds decoding 488 February pictures. At 1600 × 1000 each picture supplies 4.8 MB of RGB. Among 105 consecutive distinct-picture pairs in the first 121 decisions, a median 21 of 63 horizontal RGB bands changed. The experiment compares the current JPEG's image coefficients and color quantizers with its predecessor before deciding which bands need fresh output. A change in chroma also invalidates the two neighboring bands.

On controlled Mac images the first picture reused zero bands, an identical picture reused all 63, a boundary change reused 59, and a new quality setting reused zero. All 19.2 MB of decoded RGB matched the full reader. Unsupported geometry and a damaged image each forced a fresh read of the next valid picture.

## Registered measurement

Compare every RGB byte on each consecutive distinct February, March and August practice picture. Use the selected full decoder as the reference. After one untimed preloaded February sequence per player, run four fresh-process pairs in alternating order on Mac and native Ubuntu. Measure process CPU per decode, total sequence CPU and the 95th percentile. File reads and parity comparisons are outside the clock. Integration requires at least 10% lower median decoder CPU on both machines with no slower p95. If that holds, require 4% lower full decision CPU and the same 4,796 controls before selection. Otherwise retain the existing reader. [Source identifiers](identity.json) · [Decoder](bands.c) · [Measurement](experiment.py)

## Results

Across 1,448 original game pictures the decoder reused 62,097 of 91,224 bands (68.1%). Every one of the 6.95 billion RGB bytes matched on both machines. Decoding 489 February pictures took 1.699 → 1.600 seconds of Mac CPU (5.8% less) and 3.131 → 3.749 on Ubuntu (19.7% more). The release keeps its existing decoder. [Per-picture timings, source and original tests](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/jpeg-bands/README.md)

| Median of four paired February sequences | Full decoder | Reuse bands | 95th percentile per picture, full → reuse |
|---|---:|---:|---:|
| Apple M4 | 1.699 s | 1.600 s | 3.93 → 3.69 ms |
| Ubuntu x86-64 | 3.131 s | 3.749 s | 6.82 → 10.05 ms |

The timing covers JPEG decoding. Both versions still read the compressed input for each distinct picture. The trial also examines the coefficient blocks and maintains history. The whole-player timing stage required a win on both hosts.

The replay uses the original game camera from 30.0 to 36.0 seconds at half speed. Bright bands are freshly decoded and dim bands are copied. On five of the 31 turns the delivered JPEG was identical and the player could reuse the entire picture. A diagnostic pass identifies copied bands and checks every restored byte against the unmodified original. [Recording](maze-pixel-bands.mp4#t=0.1) · [Original frames and measured bands](film-frames.json) · [Ubuntu job](https://github.com/lucronn/sdcp/actions/runs/51239148886)

Run `python assess.py mac ubuntu` in this directory to recalculate every reported median and the release decision. [Combined measurements](measured.json) · [Mac clocks](mac/february-times.json) · [Ubuntu clocks](ubuntu/february-times.json)
