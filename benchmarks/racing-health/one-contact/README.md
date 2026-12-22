# Can the racer afford one hit?

Across five practice roads, the old racer crashed **15 times**. The new one finished all five without a crash. On the road that used to beat it five times in two minutes, its best score rose from **117 to 679**. On a fresh two-minute road, crashes went from **10 to 0** and the best score from **374 to 666**. Both drivers scored **165** on the refill road. On stock the score went from **169 to 171**. I released the new driver after the other three games repeated all 447 controls and all 1,788 camera frames. [Watch the two races](one-contact.mp4#t=10) · [Compare all five roads](one-contact.mp4#t=19)

| Road | Time | Best score, released → trial | Crashes, released → trial | Last score, released → trial |
| --- | ---: | ---: | ---: | ---: |
| E · repeated crashes | 120 s | 117 → 679 | 5 → 0 | 86 → 679 |
| A · refill road | 30 s | 165 → 165 | 0 → 0 | 165 → 165 |
| H · fresh | 120 s | 374 → 666 | 10 → 0 | 374 → 666 |
| J · fresh | 45 s | 256 → 261 | 0 → 0 | 256 → 261 |
| Stock | 30 s | 169 → 171 | 0 → 0 | 169 → 171 |

A full health bar can pay for a hit. The released racer treats every orange obstacle in its proposed route as cheap while the bar is full. The trial gives that price to the first uninterrupted contact. Once the projected car clears orange, it charges the normal price for the next hit. It accounts for the keys already queued and tests 26 moves ahead. [Registered test](https://github.com/lucronn/sdcp/issues/131) · [Planner patch](contact.patch) · [Native and portable path tests](test_contact_path.py)

## Where the plans split

At **12.80 seconds** on road E, both drivers had seen the same camera pictures and queued keys. The released plan put the car’s footprint over orange on **2 of the next 26 ticks**. The trial planned **0**. The dots in the picture show projected positions. The replay then switches to the original race cameras. [Inspect the picture](two-plans.jpg) · [Read both projected paths](paths.json) · [Watch the plans](one-contact.mp4#t=3)

Replaying the original requests to both entrants changed 22 of the 599 controls on E. The refill run repeated every one of the released driver’s 149 decisions. [Scorecards and per-road decisions](results.json) · [Selection](selection.json)

## How the score was checked

Each pair used the same seeded road on a native x86-64 Linux worker. A repeated crash road, a refill road, a stock road and two fresh roads were selected before play. The checker replayed all 3,440 original decisions from the saved pictures and pending controls. Best score is the highest corroborated in-race reading or printed result card. Last score comes from the last participant picture. The public organizer returned a blank raw racing score and saved 0.0 in its Parquet rows. The points above were read from the game. [Printed card crops](card-sheet.png) · [Transcribed points](card-labels.json) · [Original capture job](https://github.com/lucronn/sdcp/actions/runs/51049287379)

On the repeated crash road, the trial returned half of its decisions within 5.7 ms and 95% within 6.2 ms. The released driver measured 5.6 and 6.7 ms on that worker. These are end-to-end practice relay timings.

The release passed 554 tests and the trial passed 558. Both drivers rebuild from the published source. The verifier downloads both sides of each race, checks their hashes and recomputes the result and selection. [Capture files and checksums](archive.json) · [Download the study](https://github.com/lucronn/sdcp/releases/tag/one-racing-contact)

[E cameras](https://github.com/lucronn/sdcp/releases/download/one-racing-contact/e.tar.zst) · [A cameras](https://github.com/lucronn/sdcp/releases/download/one-racing-contact/a.tar.zst) · [H cameras](https://github.com/lucronn/sdcp/releases/download/one-racing-contact/h.tar.zst) · [J cameras](https://github.com/lucronn/sdcp/releases/download/one-racing-contact/j.tar.zst) · [Stock cameras](https://github.com/lucronn/sdcp/releases/download/one-racing-contact/stock.tar.zst)

Use Python 3.12 with libjpeg, a C compiler, patch and zstd.

```sh
python -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python benchmarks/racing-health/one-contact/verify.py /tmp/verify-one-contact
```

[Other three stock games](stock-results.json) · [Stock capture job](https://github.com/lucronn/sdcp/actions/runs/51051382456)

[Download the qualified notebook](https://github.com/lucronn/sdcp/releases/download/one-racing-contact/sdcp-contest.ipynb) · [Practice source](https://github.com/lucronn/sdcp/releases/download/one-racing-contact/practice-source.tar.gz)
