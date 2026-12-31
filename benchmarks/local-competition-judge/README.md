# Calibrating a local Generalist Gaming Agent judge

We independently read the score from both hosts in 18 matched 60-second episodes on eight practice fixtures. Kaggle ran the original players on Linux with GPU inference. The Mac replay sent their acknowledged input programs at the same effective game frames. Both used the released organizer SDK at `5069720c6bd5b522081fedc2257be4952b14ae92` and Chromium 148.0.7778.96. The game clock runs at 20 Hz with a four-frame decision grid. [Per-episode scores and timings](measurements.json) · [Source pins](source-pins.json)

| Replay | Pictured scores, identical on both hosts | Acknowledged programs matched | Non-neutral programs matched | Exact shared JPEGs | Missed slots GPU / Mac | Game wall seconds GPU / Mac |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Ranked Vision v2 | DIVARR 72, PARKING 122 | 336 / 336 | 258 / 258 | 2,200 / 2,200 | 260 / 0 | 121.5 / 128.1 |
| Optical v4, first seed | DIVARR 57, PARKING 345, all six lamp games 8 | 2,357 / 2,371 | 859 / 866 | 2,392 / 9,560 | 13 / 9 | 481.8 / 508.9 |
| Optical v4, second seed | DIVARR 53, PARKING 336, Carry 7, the other five lamp games 8 | 2,362 / 2,369 | 769 / 772 | 2,392 / 9,568 | 15 / 4 | 482.6 / 502.9 |

Non-neutral means a program other than the organizer’s `skip`. Agreement requires the same tool, parameters and effective frame. The replay added zero non-neutral programs. Each episode’s final GPU reply lacks a following receipt and is excluded. The second local v4 run was registered before it started, with seeds and source hashes fixed and GPU scores already available. [Second-seed registration](v4-repeat-registration.json)

The six DIVARR and PARKING openings were byte-identical. The six lamp games differed across the Linux Mesa and Apple Metal renderers. Their per-episode mean absolute RGB errors on sampled frames ranged from 0.307 to 1.596 on a 0–255 scale. The report includes full-frame hash coverage, sampled pixel error, missed decision slots and each host’s median and p95 reply time. The replay controller supplies pre-recorded commands, so its reply times describe replay overhead. [Camera and input evidence](replays/)

## Short R50 CPU panel

R50 completed all sixteen 12-game-second episodes on macOS in 202.1 seconds of summed game wall time. The audit checked 944 opening JPEGs and 928 acknowledged programs, including 175 non-neutral programs, with zero missed slots. The pictured readings were Asteroid Capitalist 180 under both cash interpretations, Blarglike 6, Cavebots at least 11 seconds and Off Line 66. Fair Mines and Vector Rocks each supplied a raw zero. Ten substitutes supplied a normalized zero with an empty raw counter. Both cash scenarios produced a practice interval of **0.008727485–0.070081652**. [Panel evidence](r50/local-panel.tar.gz) · [Frozen schedule](judge-registration.json)

The 16-game panel uses four downloadable organizer games and twelve Game Gym v3 substitutes with ten-minute scripted references. [Organizer kit](https://www.kaggle.com/competitions/generalist-gaming-agent/data) · [Game Gym v3](https://www.kaggle.com/datasets/abishek9324/gga-game-gym/versions/3)

On private Kaggle CPU save 2, the same R50 notebook made fresh decisions over the same sixteen games. Fifteen normalized game readings matched the Mac. Asteroid Capitalist reached 160 on Kaggle and 180 on the Mac, giving practice intervals of 0.008510–0.069865 and 0.008727–0.070082 respectively. Ten games had an empty raw counter and earned zero on each host. At shared game frames, 906 of 943 issued decisions and 891 of 927 acknowledged inputs matched. All 943 shared opening JPEGs differed in their bytes across the two renderers. The compact archive retains the hosted decision ledgers and one opening image per game. The complete host comparison also used the 943 shared opening images. [Per-game differences](r50/host-comparison.json) · [Kaggle execution receipt](r50/hosted-verification.json) · [Hosted panel evidence](r50/hosted-panel.tar.gz)

## Forecast limits

The four dated public scores were 0.164, 0.161, 0.165 and 0.342. The chronological historical-mean baseline had MAE **0.061389** over three held-out submissions. Its largest miss was 0.178667 at the change to Ranked Vision. The 0.342 same-family baseline recorded before a possible v4 submission has one same-family result and zero paired full-duration local panels. A fitted v4 estimate remains unavailable. The private ranked fixtures, their human references and ranked inference remain outside the practice coverage. [Dated results and forecast](v4-prospective.json)

## Reproduce the measurements

From this directory in the SDCP progress checkout, run the verifier against the published score readers in the parent `benchmarks` directory.

```sh
shasum -a 256 -c SHA256SUMS
uv run --python 3.12 --with pillow==13.0.0 --with numpy==2.6.0 \
  python -B reproduce.py measure --output /tmp/sdcp-judge-measurements.json
diff -u measurements.json /tmp/sdcp-judge-measurements.json
```

The compact GPU replay archives include both complete input ledgers and camera fingerprints, the JPEGs sampled for pixel error and the consecutive frames showing each credited score. The compact R50 panel retains the gateway rows, ledgers, one opening JPEG per game and the pictured score evidence. The original R50 audit checked all 944 opening JPEGs before compaction. [Verifier](reproduce.py) · [Checksums](SHA256SUMS)
