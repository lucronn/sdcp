# The last clear turn on road S

At 14.20 seconds the racer could see a blue refill on the right. The car had one measured row of health. The released notebook steered right four times. Removing only that square from its refill map changed the reply to one step left and three waits. The reachable-refill trial made that same choice with the original picture. At 42% pictured health on road F, both notebooks still steered toward a reachable refill. [Same-picture steering substitutions](pictured-choice.json) · [Measured off-stripe health loss](reserve.json)

I replayed the turn in the actual game. At **14.40 seconds**, seven of the nine held arrow directions crashed at **14.65**. Down and down-right survived until **14.75**. Each run matched all 292 original camera pictures up to the first possible effect. Waiting one decision earlier, at **14.20**, let the same car last until **17.90**, increasing its first-life score from **62 to 75**. All 1,089 decisions across the eleven short games arrived and replayed exactly. [All changed inputs, pictures and scores](probe-results.json) · [Original recordings](probe-archives.json)

The general trial estimates how far the racer can get on the visible health remaining. I froze it before playing nine paired Linux courses. [Registered races and selection criteria](registration.md) · [Notebook hashes](builds.json) · [Installed test results](installed-tests.txt)

## Nine Linux roads

On S, the released racer finished with **585 points in its best life and one crash**. The trial managed **311 and three**. Counting every life yielded **647 against 571**. Across the other eight roads, all camera frames and controls matched between the two notebooks. The three previously unseen roads scored 249, 694 and 676 on both drivers. All 9,882 Linux decisions arrived and replayed. The released notebook remains selected. [Watch the comparison](last-clear-turn.mp4) · [Nine paired scores and release checks](results.json) · [First picture and steering differences](paths.json) · [Original crash cards](result-cards.png)

The auxiliary Mac run went the other way on best life. The trial rose from **479 to 526** and crashed once against twice. Adding every life gives **601** for the trial and **603** for the release. At 22.80 seconds the two trial runs had issued 113 identical requests. Each camera then showed 25 points, but their car-height estimates differed by one pixel. Swapping just that coordinate reversed all four steering choices on each picture. The native outline reader could not establish which estimate was correct. [Mac results](mac-s.json) · [Mac scorecards](mac-cards.png) · [Same-picture coordinate test](cross-host.json)

After the first wait, I ran four more 40-second games. Ignoring a second refill at 17.20 seconds raised the first-life score to 77 but the car crashed a tenth of a second earlier. Ignoring it at 17.40 scored 76 and crashed at the same time as the control, 17.90. All three variations had one crash in 40 seconds. The control had two. All 796 decisions replayed. The next question is whether the car can still choose a viable route *before* it loses its last row of health. [Protocol](second-registration.md) · [Pictures, controls and scores](second-results.json) · [Four original recordings](second-archives.json)

## Reproducing the results

The original road V job finished both games, then its report failed. Too few obstacles appeared in the first seven sampled opening pictures. The same layout reader identified four visible obstacles in the next sample at frame 136. Both drivers had exactly the same opening pictures and each replayed 599 controls. The release download retains the original failed job's archive. [Original hosted failure](https://github.com/lucronn/sdcp/actions/runs/51275125660/job/158389014887) · [Recovered layout and both audits](v-recovery.json) · [Job log excerpts](v-job.json)

With Python 3.12, the [practice dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), a C compiler, libjpeg, patch and zstd installed, run the following from this directory. Use a fresh output path. The verifier downloads and checks the release, reconstructs both notebooks, replays the controls, and recomputes the scores, steering comparisons and diagnostic experiments from the original participant pictures. [Frozen notebooks](builds.json) · [Primary captures and hashes](archives.json)

```sh
python verify.py /tmp/sdcp-last-clear-turn
```
