# Searching the pictured road faster

The experimental Off Line racer checks a one-second route when a turn takes it back toward an orange obstacle. I changed the search order. It tries the routes with the least time away from the scoring stripe first, then prefers fewer inputs. Once it finds a full second of clear road, it can stop. The original search explored every reachable position at every tick. Both use the same camera, obstacle margins, accepted keys, priorities and tie-breaks. [Cost-ordered search](ranked_route.py) · [Original search](../refill-reach/pictured_escape.py)

## The same 1,198 steering decisions

I replayed two complete races from the previous experimental notebook on the same Mac. Each notebook saw the same recorded pictures. I ran six paired passes and alternated which notebook ran first. On the 14 pictures where the driver requested a route, I took each picture’s median across passes, then the median across pictures. The complete-race total includes all 1,198 decisions.

| What was timed | Original | Cost-ordered |
| --- | ---: | ---: |
| Route search on those 14 pictures, median CPU | 5.65 ms | 0.72 ms |
| Whole decision on those 14 pictures, median CPU | 7.33 ms | 2.74 ms |
| Whole decision on those 14 pictures, median wall time | 7.33 ms | 2.74 ms |
| CPU for all 1,198 decisions, median paired-run total | 1,102 ms | 1,048 ms |

The route search took **87% less CPU** on the turns that used it. Across both full races, decision CPU fell **4.9%**. The timing starts after each organizer observation has been restored and ends when the notebook returns its action. The game and the network run on separate clocks. All 1,198 steering replies and every route result matched the originals. [Six pairs of raw measurements](timings.json) · [Replay procedure](speed_replay.py)

On one Ubuntu x86-64 host I repeated the six paired passes. Median whole-decision CPU on the same 14 turns went from **24.25 to 8.01 ms**. The route search alone went from 18.18 to 2.51 ms. Across both full races the median was 3,561 and 3,035 ms, a 14.8% reduction. [Linux timing samples](timings-linux.json) · [Hosted run](https://github.com/lucronn/sdcp/actions/runs/51457651857)

I checked both route implementations at each of the 60 scheduled decisions in the last six seconds before the two fresh-road crashes. Eleven pictures lacked a usable car, stripe or scrolling estimate. The other 49 supplied **98** searches with the accepted keys and with the ordinary next reply committed. Both implementations returned identical outputs, including five shortened routes and 37 blocked prefixes. They also matched across **1,280** small test cases with clamped moves, tied routes and blocked starts. The portable install rebuilt the notebook byte for byte, compiled six native helpers and passed **764 tests**. [Route checks](route-checks.json) · [Installed package](package.json)

The faster notebook then drove two full two-minute practices on native Linux. It reproduced the earlier camera driver on every one of the **1,198 decisions and 4,792 pictures**. It reached the same 106-point best with seven crashes on 507116 and the same 678-point clean finish on 160215. Both clocks completed on the first attempt. [Linux race comparisons](native-speed.json)

## Two registered steering changes

In two fresh-road races the current car moved up toward an orange obstacle. At 65.00 seconds on road 680897 I replaced one decision with two right ticks. At 67.00 on road 820648 I replaced one decision with two right ticks followed by a down tick. In both cases the original driver chose every subsequent move. [Watch the 44-second comparison](two-turns.mp4#t=0.1) · [Registered turns](choices.json) · [Original scorecards](scorecards.png)

| Road | Current first life | Changed first life | Full-race best | Crashes |
| --- | --- | --- | --- | --- |
| 680897 | 378 at 69.20 s | 655 at 120.00 s | 378 → 655 | 1 → 0 |
| 820648 | 391 at 70.80 s | 648 at 120.00 s | 391 → 648 | 1 → 0 |


Both changed cars finished the full two minutes. The first clear gauge readings were identical between cars on each road. On 680897 the gauges first stayed different for three pictures at 66.30 seconds, starting at 15 of 16 rows versus 16 of 16. On 820648 that happened at 69.60 seconds, starting at two rows versus six. Each variant differed from the original driver's own-camera reply on exactly one decision. All reported points come from the game screen. The practice gateway returned null and saved zero. [Per-frame cameras, points and controls](results.json) · [Steering on the following decisions](next-cameras.json)

The first control attempt on 680897 missed one scheduled reply. Its registered repeat reproduced all 599 decisions and 2,396 pictures. The other control reproduced its original on the first attempt. All attempts are in the download. [First runs](https://github.com/lucronn/sdcp/actions/runs/51456439216) · [Retained repeat](https://github.com/lucronn/sdcp/actions/runs/51457207666)

Across the eight original roads, a camera-only check found 17 occasions when the driver was moving up toward a projected overlap and a sideways route had a full clear second ahead. The first such picture on each crash road was the registered turn. Five previously clean roads also had matches. The next test lets a portable driver choose these turns for itself. The selected contest download stays on **racing-before-the-descent**. [All 4,792 decisions screened](upward-turns.json) · [Completed comparison](https://github.com/lucronn/sdcp/issues/175) · [Next portable driver test](https://github.com/lucronn/sdcp/issues/176)

## Reproduce the comparisons

Use Python 3.12, Pillow, NumPy, Polars, zstd, a C compiler and the pinned organizer kit. Give the verifier a new output directory. The source for the selected driver and the two sets of original recordings are separate inputs. The eight previous selected captures are needed to reproduce the optional survey of pictured upward turns. Use a fresh directory for each release’s assets.

```sh
gh release download racing-two-fresh-turns -R lucronn/sdcp -p '*.tar.zst' --dir /tmp/turn-runs
gh release download racing-held-escape -R lucronn/sdcp -p 'selected-held*.tar.zst' -p camera-target.tar.zst -p camera-clean.tar.zst -p practice-source.tar.gz --dir /tmp/previous-runs
gh release download racing-before-the-descent -R lucronn/sdcp -p practice-source.tar.gz --dir /tmp/selected-source
python verify.py /tmp/turn-runs /tmp/previous-runs /tmp/selected-source/practice-source.tar.gz /path/to/organizer-kit /tmp/turn-rebuild
python profile_receipt.py /tmp/turn-runs/profile-search.tar.zst /tmp/turn-rebuild --check
python upward_turns.py /tmp/previous-runs /tmp/turn-rebuild/speed-pins/original/player /path/to/organizer-kit /tmp/turn-rebuild --check
python package_ranked.py /tmp/previous-runs/practice-source.tar.gz /path/to/organizer-kit /tmp/ranked-package
```

The verifier checks the organizer files, rebuilds the notebooks and replays the raw Linux races. The timing check reproduces the decisions and reports new timings for the machine running it. [Diagnostic archive receipts](archives.json) · [Faster notebook archive receipts](speed-archives.json) · [Experimental notebook, portable source and original captures](https://github.com/lucronn/sdcp/releases/tag/racing-two-fresh-turns)
