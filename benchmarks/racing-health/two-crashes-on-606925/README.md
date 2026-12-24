# Two crashes on Off Line road 606925

The earlier driver lost its first life at **55.40 seconds with 313 points** and its next at **104.35 seconds with 284**. It finished the two-minute road on a third life with 90. The current practice notebook reproduced all **599 moves** from the original organizer packets. It also reproduced all 599 moves on road 259721, where the earlier driver scored 680 and finished cleanly. [Original scorecards](../before-the-descent/results.json) · [Two restored camera streams](original.json)

## One extra right tap

The two cars showed the same picture for the first 1,101 frames. At **54.80 seconds**, the trial driver asked for one extra 50 ms tap right. At 55.10 the two cameras showed a different picture for the first time. The ordinary car crashed at 55.40. The changed car lasted until **61.25 seconds** and scored **346**, up from 313. It finished the two-minute race on its second life with 329. The game resets the score at each crash. [Side-by-side replay](earlier-right-turn.mp4) · [Scorecards](scorecards.png) · [Controls, clocks and pictures](measurements.json)

## Moving the second-life taps 100 ms earlier

The first attempt missed the turn at frame 8. Its camera had already diverged before the planned change, so I kept the recording and repeated the run. The repeat answered all 599 turns, matched the first 2,080 pictures and preserved the 313-point first life. Moving the two right taps earlier took the second crash from **104.35 to 104.65 seconds** and its score from **284 to 285**. The road's best life stayed at 313. [Four original recordings](https://github.com/lucronn/sdcp/releases/tag/racing-606925-steering) · [Archive hashes](archives.json) · [Hosted repeat](https://github.com/lucronn/sdcp/actions/runs/51492678930)

## Can the driver recognize the turn from its own camera?

I wrote a rule that looks for a car below half its colored fill and an orange corner beside the line it plans to take. If one more sideways tick would clear that corner, it spends one less tick moving down. It looks for either a left or right turn using only the current picture, measured scrolling and already queued keys.

Across **6,589 recorded decisions on 11 roads**, the rule changed one reply, at 54.80 seconds on road 606925. It also reproduced all **599 actual decisions** from the 346-point race. The other ten roads contained no matching turn. A second road where the rule changes play is still needed to measure whether the gain carries over. [Road-by-road matches](other-roads.json) · [Camera rule](other_roads.py)

## Registered comparison

At **54.80 seconds**, the original asked for one tick right and three down as an orange obstacle approached its left edge. Try two ticks right and two down. At **103.80 seconds** on the second life, the original asked for down, wait, right, right. Try right, right, down, wait. Each tick is 50 ms. Each experiment changes one ordinary reply and returns subsequent steering to the selected notebook. [Pictured obstacles and original moves](choices.json) · [Frozen notebook identities](builds.json)

Play one native Ubuntu control and each alternative on the same road, one car per runner. Each recording needs 599 decisions, 2,396 delivered pictures and all 120 seconds of game time. Check every control and picture in the new baseline against the earlier recording. Check that each diagnostic reaches the same picture and control history before its single change and that the organizer accepts the keys in their registered order. Preserve a first incomplete run and allow one repeat of that case. Count a recovered life when it both lasts longer and earns more points. Report later lives and the road’s best life separately.

The release is `maze-reader-before-play`. The conditional picture match exists in the two practice diagnostics. [Selected contestant](https://github.com/lucronn/sdcp/releases/tag/maze-reader-before-play) · [Original road 606925](https://github.com/lucronn/sdcp/releases/download/racing-before-the-descent/width05.tar.zst) · [Clean control road](https://github.com/lucronn/sdcp/releases/download/racing-before-the-descent/width06.tar.zst)

## Reproduce it

Use Python 3.12, the [practice dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), a C compiler, libjpeg and zstd. From this directory, stage the pinned public kit and download the original recordings into a new directory.

```sh
mkdir -p /tmp/road606925/inputs
python ../../submission-output/public-roster/hosted-linux/prepare.py /tmp/road606925/stage --release-file release.json
gh release download maze-reader-before-play -R lucronn/sdcp -p practice-source.tar.gz --dir /tmp/road606925/inputs
gh release download racing-before-the-descent -R lucronn/sdcp -p width05.tar.zst -p width06.tar.zst --dir /tmp/road606925/inputs
gh release download racing-606925-steering -R lucronn/sdcp -p '*.tar.zst' --dir /tmp/road606925/inputs
python verify.py /tmp/road606925/inputs /tmp/road606925/inputs/practice-source.tar.gz /tmp/road606925/stage/kit /tmp/road606925/rebuilt
```

The verifier rebuilds all three notebooks. It restores the two historical roads, checks their pictures and controls, then replays each new recording through its own driver and checks the scores and clocks. The [projected footprints](footprints.json) show where each sequence puts the pictured car on the orange pixels under the driver's measured scrolling speed.

To repeat the wider check, add the other historical roads and run the camera rule on their recorded observations. Road 690357 uses the complete repeat from the original study.

```sh
gh release download racing-before-the-descent -R lucronn/sdcp -p 'descent*.tar.zst' -p 'repeat-descent6.tar.zst' -p 'width03.tar.zst' --dir /tmp/road606925/inputs
python other_roads.py /tmp/road606925/inputs /tmp/road606925/inputs/first-life.tar.zst /tmp/road606925/rebuilt/pins/control/player /tmp/road606925/stage/kit > /tmp/road606925/corner-check.json
diff other-roads.json /tmp/road606925/corner-check.json
```
