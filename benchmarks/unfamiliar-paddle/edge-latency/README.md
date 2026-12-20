# Faster replies on the same paddle courts

In a fresh 30-second game of Breakout, the Linux notebook answered the gateway in **7.2 ms** at the median, down from **25.3 ms**. The Mac went from **16.4 to 4.4 ms**. The paddle made the same five mouse moves. Both machines returned the ball at 20.60 seconds and cleared the board at 26.80. The game's clock ran at the same rate. [Mac run and original pictures](mac/mouse.tar.xz) · [Linux run and original pictures](linux/mouse.tar.xz)

![Previous and updated reply times on Mac and Linux, with the original pictures of the return and the board reset.](breakout.png)

The player locates the ball and paddle using the difference between the darkest and brightest pixels in each 3×3 neighborhood. Two general-purpose image filters took most of that time. The new code finds the extremes in each column and then across three columns. This produces the same contrast at every pixel, including the edges of the picture. Pillow handles the same calculation when NumPy is unavailable. [Source change](paddle.patch) · [Boundary regression test](test_paddle_outline.py)

| Median CPU for a complete recorded decision | Mac, previous → updated | Linux VPS, previous → updated |
| --- | ---: | ---: |
| Breakout, keyboard | 6.92 → 0.68 ms | 11.80 → 1.74 ms |
| Pong, keyboard | 7.08 → 0.78 ms | 11.89 → 2.05 ms |
| Breakout, mouse | 6.99 → 0.69 ms | 11.61 → 1.71 ms |

The replay used the original JPEGs, timestamps, held controls and preceding receipts. Independent participants alternated first position on each turn and reversed that order on the second pass. The table excludes the first 21 turns of each game as registered. All 149 actions matched in each of the three games on each host. Every distinct delivered JPEG was checked in four orientations. The live gateway times above include the round trip. The table measures CPU on the participant's calling thread. [Registered thresholds](https://github.com/lucronn/sdcp/issues/53) · [Replay method](measure.py) · [Original Mac samples](mac/timing.json) · [Original Linux samples](linux/timing.json)

The notebook builder produced `5221828d4a97c6f66c19a402fb359ff6b3e3c86d6bd8d600d23452899e74fe8b` on both machines. To reproduce the change from the five-move parent notebook, run the existing patch builder from this directory.

```sh
python ../pointer/build.py parent.ipynb candidate.ipynb --patch-folder .
```

## Public games and notebook saves

On each machine, Off Line, Blarglike, Cavebots and Asteroid Capitalist delivered 596 decisions altogether. Every action, decision picture and measured outcome matched the previous release. Each host passed 374 project tests. [Mac comparison](mac/stock.json) · [Linux comparison](linux/stock.json) · [Release checks](qualification.json)

The Linux notebook ran all 14 cells in both organizer save layouts and wrote the expected Parquet placeholder in each. An isolated stock SDK run then served the notebook and answered all 29 scheduled turns in a six-second Off Line game. These are local competition-interface checks. [Save and rerun receipts](linux/sdk.json)

I installed the notebook on both machines and played another game through each default link. Both repeats matched the same 596 pictures and five moves. Median replies were 4.6 ms on the Mac and 9.2 ms on Linux. [Installed notebooks and repeat timings](selection.json) · [Mac repeat](mac/selected.tar.xz) · [Linux repeat](linux/selected.tar.xz)

With Pillow, NumPy and Polars installed, the published checks can be run from this directory.

```sh
python -m unittest test_paddle_outline
python qualify.py
python sdk.py
python selected.py check
```
