# Which parts of a maze JPEG need decoding again?

The released player spent 1.706 of 2.619 profiled seconds decoding 488 February pictures. At 1600 × 1000 each picture supplies 4.8 MB of RGB. Among 105 consecutive distinct-picture pairs in the first 121 decisions, a median 21 of 63 horizontal RGB bands changed. The experiment compares the current JPEG's image coefficients and color quantizers with its predecessor before deciding which bands need fresh output. A change in chroma also invalidates the two neighboring bands.

On controlled Mac images the first picture reused zero bands, an identical picture reused all 63, a boundary change reused 59, and a new quality setting reused zero. All 19.2 MB of decoded RGB matched the full reader. Unsupported geometry and a damaged image each forced a fresh read of the next valid picture.

## Registered measurement

Compare every RGB byte on each consecutive distinct February, March and August practice picture. Use the selected full decoder as the reference. After one untimed preloaded February sequence per player, run four fresh-process pairs in alternating order on Mac and native Ubuntu. Measure process CPU per decode, total sequence CPU and the 95th percentile. File reads and parity comparisons are outside the clock. Integration requires at least 10% lower median decoder CPU on both machines with no slower p95. If that holds, require 4% lower full decision CPU and the same 4,796 controls before selection. Otherwise retain the existing reader. [Source identifiers](identity.json) · [Decoder](bands.c) · [Measurement](experiment.py)
