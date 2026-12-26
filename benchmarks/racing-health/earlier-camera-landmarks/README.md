# The racer reads boxes from an earlier picture

The selected Off Line driver occasionally opens earlier camera frames to estimate how quickly the orange obstacles moved. It used to construct a Pillow color image, split the channels, threshold two differences, and trace a mask. The new path passes the existing RGB decoder buffer to a native scan, which applies the same two thresholds and calls the existing eight-connected component tracer. The steering policy receives the ordered obstacle boxes. [Watch the 37-second comparison](https://lucronn.github.io/sdcp/#replay-400888fb19bf956b) · [Participant changes](planner.patch) · [Registered comparison](registration.md)

## Decision CPU on the original ten-minute race

Each cell below the host name covers 2,999 complete calls to the player. The measurements use the same original organizer inputs. Timed runs omit the detailed instrumentation, alternate order in four pairs, and count CPU consumed inside the complete Agent.step call. File loading, ledger verification, notebook startup and the browser are outside that interval.

| On the same 2,999 requests | Mac, Apple Silicon | Ubuntu, x86-64 |
| --- | ---: | ---: |
| Previous median total decision CPU | 5.214 s | 9.043 s |
| Trial median total decision CPU | 4.776 s | 11.416 s |
| Change from the previous reader | 8.4% less | 26.2% more |
| Median run p95, previous → trial | 2.79 → 2.46 ms | 4.57 → 5.60 ms |

Across the stock course and a second four-minute road, every ordered box, measured speed and steering reply matched. The stock camera triggered 2,853 historical reads and contained 10,998 eligible boxes. Road B triggered 25 reads and contained 60 boxes. Both hosts produced the same box and action records. All 2,878 archive reads used the native branch. The new reader still decodes the supplied JPEG and holds its native RGB and mask buffers. The direct branch removes intermediate Pillow images. The timing measures participant CPU. [Mac samples](mac-timing.json) · [Ubuntu samples](ubuntu-timing.json) · [Original camera files](https://github.com/lucronn/sdcp/releases/tag/racing-scroll-between-turns)

The demo starts with the first six seconds during which every steering request read an earlier frame. At game time 251.40 seconds, the camera at frame 5027 showed four orange obstacles. The right panel draws the boxes returned by the trial. The left panel shows the selected reader’s normalized picture. The two implementations returned identical coordinates. [Renderer](film.py) · [Ordered boxes and speeds](https://github.com/lucronn/sdcp/releases/download/racing-earlier-landmarks/mac-timing.tar.gz)

## Following up on the Linux variation

The previous reader took 8.975–12.899 CPU seconds across its first four unpinned Linux sweeps. The trial took 8.288–11.989. The first study did not record CPU placement, so the source of that spread is unknown. With both players pinned to the same Linux CPU and alternating 16-request blocks, the direction of the timing difference changed between repeats. Each process reported the requested logical CPU before and after every decision. The follow-up includes a nested timer around prior-frame reading. The selection decision still uses the first registered comparison. [Follow-up registered before running](linux-diagnostic.md) · [Per-CPU totals](linux-paired-cpu.json) · [All block timings](https://github.com/lucronn/sdcp/releases/download/racing-earlier-landmarks/linux-paired-cpu.tar.gz) · [Native job](https://github.com/lucronn/sdcp/actions/runs/51979767753)

| CPU | First block order | Previous total | Trial total | Previous prior-frame reads | Trial prior-frame reads |
| --- | --- | ---: | ---: | ---: | ---: |
| 0 | Previous first | 12.203 s | 11.083 s | 4.824 s | 3.768 s |
| 0 | Trial first | 8.951 s | 8.063 s | 3.293 s | 2.396 s |
| 1 | Previous first | 12.677 s | 8.037 s | 5.077 s | 2.397 s |
| 1 | Trial first | 8.935 s | 11.190 s | 3.292 s | 3.844 s |

Reproduce this measurement on Linux with the same dependencies.

    python benchmarks/racing-health/earlier-camera-landmarks/paired_cpu.py /tmp/road-paired-cpu

## Isolating the reader in one process

Two stateful players now shared one interpreter, its decoder and native libraries. One used the selected reader’s original functions. The other used the candidate’s direct boxes. The test alternated which player went first on every camera request and checked both sets of geometry as well as all 2,999 original replies in every sweep. Switching just the earlier-picture reader inside one Linux process used **22.3% less CPU in that reader** and **8.3% less for whole decisions**, using the median percentage change across four sweeps. The trial used less complete-decision CPU in 4 of 4. These numbers measure an intervention within the candidate runtime. [Registered intervention](reader-intervention.md) · [Per-sweep clocks](linux-within-process.json) · [All per-request timings](https://github.com/lucronn/sdcp/releases/download/racing-earlier-landmarks/linux-within-process.tar.gz) · [Native job](https://github.com/lucronn/sdcp/actions/runs/51980232746)

| CPU | First request | Previous total | Direct total | Previous reader | Direct reader |
| --- | --- | ---: | ---: | ---: | ---: |
| 0 | Previous first | 8.107 s | 7.338 s | 2.929 s | 2.166 s |
| 0 | Trial first | 10.687 s | 9.933 s | 4.163 s | 3.398 s |
| 1 | Previous first | 10.998 s | 10.201 s | 4.321 s | 3.524 s |
| 1 | Trial first | 8.159 s | 7.395 s | 2.935 s | 2.158 s |

    python benchmarks/racing-health/earlier-camera-landmarks/within_process.py /tmp/road-within-process

## Fresh organizer games

On separate native organizer instances on course 195119071 the two-minute best visible scores were **670 / 670 on Mac** and **670 / 670 on Ubuntu**. All 599 requests and all 2,396 between-turn and decision pictures matched within each host pair. All 598 previous-move receipts seen on subsequent turns also agreed. Both public organizers saved 0.0 and returned no raw competition score. [Mac camera digests](mac-full-camera.json) · [Ubuntu camera digests](ubuntu-full-camera.json) · [Compare the original cameras](compare_live.py) · [Linux game archives](https://github.com/lucronn/sdcp/releases/download/racing-earlier-landmarks/ubuntu-separate-road.tar.gz)

The four starter games were also run through the notebook’s normal inference entry. Their comparison checks the entire photographed 149-turn sequence and the ordered controls in each game. Ubuntu also checked the flat and nested notebook-save layouts. The registered qualification did not pass every check. The per-host record shows which checks passed. I kept the previous notebook selected for contest practice. These are public practice measurements. [Mac starter circuit](mac-roster.json) · [Ubuntu circuit and saves](ubuntu-roster.json) · [Qualification](qualification.json)

## Reproduce

Download the two frozen source packages or let the runner fetch their pinned public releases. Use Python 3.12 and the pinned organizer dependencies, a C compiler, libjpeg and Playwright Chromium. In a checkout of this repository:

    python benchmarks/racing-health/earlier-camera-landmarks/run.py /tmp/road-timing --benchmark
    python benchmarks/racing-health/earlier-camera-landmarks/run.py /tmp/road-games --live
    python benchmarks/racing-health/earlier-camera-landmarks/roster.py /tmp/road-roster

The benchmark rechecks each original JPEG and public camera record, compares every returned move against the original live player, and runs the two implementations in isolated processes. The live runner retains the original games before scoring. Unsupported camera dimensions, encodings, normalized sizes, missing native readers and component overflow retain the original reader. The installed suite passed 939 tests. [Regression tests](test_race_history_components.py) · [Installed suite](installed-tests.txt) · [Frozen packages and original records](https://github.com/lucronn/sdcp/releases/tag/racing-earlier-landmarks) · [Native comparison](https://github.com/lucronn/sdcp/actions/runs/51979204223) · [Native starter entry](https://github.com/lucronn/sdcp/actions/runs/51979314819)
