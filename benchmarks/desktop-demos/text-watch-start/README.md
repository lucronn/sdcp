# Read the first edit while its pixels are still current

When the owner chooses “Text on the changed frame”, the host now starts loading its English text reader. The desktop arms the selected-area watch immediately. The OCR subprocess now loads only the native text reader and its socket protocol. It used to import the host's image and relay code before loading the same English model. When the first edit appears, the host verifies and reads the original pixel band. [Watch one edit at 10× slow motion](../../../media/practice-demos/first-edit-wait/prepare-while-watching.mp4) · [Inspect the change to the host and viewer](watch.patch)

## Time until Chrome displayed the reading

| Local browser replay | Earlier reader | Prepared reader |
| --- | ---: | ---: |
| First run, cold median | 420.2 ms | 202.6 ms |
| Reversed run order, cold median | 434.9 ms | 190.0 ms |
| First run, warm 95th percentile | 68.5 ms | 55.3 ms |
| Reversed run order, warm 95th percentile | 52.7 ms | 57.5 ms |

I registered a 25% reduction in cold median time, a maximum 5% warm p95 regression and identical evidence. The first run **passed** the combined timing threshold. The reversed run **missed** the combined timing threshold. On the first run, with no deliberate time to select the area, the cold medians were 395 and 244 ms. With 200 ms of selection time they were 416 and 46 ms. The speedup depends on how much loading can overlap the owner's selection. [First run](results.json) · [Reversed run](reversed.json) · [Original acceptance thresholds](https://github.com/lucronn/sdcp/issues/201)

The cold median improved by **52% and 56%**. Warm medians stayed around 42 ms in the reversed run. Its 95th percentile rose from 52.7 to 57.5 ms, a 9.0% increase against the registered 5% limit. I kept this version in development pending warm-tail qualification.

Each run paired 30 cold reads and 30 reads with an already loaded English model. It reused 24 independently captured edits from GNOME Text Editor and Mousepad, then repeated the first six. One additional pair in each temperature group lost the selected region. Across the two runs, **all 120 edit pairs** returned the same words, native PNG bytes, pixel hashes, bounds and two crop requests. All four occlusion pairs returned an interruption after the baseline crop. The earlier and revised readers preserve the six original OCR mistakes. [Original native crops and accuracy results](../first-changed-text/)

The clock starts when the local replay publishes the changed frame. The real desktop JavaScript waits for the verified PNG to decode, displays the text and image, then the test acknowledges two Chrome animation callbacks over loopback. The capture and guest transport use recorded pixels and local publication timing. The host handler, OCR subprocess, HTTP exchange and Chrome viewer run normally on an Apple silicon Mac. These timings measure a local browser display with a round-trip acknowledgement. Live VPS latency remains unmeasured.

## What changed after the first attempt

Starting OCR early helped when the owner spent time selecting the area. With the ordinary viewer's preview active, early preparation alone reduced the cold median from **387 to 342 ms** in one order and **300 to 245 ms** in the other. Both fell short of the 25% target. The reversed warm p95 also rose from 51 to 87 ms. [Preparation-only code](prepare-only.patch) · [First measurements](prepare-only.json) · [Reversed measurements](prepare-only-reversed.json)

I moved the unchanged native recognition loop into a small standard-library process. It starts directly, without importing Pillow, the host reader or its relay. A running worker also skips the redundant preparation task. In ten alternating native startup pairs, the measured median time from launch to the model's ready byte went from **357 to 243 ms**. The paired browser tests above include both changes. [Worker source](ocr_worker.py) · [All 20 startups](startup.json) · [Startup timing driver](startup.py)

On Ubuntu, the standalone worker and the installed Tesseract command returned identical words and bounding boxes for **24 of 24** original editor crops. This is a Linux functional check. The browser timings above were measured on Mac. [Ubuntu results](linux.json) · [Native job](https://github.com/lucronn/sdcp/actions/runs/51609205672)

## Recheck

Run `python3 verify.py` and `python3 verify.py reversed.json` here. The independent verifier checks the original PNG bytes and recalculates every published median, tail time and acceptance result using only Python's standard library. [Verifier](verify.py) · [Production diff](watch.patch) · [Before and after source hashes](sources.json)

To rerun the timings from the SDCP development checkout, save the three original files in a baseline directory and apply the published patch to the checkout. Run `python3 -m experiments.first_changed_text.prepare_watch BASELINE FIRST_CHANGED_TEXT_STUDY OUTPUT.json`, then repeat with `--reverse`. The source study directory is the adjacent `first-changed-text` directory in this repository. This requires the project dependencies, aiohttp, Pillow, Playwright with Chrome, and an available Tesseract English library and model. Both versions used the original HTML and JavaScript for their respective checkouts. The timing driver runs on a loopback server with the actual host preparation and read methods. Its guest playback accepts only the selected archived crop. The video uses the first cold append with a registered 200 ms selection interval. [Timing driver](prepare_watch.py) · [Replay renderer](film.py)

My first two trial drivers used a stand-in preparation endpoint that accepted the old viewer's query. Chrome closed after 48 and 30 completed pairs, respectively. Neither run qualifies. Testing the real host exposed the query rejection. The new viewer sends its format as JSON to the existing owner-only endpoint. In both complete runs the earlier preparation returned HTTP 403 and its following watch still worked. The revised format preparation returned 204. A first attempt to start the real-handler test stopped before collecting any timings because its loopback fixture was misconfigured. [First partial run](partial.json.gz) · [Second partial run](second-partial.json.gz)

One complete calibration used a single initial viewer preview. Cold median time went from 268.4 to 192.9 ms and warm p95 from 48.8 to 46.0 ms. A reverse-order attempt with that viewer stopped after six pairs when its display did not acknowledge a reading. For the two runs in the table, the viewer receives fresh preview publications every 200 ms, as the ordinary dashboard expects. Each comparison still acquires exactly the original two selected pixel crops. [Single-preview timings](single-preview.json) · [Interrupted reverse attempt](reverse-partial.json.gz)
