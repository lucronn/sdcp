# The first click on a pictured disc board

Both versions read the rule, locate the board in the received image and search for a legal move. The parent also imports other game types, parses their controls and prepares their players before using the disc reader. The trial returns from configuration as soon as it selects the disc reader. When the written brief changes, the next game configures its own reader. The board detector and search code have the same digest in both notebooks. [Player patch](dispatch.patch) · [Frozen players](players.json) · [Registered comparison](registration.md)

| First decision on the original opening picture | Previous winning trial | Revised trial |
| --- | ---: | ---: |
| Canvas board | 38.0 ms | 26.9 ms |
| Dashed-grid board | 29.7 ms | 18.9 ms |

These are median wall times from 12 fresh processes per version and board on the Mac. The clock covers the player's ordinary callback, from receiving the observation to returning its action. On a separate profiled canvas replay, the parent spent 20.0 ms inside configuration. Both versions returned the original controls for all 298 turns across the two archived games. [Every timing and matched control count](cold.json)

A separate diagnostic round timed the normal organizer request and tagged both ends of the callback with the same monotonic clock. The first canvas reply took 65.4 ms in total. The player used 62.8 ms wall time and 60.1 ms thread CPU. The previous experiment's two missed turns had only the full relay clock. [Earlier opening receipts](../opening.json)

## Reproduce

The two notebook and source downloads are pinned in [releases.json](releases.json). Rebuild each notebook from its published source with the usual practice installer. Use the source directories with the appropriate compiled helpers, the pinned organizer kit and the [earlier original camera archive](https://github.com/lucronn/sdcp/releases/download/pictured-winning-disc/earlier-original-games.tar.zst). The first argument below represents the parent winning trial. The second is the faster dispatch trial.

```sh
python replay.py compare PARENT_SOURCE TRIAL_SOURCE KIT EARLIER_ORIGINALS cold-results.json
```

The live comparison uses three fresh launches per player on the canvas board and one per player on the dashed grid. The diagnostic round is separate from the registered medians. The public games have no numeric game score of their own. The reviewer reads the discs and accepted inputs from the same 30-second organizer runs. [Tracking issue](https://github.com/lucronn/sdcp/issues/194)
