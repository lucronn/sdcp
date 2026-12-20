# Reconstructing the original opening JPEGs

Each of the four independent games needed 17 original JPEGs, through frame 68. The two players shared their opening images on each board. The 34 distinct originals totaled 10,091,427 bytes. The old archive compressed them to 5,460,588 bytes. The new archive uses **5,062,261 bytes**, a 7.3% reduction.

| Restore all 34 originals and verify every byte | Old archive | New archive |
| --- | ---: | ---: |
| Apple silicon Mac | 526 ms | **24 ms** |
| x86-64 Linux | 148 ms | **28 ms** |

[Original image archive](opening-images.tar.zst) · [Mac timing samples](mac-opening-times.json) · [Linux timing samples](linux-opening-times.json)

The organizer supplies a screenshot for each live turn. A recorded maze game already has the optical board and counters for most turns. When those readings are unavailable at startup, the native replay needs the exact JPEG the player received. The first 60 delivered turns determine which originals to keep. Each picture is identified by its SHA-256 digest and byte length in the existing turn ledger.

The old writer stored the distinct JPEGs in digest order in a tar.xz at preset 3. The new writer keeps each distinct JPEG once, in first-use order on each board, in a standard tar.zst (zstd level 15, one worker, 16 MiB window). Both archives contain the identical JPEG files. The ledger supplies the complete expected member list, so downloading the compressed baseline or an extra dictionary is unnecessary.

The timing starts just before reading the archive and ends after every JPEG has passed its size and digest checks in memory. Each machine warms both encodings once, then measures eight pairs in alternating order. This covers opening evidence restoration. Full game simulation and model calls are outside this timer. The verifier reconstructs the original XZ comparator, checks the two hosts' file identities and validates the receipts independently of the timing. [Pack and verify](openings.py) · [Corruption and missing-image tests](test_openings.py)

## From a saved game to 60 verified moves

On the Mac, restoring an archived December 11 game and replaying its first 60 moves took **624 ms**, down from **1,116 ms**. On June 19 it took **529 ms**, down from **1,004 ms**. Each measurement includes opening the game and image archives, loading the player, replaying the moves, verifying the control digest and cleaning up temporary files. Compilation happened before timing. Each notebook ran in its own process with one warm-up and six alternating pairs while one separate ordinary game was running. These are offline replay timings. [Individual samples](archive-to-moves.json) · [Timing code](first_moves.py)

On the Linux VM the same 60 verified moves took **536 ms** on December 11, down from **665 ms**, and **392 ms** on June 19, down from **532 ms**. It used the same two notebook digests, opening pack and individual game archives. [Linux end-to-end timing samples](linux-archive-to-moves.json)

The recorded players reproduced all **11,996 controls** on both Mac and Linux in the four complete games. The installed, earlier and new notebooks each ran against all four recordings on each host. The three resulting Linux reports matched their Mac counterparts byte for byte. [Linux native replay receipts](linux-native-replays.json) The earlier challenger also reproduced all 2,999 moves of the June 19 winning route, including the turn down on floor 53. The newest rule's demonstrated recovery was on June 8, where it regained 1,449 points. [Full-game replay receipts](independent-replays.json)
