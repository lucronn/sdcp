# The $40 between decisions

My pilot picked up $40 at 59.75 seconds. The camera saw the new balance twice. The practice scorer checked once and wrote down **$870**. I let it read the last two pictures after the flight. It now records **$910**. [Watch the ending](last-pickup.mp4) · [Slow down the last four pictures](last-pickup.mp4#t=4.2) · [Jump to the pickup](last-pickup.mp4#t=7.8)

| Mac practice run | Decision pictures alone | With the last two camera pictures |
| --- | ---: | ---: |
| Original course, full-camera repeat | $870 | $910 |
| Original course, default practice command | $870 | $910 |
| Fresh course A | $590 | $590 |
| Fresh course B | $500 | $500 |

The repeat matched all 299 controls and all 1,196 game pictures. The last four balances read **$870, $870, $910, $910**. The default practice command repeated all 299 controls and wrote the same two JPEGs, 74,626 bytes in total. The scorer reads them after play. The competition notebook rebuilt byte-for-byte, and the organizer saved zero in every flight. [Original 59.75-second picture](closing-cash-1195.jpg) · [Original 59.80-second picture](closing-cash-1196.jpg) · [Game receipts](results.json) · [Original comparison](../flight-crossing/) · [Registered check](https://github.com/lucronn/sdcp/issues/109)

## Earlier stopping points

I also stopped the scorer after each decision on ten archived flights and three new recordings. At 247 distinct earlier stopping points the new reader confirmed a higher balance. Two later decision pictures agreed on the exact amount in 127. The next second of play left 120 unresolved. No later pair showed a lower balance in that check. The reader also left 85 distinct one-picture increases unconfirmed. I counted repeated pairs of original photos once. Play can move on to another amount, or the ship can lose a life, before two later decision pictures settle it. [Every comparison and its later witnesses](intermediate-stops.json) · [Independent scorer](audit.py)

The final reading requires an already reliable open game and two different JPEGs exactly one camera frame apart. Both must show the same higher amount and ship count. A repeated JPEG, contradictory reading, mistimed packet or result card retains the ordinary calculation. Older recordings without the camera pair still use their original decision ledger. [Recorder change](practice.patch) · [Packaged tests](packaged-tests.txt)

## Run the check

With Python 3.12+, Pillow and Polars installed, run the verifier from the repository root. It downloads the two archives, checks their digests, rebuilds the selected notebook and checks the recorded measurements. The release includes the updated practice source, all three full camera recordings, and the additional default-command receipt. [Download the practice runner and evidence](https://github.com/lucronn/sdcp/releases/tag/flight-closing-receipts) · [Notebook and source checksums](identity.json) · [Evidence checksum](evidence.json)

```sh
python benchmarks/flight-closing/verify.py /tmp/sdcp-flight-closing
```

To regenerate the film with FFmpeg installed, run the following command after verification.

```sh
python benchmarks/flight-closing/film.py /tmp/sdcp-flight-closing/closing-flights last-pickup.mp4
```
