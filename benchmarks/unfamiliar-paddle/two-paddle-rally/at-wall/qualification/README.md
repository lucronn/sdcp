# Which paddle do the arrow keys move?

The same notebook played the same minute of Pong twice. On this mirrored court the arrow keys operate the left paddle. With the correct instructions the player returned **nine balls in a row** and missed once. When the instructions put the arrows on the right, it returned **zero** and missed fifteen. Both games answered all 299 turns. [Watch both copies at 2×](../../../../../media/practice-demos/mirrored-court-controls/which-paddle-do-the-keys-move.mp4) · [Control experiment](control-note.md)

## What changed in the reader?

In the earlier two-paddle player a paddle touching a wall disappeared into the wall's outline. The revision learns two thin strips across each paddle while its outline is clear. When that outline merges with the wall, the player measures both strips again. It uses the position only if each contains one paddle-width mark and both indicate the same center. On the same 299 decisions the player located both paddles **283 times, up from 35**. The brief supplies the key pairs. Successive pictures supply the ball's direction and the paddle positions. [Exact source change](../recovery.patch) · [Every measured center](../replayed-paddles.json)

I froze both downloads before reflecting the 960 × 680 canvas. One version of the court also exchanged black and white. The game script, physical controls, clock and seed stayed the same. The scorekeeper looked for the ball reversing at a paddle or passing it in the original camera. [Predeclared comparison](registration.md) · [Fixture setup](courts.py) · [Independent scorekeeper](../../audit.py)

## What would two screenshots miss?

At 40.05 s and 42.05 s the selected patch of court is identical, byte for byte. It changed at **40.85 s** and returned at **41.80 s**. The recorded pictures show the ball crossing. The ordinary SDCP desktop watcher reports the two times and sends zero image bytes. A pixel change alone cannot identify a ball.

![The selected area at the start, during the crossing and at the end](ball-crossing.png)

I applied the guest watch and host reader to every patch of an 8 × 6 grid in three two-second intervals beginning 0.05, 20.05 and 40.05 seconds into the new recording. Seven of 144 selections changed and returned while their endpoints matched. Thirteen changed without returning within the interval and 124 stayed equal. An independent check compared every answer with the native pixels. The figure shows the longest of the seven returns. The local replay supplies display updates and timestamps from the camera. This experiment measures visible events at 20 Hz. [All 144 results](desktop-watch.json) · [Generic practice-camera adapter](../../../../desktop-demos/selected-pixel-return/practice_camera.py) · [Same production watcher on road and text-editor recordings](../../../../desktop-demos/selected-pixel-return/)

## Release qualification

| Host | Court | Longest rally, previous → new | Misses, previous → new | Replies, previous / new |
| --- | --- | ---: | ---: | ---: |
| Mac | mirrored | 0 → 9 | 15 → 1 | 299 / 299 |
| Mac | mirrored-inverted | 0 → 9 | 15 → 1 | 299 / 299 |
| Ubuntu | mirrored-inverted | 0 → 9 | 15 → 1 | 299 / 299 |

All paired games started with matching pictures. The runner reconstructed every organizer request from the retained original JPEGs and control ledger. Reversing the colors preserved all 299 trial controls on Mac. The wrong-label comparison was a separate experiment. Its first run missed the scheduled request at frame 8 and received 1,192 of 1,196 pictures. It recorded zero returns and 15 misses. The complete repeat received all 1,196 pictures and produced the same tally. The replay uses the complete repeat. [Mac scorecard](mac.json) · [Ubuntu scorecard](ubuntu.json) · [Correct and exchanged controls](control-labels.json) · [First attempt](first-label-control.json)

On each host the new notebook matched the previous download on all 596 controls, the 596 pictures at those decisions and the visible outcomes across the four regular 30-second practice games. The runner verified all 102 files in the pinned organizer kit. Ubuntu rebuilt the identical release, passed 838 package tests and ran both supported notebook input layouts. Kaggle completed a private offline CPU save. The returned notebook reproduced all 598 controls from the two Mac trial cameras when served locally. The save produced the organizer's placeholder row. The experiment used public practice and produced no ranked submission. [Qualification decision](qualification.json) · [Hosted notebook and replay receipts](kaggle.json) · [Ubuntu job](https://github.com/lucronn/sdcp/actions/runs/51692396497)

To verify the release, download the source, notebook, two original wide trials, three qualification archives and both exchanged-label archives from this release into `ASSETS`. Put the two stock circuit archives from the previous five-rail-rows release into `BASELINES` and use the pinned official kit for `KIT`. Run with the organizer's Python environment. [Asset digests](../archives.json) · [Previous release](https://github.com/lucronn/sdcp/releases/tag/five-rail-rows)

```sh
python qualify.py ASSETS BASELINES KIT /tmp/qualification
```

I synced the normal Mac practice entry and played another full minute through its selected link. All 299 moves and all 1,196 delivered pictures matched the earlier trial. The longest rally was nine, with one miss. An empty registry installed the same notebook and a second sync left the selection unchanged. [New game](normal-entry.json) · [Public selection and local install](installation.json) · [Fresh camera archive](https://github.com/lucronn/sdcp/releases/download/paddle-at-the-wall/normal-entry-mac.tar.gz)

## Reproduce the desktop measurement

Unpack `qualification-mac.tar.gz` from the release into `MAC`. Use the desktop checkout's Python environment with Pillow installed. [Original assets and notebook](https://github.com/lucronn/sdcp/releases/tag/paddle-at-the-wall)

```sh
python desktop_watch.py /path/to/sdcp MAC/games/mirrored-inverted-trial desktop-watch.json
python crossing.py MAC/games/mirrored-inverted-trial desktop-watch.json ball-crossing.png
```
