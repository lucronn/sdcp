# Time until the contest notebook is ready

Every fresh notebook process compiled six native helpers before it could accept a game frame. I let three independent builds run at once. On the four-vCPU Linux VM this saved almost a second per start. The new package was faster in all twelve matched pairs.

| Machine | Previous median | Selected median | Reduction | Faster starts |
| --- | ---: | ---: | ---: | ---: |
| Mac, 10 CPU cores | 1.169 s | 0.707 s | 39.5% | 6 of 6 |
| Linux VM, 4 vCPUs | 3.422 s | 2.445 s | 28.5% | 6 of 6 |

I timed process launch through the organizer server’s listening receipt. For each launch I connected to its gRPC port, checked the process and notebook identities, then loaded all six libraries and resolved their 21 expected entry points. Each run started in an empty directory. Operating-system caches were warm. One launch of each version preceded the six measured pairs, whose order alternated. [Mac samples](evidence/mac/timings.json) · [Linux samples](evidence/linux/timings.json) · [Selection rule](https://github.com/lucronn/sdcp/issues/15)

Each notebook then played 30 seconds of Off Line on each machine. Within each pair, all **149 game pictures and 149 input decisions matched**. All four races reached **167 points** on the game display and finished with zero input errors, refusals or drops. The practice gateway recorded 0.0 in its score file. [Mac score picture](evidence/mac/games/variant/844d5cbb4b12db350c21da6ea7e80c22a79d3bbbf4b76444c515952ee1b08f17.jpg) · [Timing and game results](results.json)

I also started the candidate with an empty compiler path and with one library made to fail compilation. The server came up in both cases on each machine. In the second case the other five libraries loaded. In both cases the race image resizer returned the expected pixels using its Pillow fallback. All 320 contest regressions passed on the Mac. [Build code](notebook_build.py) · [Notebook builder change](builder.diff) · [Linux fallback receipts](evidence/linux/fallback.json)

## Verify the measurements

From the repository root, run the following with Pillow installed. The checker reads all 24 measured launches and all four races, compares the agents’ controls, reads the score from the original JPEGs, and reapplies the release rule.

```sh
python3 benchmarks/notebook-startup/check.py > /tmp/notebook-startup.json
diff -u benchmarks/notebook-startup/results.json /tmp/notebook-startup.json
python3 -m unittest discover -s benchmarks/notebook-startup -p test_notebook_build.py
```

To repeat the timed launches with a contest checkout, use the two notebooks identified by the stored hashes, the standard practice runner and the organizer dataset. The timing program uses the current Python environment, with gRPC and the practice runner’s dependencies installed. [Launch measurement program](measure_start.py) · [Notebook fingerprints](evidence/notebooks.json)
