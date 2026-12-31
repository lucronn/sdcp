# SDCP’s road controller in a general gaming agent

The ranked candidate uses Ertuğrul Özer’s offline vision-language player for unfamiliar games. Its dispatcher sends the three other public sample games to their upstream controllers. On Off Line, it uses SDCP revision 68 to read the car, track, hazards and pickups from the supplied camera and return keyboard actions through the organizer’s SDK. [Upstream version 23](https://www.kaggle.com/code/ozertuu/gga-agent-0-429?scriptVersionId=384933581) · [Revision 68](../round-entry/known-grid/README.md) · [Pinned build inputs](build.json)

## Off Line in public practice

| Controller | Camera-confirmed peak | Normalized at 781 | Decisions | Missed decision slots | Refused or dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| Upstream | 1,067 | 1.0 | 2,950 | 49 | 0 |
| SDCP revision 68 | 3,534 | 1.0 | 2,996 | 3 | 0 |

Both episodes ran for 600 game seconds at 20 frames per second on seed 3116767263. The opening camera and obstacle layout matched. The gateway’s raw-score field was empty in local practice. The upstream result card and SDCP’s final racing HUD supplied the readings. The game kept advancing during decisions, and every delivered action with a following observation had a successful receipt. Both readings reached the organizer’s per-game ceiling, so the build selected the verified SDCP route. [Matched measurements](off-line.json) · [Upstream result card](upstream-peak.jpg) · [SDCP final HUD](sdcp-peak.jpg)

The paired recording shows the first twelve game seconds at five delivered pictures per second. The labels show the action each controller returned on that picture. [Watch the paired opening](../../media/practice-demos/ranked-vision/off-line-opening.mp4)

## Action parity

The packaged controller and the ordinary revision 68 notebook answered the same 74 recorded organizer requests. They agreed on two key presses, 18 sequences and 54 skips. With the public ID, title and genre removed, the written brief routed all 74 observations to the same answers. Road state persisted between turns and restarted on the next episode, a reload and a relaunch. The unfamiliar brief reached the general fallback. [Verification](replay.json) · [Per-request actions and camera request hashes](replay-actions.jsonl)

The instruction reader and button-press forecast remain trained offline experiments. Their measurements are available separately. [Instruction reader](../round-entry/control-reader/README.md) · [Button-press forecast](../round-entry/press-forecast/README.md)

## Hosted inference

The first private save stopped when the bundled PyTorch runtime reported CUDA unavailable. Kaggle had also mounted a gzip archive from cache-builder version 76. I verified its 7,215,554,546-byte size and prefix against the public artifact and ran a CUDA tensor operation on the account’s RTX PRO 6000. The second save used the tested GPU image and cache. [First-save result](first-save.json) · [Qualified inputs](build.json)

Private version 2 returned all 41 matching cells. The model warmed up at 505 seconds and correctly named two images, “Red” and “Blue,” with networking disabled. The organizer emitted its required ordinary-save placeholder. Kaggle accepted ranked submission 60761579 at 08:21 UTC on December 31. [GPU responses and parquet receipt](gpu-save.json)
