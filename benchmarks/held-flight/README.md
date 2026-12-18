# Forecasting the player ship’s next position

I tested whether knowing which movement key the game had already applied would make the ship steer better. The game takes a decision every 200 milliseconds. On the original agent’s three fresh runs, adding the applied key reduced the typical miss from **5.0 to 1.7 pixels** on a 200-pixel-wide picture. When the new rule actually steered, the ship earned less and lost two more lives across the three runs. I kept the original notebook. [Watch 24 seconds of both forecasts](https://github.com/lucronn/sdcp/raw/refs/heads/main/media/held-flight-motion.mp4) · [Selection rule recorded before play](https://github.com/lucronn/sdcp/issues/14)

| One-minute Asteroid Capitalist game | Original cash | New cash | Original ships left | New ships left |
| --- | ---: | ---: | ---: | ---: |
| 192011 | 1,020 | 1,060 | 6 | 4 |
| 192037 | 1,030 | 1,040 | 6 | 7 |
| 192053 | 1,070 | 950 | 7 | 6 |
| **Total** | **3,120** | **3,050** | **19** | **17** |

Each pair started from the same seed, with the order of the two agents alternated across seeds. The cash reader confirms earnings from repeated readings of the game display. Both ship counts come from the same 59.8-second mark. The organizer reported zero action errors across all six runs. These are practice results.

## What the film shows

Both panels show the same next picture from the original agent’s first game, at half speed. Each cross marks where its method placed the ship 200 milliseconds earlier. The ring marks the ship once the next picture arrived. Across 802 eligible intervals in the original agent’s runs, the two median errors were 5.000 and 1.726 pixels. On 762 intervals in the new agent’s runs, they were 3.162 and 1.677 pixels. Both methods were scored on the same intervals within each run. Turns with missing input confirmation, an unreadable ship, or a jump or change in lives were excluded.

The candidate combines a quarter of the last measured displacement with 7.5 pixels in the direction of the confirmed key. I fitted the coefficients on one older game and froze them before these runs. All 1,776 frame-aligned key acknowledgments matched the previous command. On the first identical picture that produced different decisions, the original requested right and the candidate requested down in each pair. [Original frame at 3.4 seconds](episodes/192011/base/68.jpg) · [Candidate change](movement.diff) · [Calibration](calibration.json)

## Recheck the result

From the repository root, run the following with Pillow installed. The checker reads the saved hull masks and dashboard pixels, checks the sampled original JPEGs and key acknowledgments, then applies the published release rule.

```sh
python3 benchmarks/held-flight/check.py > /tmp/held-flight.json
diff -u benchmarks/held-flight/results.json /tmp/held-flight.json
```

To rebuild the film, unpack the 60 original pictures and run the renderer with Pillow and FFmpeg. It verifies each JPEG against the game ledger before drawing the forecasts.

```sh
cd benchmarks/held-flight
unzip -q film-originals.zip -d /tmp/held-flight-originals
python3 forecast_film.py /tmp/held-flight-originals episodes/192011/base /tmp/forecast.mp4 /tmp/film.json
diff -u film.json /tmp/film.json
```

The selected notebook ran through the organizer’s practice gateway on macOS and in the Linux VM. Both used the same notebook and seed, completed 149 decisions in 30 game seconds, and recorded zero refused inputs, dropped inputs or agent errors. Each practice gateway produced a score row of 0.0. The cash in the table above comes from the pictured game display in the six one-minute trials. All 318 contest tests passed on each version. [Gateway receipts](notebook-check.json)
