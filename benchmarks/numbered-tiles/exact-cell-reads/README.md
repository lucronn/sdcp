# Rereading identical printed tiles

On the two recorded Linux games, 180 of 198 and 898 of 944 digit reads respectively repeated the exact pixels of an earlier crop. The candidate stores up to 64 recognized RGB crops, including blanks, in the current numbered-puzzle player. It rereads changed or ambiguous cells. A player retains at most 512 KiB of pixel data.

The timing run measures the whole participant and the numbered-board decision separately, for nine alternating pairs of processes per board. Each uses the original pictures and the organizer’s actual protocol v1.3. The hosted worker downloads the public protocol and its lockstep dependency and checks both against their original kit digests before importing it. The release decision requires both registered speed thresholds on both boards and two new live games. [Registered criteria](registration.md) · [Original games and SDK replays](../portable-digits/browser-regular/) · [Code change](reader.patch) · [Experiment](https://github.com/lucronn/sdcp/issues/95)

## First Linux result

The released notebook and the candidate gave the same 79 clicks and two stops on the original puzzle recordings. Reusing a tile reading only when every pixel matched cut the CPU time for the complete set of decisions by **18% on the 3×3** and **33% on the 4×4**. Both improvements held in all nine paired runs.

| Median across nine process pairs | 3×3 released | 3×3 candidate | 4×4 released | 4×4 candidate |
| --- | ---: | ---: | ---: | ---: |
| All participant calls, total CPU | 162.23 ms | 133.09 ms | 492.83 ms | 331.00 ms |
| Numbered-board reader, total CPU | 88.50 ms | 52.31 ms | 317.80 ms | 130.92 ms |
| First reply, elapsed time | 60.82 ms | 60.99 ms | 123.73 ms | 123.42 ms |

Each process saw 22 pictures on the smaller board or 59 on the larger one. The timed runs used the Linux environment without the optional named fonts. Both notebooks read all 32 archived positions in both font environments, including the eight reserved pictures. The candidate qualified for the two registered fresh shuffles. Both notebooks subsequently solved both of them using the same 121 moves. I selected the faster reader. [Fresh game results and both replays](fresh-shuffles/)

The first setup attempt stopped while importing the organizer’s protocol, before any timed turns. The completed run used the same frozen notebooks and the missing, hash-verified dependency. [Original timings for every turn](linux-first.json) · [Completed Linux run](https://github.com/lucronn/sdcp/actions/runs/50868039382) · [First setup log](https://github.com/lucronn/sdcp/actions/runs/50867935508)
