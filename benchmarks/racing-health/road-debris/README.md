# The racer mistook debris for refills

On road S, a blue refill burst into little blue flecks. At 18.60 seconds the driver counted 87 of those pixels as possible refill material. All 87 were outside the car. The same picture contained a solid orange obstacle and scattered orange debris. I tried requiring a solid interior before the racer would chase a refill or steer around an obstacle. [See the original picture and both maps](road-marks.png)

I replayed the original participant picture four ways. Cleaning only the orange map produced two left keys followed by two down keys. Cleaning only blue produced left, wait, up, left. Cleaning both produced four left keys. The old driver had chosen left, down, down, wait. [Camera hashes, color counts and actual replies](choices.json)

## Three left keys saved the first life

At **18.80 seconds** I changed one response to three left keys and a wait. The original and modified Linux games matched through the first **380 pictures**. The original driver's first life ended at **19.25 seconds with 84 points**. The changed driver scored **648** and finished the full two minutes without a crash. All 599 decisions arrived. At **19.00 seconds** both replies started with the same left key. The next key could first affect the picture at 19.30 seconds. The game accepted the substitution and every one of the 2,396 pictures still matched. The filter’s last successful substitution was at 18.80. [Watch the 32-second comparison](road-debris.mp4) · [Accepted keys and native camera prefixes](results.json)

The 18.60-second experiment remains inconclusive. Its first attempt missed three opening decisions and its repeat missed one. Neither saw the registered picture. The first 19.00-second run also missed the picture. All six diagnostic recordings are included. [Repeat protocol](repeat.md) · [Download every original race](archives.json)

## Keeping the filter on for the whole race

| Practice road | Release best life / crashes | Whole-board reader best life / crashes |
| --- | ---: | ---: |
| S | 585 / 1 | 661 / 0 |
| T | 249 / 2 | 215 / 2 |
| Standard | 168 / 0 | 168 / 0 |
| Y, previously unplayed | 220 / 3 | 112 / 5 |

The whole-board reader fixed S and lost on T and Y, so I kept the release. The release missed one of 599 decisions on Y. That is the only missing control in the four production pairs. The first packaging attempt produced an empty patch. Four jobs stopped at the notebook identity check before play. I repaired the patch, verified the original frozen notebook byte for byte, and ran those pairs. [Failed setup and original diagnostics](https://github.com/lucronn/sdcp/actions/runs/51284812759) · [Four full paired races](https://github.com/lucronn/sdcp/actions/runs/51285127777) · [Both diagnostic repeats](https://github.com/lucronn/sdcp/actions/runs/51285520126) · [Photographed crash cards](scorecards.png)

## How the reader works

The road reader works on the normal 256-pixel-wide participant board. It keeps observed blue and orange pixels within three pixels of a solid five-by-five interior. At the picture boundary the blur repeats the outermost pixel, so a clipped three-column object can still qualify. The reader preserves the original image for measuring the car’s health and reading the menu. The competitor receives no course seed, known camera hash or diagnostic frame number. [Production patch](planner.patch) · [Tests for particles and clipped objects](test_solid_marks.py)

## Reproduction

Install Python 3.12, the [practice dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), libjpeg, a C compiler, patch and zstd. Run this command from this directory with a fresh output path. It rebuilds the frozen notebooks, downloads the original races and checks the scores and the participant camera and steering histories.

```sh
python verify.py /tmp/sdcp-solid-road-marks
```
