# Does the fast scanner read the same retry prompt?

The October pilot restarts after a pictured crash. Its 800 × 600 camera supplies 480,000 pixels. The native component reader accepts at most 262,144, so it hands these masks back to Python.

Test one change to the [released source](https://github.com/lucronn/sdcp/releases/download/delayed-flight-retry/practice-source.tar.gz). Admit 480,000 pixels only for unbounded contest scans. Keep the existing limits on width, height, labels and results and keep the bounded desktop limit.

1. Require exact agreement on the retry coordinates, including every missing prompt, on all 896 decision pictures from the four qualification courses. Check that native scans actually ran and test the retained fallback at the size and component boundaries.
2. Time JPEG decode plus the complete retry lookup on October decision indices 3, 6, …, 150 of the first flight. Warm both builds, process all 50 pictures in six blocks per build in alternating order, then compare pooled nearest-rank p95. Require at least a 10% reduction.
3. Run the released and trial notebooks separately on the same October seed for 45 seconds each. Require 224 identical controls, 896 identical camera pictures, complete delivery, and the same gate and recovery evidence. Report first-life relay p95 separately from the isolated prompt-read time.

The result can nominate the trial for release qualification. The downloaded contest notebook stays on the qualified delayed-retry build during this experiment.
