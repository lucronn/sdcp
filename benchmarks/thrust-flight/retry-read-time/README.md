# Timing the flight retry prompt

The released pilot looks for its documented retry key and the printed words beside it. The contest camera supplies an 800 × 600 image. The component scanner that groups the ink into possible words had a 262,144-pixel cutoff. Every full camera image took the Python fallback. The trial lets the compiled scanner read up to 480,000 pixels. It uses the same letter shapes, locations, controls and retry delay. [Source change](native-area.patch) · [Registered comparison](https://github.com/lucronn/sdcp/issues/120)

On an Apple M4, 95% of the released reader’s checks finished within **9.59 ms**. The trial took **6.06 ms**, a 37% reduction. That measured JPEG decoding and looking for the prompt on 50 first-flight pictures, repeated six times. Median time went from 5.96 to 5.22 ms. A clean rebuild and repeat on the same Mac gave 6.12 and 5.51 ms at p95, a 10% reduction. The two readers agreed on all 896 decision pictures from four courses, including the 12 that showed the retry instruction. The old reader took the fallback on all 2,784 full-size masks. The trial used the native scanner on all of them. [Individual timings and prompt frames](reads.json) · [Independent rebuild and repeat](repeat.json)

| October practice, 45 seconds per pilot | Released | Trial |
| --- | ---: | ---: |
| Full reply time through the first crash, p95 | 21.24 ms | 20.36 ms |
| Controls returned | 224 | 224 |
| Gates cleared before and after retry | 5 + 1 | 5 + 1 |

An Ubuntu runner independently rebuilt both notebooks and checked all 896 prompt reads and both October scorecards. Its p95 prompt-read time went from 13.73 to 12.41 ms, a 9.6% reduction. [Hosted replay and timing](https://github.com/lucronn/sdcp/actions/runs/50997613880)

The 896 camera frames from each fresh flight matched in order. Both pilots restarted 2.25 seconds after impact. Each build passed 540 source tests. The trial met the threshold for release qualification. The downloadable notebook is still the delayed-retry release. [Watch the comparison](reading-the-retry.mp4) · [See the scores reset](reading-the-retry.mp4#t=3.45) · [Live game measurements](games.json) · [Released tests](baseline-tests.txt) · [Trial tests](candidate-tests.txt)

## Reproduce the comparison

Use Python 3.12, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0, a C compiler, libjpeg development headers, zstd and patch. Run the verifier from the repository root.

```sh
python benchmarks/thrust-flight/retry-read-time/reproduce.py /tmp/sdcp-flight-reads
```

The verifier downloads the released source and original camera JPEGs by checksum, rebuilds the two notebooks, and checks all four courses. It matches each fresh camera frame to its archived JPEG by SHA-256, checks the controls, and recounts the gates and retries. It also recalculates the published percentiles from the raw times and prints a separate timing for the machine running the check. [Build identities](builds.json) · [Original camera archive](https://github.com/lucronn/sdcp/releases/download/delayed-flight-retry/retry-qualification-flights.tar.zst) · [Fresh game receipts](game-receipts.zip)
