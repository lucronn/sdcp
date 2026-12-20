# Moving a 141 ms pause out of the maze turn

In the previous Linux game, Python spent **141.3 ms** collecting objects while the player was supposed to make a move. The organizer accepted the right arrow but skipped the next picture. I moved one full collection to startup. On the same picture the reply fell from **164.85 ms to 14.25 ms** and the next picture arrived. The player still uses Python’s ordinary automatic collection during games. The Linux repeat took **15.98 ms** on the same picture and answered **596/596** turns. I installed the updated player on Mac and Linux. [Watch the maze replay](maze-reply.mp4) · [Full qualification](qualification.json) · [Selection on both hosts](selection.json)

![Elapsed time for the original Linux maze reply, the startup trial and any repeat, split between collection, other player time and the gateway.](maze-reply.png)

The earlier Flood change let the contest player recover when a click was refused. It finished two interrupted boards in 12 and 15 moves, but missed a turn in a separate maze practice game. This trial changes one notebook cell. It loads the organizer’s server, runs a full Python collection once, and enters the usual server method. The game readers, plans and input handling are byte-identical to the held Flood notebook. [Watch the Flood comparison](../refused-click.mp4) · [Exact startup change](builder.patch) · [Previously registered thresholds](protocol.md)

## Where the time went

On the Linux control, generation two reclaimed 38 objects. The collection used **45.1 ms of decision-thread CPU** and spanned **141.3 ms of elapsed time**. The thread used 54.8 ms of CPU over the whole callback. In the trial, the same callback used **9.2 ms** of CPU. The two players saw the same 459,525-byte JPEG at frame 512, on floor four, and both pressed the right arrow. The original next observation was frame 520. Frame 516 arrived in the trial. [Original game picture](../../maze-intercept-exit/linux-frame-512.jpg) · [First-run clock records](first.json)

| Public practice, four 30-second games | Replies | Startup collection | Full collections inside decisions | Maze reply at frame 512 |
| --- | ---: | ---: | ---: | ---: |
| Mac previous | 596/596 | — | 1 | 7.64 ms |
| Mac trial | 596/596 | 15.5 ms | 0 | 9.64 ms |
| Mac exact-file confirmation | 596/596 | 14.7 ms | 0 | 9.21 ms |
| Linux previous | 595/596 | — | 1 | 164.85 ms |
| Linux trial | 596/596 | 42.3 ms | 0 | 14.25 ms |
| Linux fresh repeat | 596/596 | 34.3 ms | 0 | 15.98 ms |

The totals count every collection interval that started and finished on the decision thread during an organizer callback. Other threads and time between callbacks are outside that measurement. The startup column measures the explicit collection. These are short local practice games. The original receipts, including the missed turn, remain available. [Mac control trace](mac-control-gc.jsonl.gz) · [Linux control trace](linux-control-gc.jsonl.gz) · [Mac trial](mac-public/) · [Linux trial](linux-public/)

Mac’s compiler embeds the temporary output path in each dynamic library’s install name. The first Mac run produced identical named sections in all six libraries. The separate confirmation asked the compiler to use the six previous names and checked each whole file against the previous run. Linux’s first run used six byte-identical libraries. [Mac comparison](mac-libraries.json) · [Confirmation report](mac-exact-libraries.json) · [Linux comparison](linux-libraries.json)

Both native builds produced the same notebook and passed 407 tests each. Both hosts replayed all 166 recorded decisions from the eight Flood games. The Linux notebook produced the required output in both save layouts. The unmodified organizer gateway then ran a six-second race with 29 replies. [Mac action checks](mac-replays.json) · [Linux action checks](linux-replays.json) · [Stock gateway receipts](retained-stock/) · [Experiment record](https://github.com/lucronn/sdcp/issues/66)

## Reproduce

From this directory, use Python 3.11 or later with NumPy, Pillow and Polars. The public checker rebuilds the exact candidate, binds every saved game module and action to its game records, reconciles both clocks for every public turn and checks the final registry receipts.

```sh
python build.py /tmp/flood-startup.ipynb
cmp candidate.ipynb /tmp/flood-startup.ipynb
python verify.py | diff -u first.json -
python qualification.py | diff -u qualification.json -
python release.py | diff -u selection.json -
```

The replay uses nine original maze pictures. At frame 512 it holds the picture and slows the recorded reply clocks by a factor of 40. Use `python check_movie.py maze-linux-frame512-inputs.tar.xz` with the [original picture archive](https://github.com/lucronn/sdcp/releases/tag/maze-linux-frame512-inputs) and FFmpeg to check the decoded game pictures and timing bars. Run `python figure.py` with Matplotlib to regenerate the chart. The competition notebook and the installed stock SDK keep their normal entry points. [Candidate](candidate.ipynb) · [Public contest](https://www.kaggle.com/competitions/generalist-gaming-agent)
