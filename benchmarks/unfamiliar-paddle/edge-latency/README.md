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
