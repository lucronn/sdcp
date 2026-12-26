# Checking the puzzle route again after a move

On three 4×4 puzzles the Kaggle-qualified notebook took **210 slides** on Mac. The candidate took **200**, bringing combined solve time from **85.2 to 81.2 seconds**. It finished sooner on both previously unseen boards. Ubuntu reproduced all six move counts and cut total solve time from 84.6 to 80.6 seconds. [Watch the two cameras](https://lucronn.github.io/sdcp/#replay-ac0c6c8c308d760f) · [All scorecards](scores.json)

| Host | Board | Release | Candidate | Released finish | Candidate finish |
|---|---|---:|---:|---:|---:|
| Mac | 596243 · Development | 72 | 68 | 29.2 s | 27.6 s |
| Mac | 713986 · Fresh, gap arrows | 81 | 77 | 32.8 s | 31.2 s |
| Mac | 462817 · Fresh, tile arrows | 57 | 55 | 23.2 s | 22.4 s |
| Ubuntu | 596243 · Development | 72 | 68 | 29.0 s | 27.4 s |
| Ubuntu | 713986 · Fresh, gap arrows | 81 | 77 | 32.6 s | 31.0 s |
| Ubuntu | 462817 · Fresh, tile arrows | 57 | 55 | 23.0 s | 22.2 s |

On the filmed board, the first native search kept its 80-move plan. The candidate then checked again every four confirmed moves. At **13.4 seconds**, it found a complete **44-move** finish with **48** moves still on the old plan. It checked the proposed route against the photographed arrangement before sending the next arrow. When replayed on Mac, the 17 additional checks took 67.0 ms of CPU time across the three puzzles. The slowest check took 5.1 ms. [Replayed choices](traces.json) · [Source change](planner.patch)

Across twelve full games, the independent scorer checked **21,552 camera frames**, **5,388 decisions** and **5,376 next-turn input receipts**. After the first pictured win, each board stayed solved. All replies finished inside the 200 ms interval. The longest took 116.3 ms. The candidate reproduced all 449 of its original replies on each Mac and Linux board. Each rebuilt package passed 946 tests. [Native Ubuntu jobs](https://github.com/lucronn/sdcp/actions/runs/52000915166) · [Package](package.json)

The four Mac starter games matched the notebook downloaded from Kaggle on all **596 opening pictures and decisions**. The official Kaggle client serialized all 27 candidate cells into 997,187 bytes in an offline check. The candidate is available as an experimental download. [Starter game results](stock.json) · [Upload size](serialization.json) · [Trial notebook and original cameras](https://github.com/lucronn/sdcp/releases/tag/fifteen-confirmed-route-pilot) · [Kaggle-qualified release](https://github.com/lucronn/sdcp/releases/tag/fifteen-kaggle-package) · [Registered conditions](registration.md)

## Kaggle save and returned notebook

Kaggle completed a private save of the experimental notebook. All 27 downloaded code cells matched the published source. All 7 compiled helpers were byte-identical to the previous Kaggle build. The copy downloaded from Kaggle then matched the candidate on all 596 controls and 596 pictures in the four public Mac openings. The organizer confirmed delivery for all 592 decisions with a following observation. In 588 cases the inputs also ran and arrived on the exact same frames in both runs. The ordinary save wrote the organizer’s placeholder. The first ranked attempt is separate. [Hosted version](kaggle/hosted.json) · [Four-game comparison](kaggle/replay.json) · [Native helper identities](kaggle/helpers.json)

## Reproduce

Use Python 3.12 and install the [organizer dependencies](../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). From this directory, run the following commands in separate new destinations.

```sh
python reproduce.py mac development /tmp/confirmed-mac-dev
python reproduce.py ubuntu fresh-gap /tmp/confirmed-linux-gap
```

Choose `development`, `fresh-gap` or `fresh-tile`, with either host. The recount checks the release hashes, decodes the photographed tiles and compares each delivered arrow with its legal swap. For a new native Linux game, install Chromium for Playwright, a C++17 compiler and JPEG headers, then run `python linux.py fresh-gap /tmp/confirmed-new-game`. That command rebuilds both notebooks from the pinned release and runs the installed candidate tests before opening the board. [Archive digests](archives.json) · [Issue 286](https://github.com/lucronn/sdcp/issues/286)

To check the hosted result from public files, download `sdcp-contest.ipynb` and `mac-candidate-stock.tar.gz` from the experimental release. Run `python kaggle/verify.py sdcp-contest.ipynb mac-candidate-stock.tar.gz` in this directory. The verifier reconstructs the returned notebook serialization and all returned game records before comparing them. [Release downloads](https://github.com/lucronn/sdcp/releases/tag/fifteen-confirmed-route-pilot)
