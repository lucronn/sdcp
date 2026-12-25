# Which paddle do the arrow keys move?

The same notebook played the same minute of Pong twice. On this mirrored court the arrow keys operate the left paddle. With the correct instructions the player returned **nine balls in a row** and missed once. When the instructions put the arrows on the right, it returned **zero** and missed fifteen. Both games answered all 299 turns. [Watch both copies at 2×](../../../../../media/practice-demos/mirrored-court-controls/which-paddle-do-the-keys-move.mp4) · [Control experiment](control-note.md)

## What changed in the reader?

In the earlier two-paddle player a paddle touching a wall disappeared into the wall's outline. The revision learns two thin strips across each paddle while its outline is clear. When that outline merges with the wall, the player measures both strips again. It uses the position only if each contains one paddle-width mark and both indicate the same center. On the same 299 decisions the player located both paddles **283 times, up from 35**. The brief supplies the key pairs. Successive pictures supply the ball's direction and the paddle positions. [Exact source change](../recovery.patch) · [Every measured center](../replayed-paddles.json)

I froze both downloads before reflecting the 960 × 680 canvas. One version of the court also exchanged black and white. The game script, physical controls, clock and seed stayed the same. The scorekeeper looked for the ball reversing at a paddle or passing it in the original camera. [Predeclared comparison](registration.md) · [Fixture setup](courts.py) · [Independent scorekeeper](../../audit.py)

## What would two screenshots miss?

At 40.05 s and 42.05 s the selected patch of court is identical, byte for byte. It changed at **40.85 s** and returned at **41.80 s**. The recorded pictures show the ball crossing. The ordinary SDCP desktop watcher reports the two times and sends zero image bytes. A pixel change alone cannot identify a ball.

![The selected area at the start, during the crossing and at the end](ball-crossing.png)

I applied the guest watch and host reader to every patch of an 8 × 6 grid in three two-second intervals beginning 0.05, 20.05 and 40.05 seconds into the new recording. Seven of 144 selections changed and returned while their endpoints matched. Thirteen changed without returning within the interval and 124 stayed equal. An independent check compared every answer with the native pixels. The figure shows the longest of the seven returns. The local replay supplies display updates and timestamps from the camera. This experiment measures visible events at 20 Hz. [All 144 results](desktop-watch.json) · [Generic practice-camera adapter](../../../../desktop-demos/selected-pixel-return/practice_camera.py) · [Same production watcher on road and text-editor recordings](../../../../desktop-demos/selected-pixel-return/)

## Reproduce the desktop measurement

Unpack `qualification-mac.tar.gz` from the release into `MAC`. Use the desktop checkout's Python environment with Pillow installed. [Original assets and notebook](https://github.com/lucronn/sdcp/releases/tag/paddle-at-the-wall)

```sh
python desktop_watch.py /path/to/sdcp MAC/games/mirrored-inverted-trial desktop-watch.json
python crossing.py MAC/games/mirrored-inverted-trial desktop-watch.json ball-crossing.png
```
