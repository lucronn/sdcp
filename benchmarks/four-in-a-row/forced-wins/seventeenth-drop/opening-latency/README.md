# The first click on a pictured disc board

Both versions read the rule, locate the board in the received image and search for a legal move. The parent also imports other game types, parses their controls and prepares their players before using the disc reader. The trial returns from configuration as soon as it selects the disc reader. When the written brief changes, the next game configures its own reader. The board detector and search code have the same digest in both notebooks. [Player patch](dispatch.patch) · [Frozen players](players.json) · [Registered comparison](registration.md)

| First decision on the original opening picture | Previous winning trial | Revised trial |
| --- | ---: | ---: |
| Canvas board | 38.0 ms | 26.9 ms |
| Dashed-grid board | 29.7 ms | 18.9 ms |

These are median wall times from 12 fresh processes per version and board on the Mac. The clock covers the player's ordinary callback, from receiving the observation to returning its action. On a separate profiled canvas replay, the parent spent 20.0 ms inside configuration. Both versions returned the original controls for all 298 turns across the two archived games. [Every timing and matched control count](cold.json)

A separate diagnostic round timed the normal organizer request and tagged both ends of the callback with the same monotonic clock. The first canvas reply took 65.4 ms in total. The player used 62.8 ms wall time and 60.1 ms thread CPU. The previous experiment's two missed turns had only the full relay clock. [Earlier opening receipts](../opening.json)

## Live practice results

The previous winning trial and the revised player started the canvas game three times each. The median whole request took **82.7 ms** with the previous player and **45.1 ms** with the revision. The first four canvas runs preceded an interruption. The last pair ran after resuming. These are six launches on the same game and machine. The previous player missed the next turn once. The revised player kept it on all three starts. [Where the 162.7 ms went](timing.md)

| Run | Player | Game | First reply | Turns | Visible result |
| --- | --- | --- | ---: | ---: | --- |
| 1 | Previous | Canvas | 63.8 ms | 149/149 | Win at 3.35 s |
| 2 | Revised | Canvas | 83.6 ms | 149/149 | Win at 3.35 s |
| 3 | Revised | Canvas | 31.4 ms | 149/149 | Win at 3.35 s |
| 4 | Previous | Canvas | 82.7 ms | 149/149 | Win at 3.35 s |
| 5 | Previous | Dashed grid | 58.3 ms | 149/149 | Win at 7.3 s |
| 6 | Revised | Dashed grid | 23.8 ms | 149/149 | Win at 7.3 s |
| 7 | Revised | Canvas | 45.1 ms | 149/149 | Win at 3.35 s |
| 8 | Previous | Canvas | 162.7 ms | 148/149 | Win at 3.55 s |

Across four completed games the revised player won 4 and answered 596/596 turns. The reviewer matched 42 accepted clicks to pictured discs. [Watch the 17-second comparison](https://lucronn.github.io/sdcp/#replay-484c3430b12cb198) · [All attempts and clock components](live.json) · [Original games and timings](https://github.com/lucronn/sdcp/releases/download/pictured-disc-opening/opening-cameras.tar.zst)

One earlier attempt at the fifth slot stopped with 21 recorded replies at frame 104 and no terminal receipt. Its first click took 89.8 ms. On its frame-68 move the player used 108.3 ms of thread CPU while 1,012.1 ms elapsed inside its callback. The organizer skipped five scheduled turns before the next observation. The archive includes those records alongside the restarted baseline. The published six canvas opening times include every registered canvas launch. [Partial baseline and original timing gap](interrupted.json)

To check the live result, extract the camera archive and run `python audit.py ORIGINALS checked.json`. The checker reads both endpoints of the timing trace, verifies every input against the game camera and requires the exact move-17 picture for the dashed-grid win. Run `python film.py ORIGINALS first-click.mp4` to generate the replay. [Archive checksums](archives.json)

## Selected notebook

Both the old default and this revision completed the same four official games on Mac and Ubuntu. All 596 controls and all 596 pictures matched on each host. The public source passed 790 tests and the updated development checkout passed 800. The exact notebook also ran on Kaggle with official competition input as a private CPU save. It executed 26 cells, built six native helpers and wrote the expected placeholder row. [Release](https://github.com/lucronn/sdcp/releases/tag/pictured-disc-opening) · [Mac](mac-stock.json) · [Ubuntu](ubuntu-stock.json) · [Kaggle](kaggle-save.json) · [Release selection](selection.json)

A clean Ubuntu runner then installed the selected download through the normal practice link, rebuilt the notebook and played four fresh 30-second games with one participant. It answered all 596 scheduled turns. The original save files and game logs reproduce the CI report. Downloading the published camera archive also reproduced every number in the external-game report. [Clean installation and games](ubuntu-selected-entry.json) · [Workflow and downloadable receipts](https://github.com/lucronn/sdcp/actions/runs/51573773999)

## Reproduce

The two notebook and source downloads are pinned in [releases.json](releases.json). Rebuild each notebook from its published source with the usual practice installer. Use the source directories with the appropriate compiled helpers, the pinned organizer kit and the [earlier original camera archive](https://github.com/lucronn/sdcp/releases/download/pictured-winning-disc/earlier-original-games.tar.zst). The first argument below represents the parent winning trial. The second is the faster dispatch trial.

```sh
python replay.py compare PARENT_SOURCE TRIAL_SOURCE KIT EARLIER_ORIGINALS cold-results.json
```

The live comparison uses three fresh launches per player on the canvas board and one per player on the dashed grid. The diagnostic round is separate from the registered medians. The public games have no numeric game score of their own. The reviewer reads the discs and accepted inputs from the same 30-second organizer runs. [Tracking issue](https://github.com/lucronn/sdcp/issues/194)
