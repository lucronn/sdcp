# Measuring the player’s movement between decisions

Asteroid Capitalist gives the agent a decision every 200 milliseconds. It also supplies a picture taken halfway through that interval. I ran the notebook’s movement policy with two steering estimates on each seed. One used the player’s movement over 200 ms. The other used the most recent 100 ms and doubled that displacement. Both had the same game controls and the same player detector.

| Practice seed | 200 ms cash | 100 ms cash | 200 ms ships left | 100 ms ships left |
| --- | ---: | ---: | ---: | ---: |
| 181207 | $1,080 | $910 | 6 | 4 |
| 181223 | $1,210 | $1,070 | 7 | 6 |
| 181241 | $1,030 | $830 | 6 | 3 |

Across six one-minute runs, I compared both estimates with the position in the following game picture 1,406 times. Median error was **5.00 pixels** for the 200 ms estimate and **5.83** for the 100 ms estimate, measured on the 200-pixel-wide image used for steering. The check discards gaps, implausible jumps and changes in the visible ship count. Confirmed in-game cash totaled **$3,320** and **$2,810**, respectively. I kept the 200 ms steering rule in the competition notebook. [Selection rule recorded before play](https://github.com/lucronn/sdcp/issues/13)

[Watch 15 synchronized seconds of seed 181207](../../media/intermediate-ship-movement.mp4) · [See all six results](results.json) · [Original picture samples and readings](episodes) · [Experimental movement change](movement.diff)

The film shows game seconds 15 through 30. Each side uses the organizer’s pictures at 100 ms intervals. The green ring marks the detected player. A missing picture appears as a blank frame with its clock tick preserved. The six games produced 1,793 decisions. On 299 of the 299 shared baseline decision frames, all three pictures differed across seeds. Local practice withholds the leaderboard score. A balance seen only once at the end of an open attempt is recorded separately as the last pictured cash.

## Reproduce the comparison

On seed 181207 at 1.4 seconds, the 200 ms rule pressed left. The 100 ms rule pressed up and left on exactly the same pictures. The next pictured position was seven pixels left and seven up, exactly where the longer interval put it. The shorter interval put it six pixels away on each axis. [Previous decision](episodes/181207/base/24.jpg) · [Intermediate picture](episodes/181207/base/28-middle.jpg) · [Decision picture](episodes/181207/base/28.jpg) · [Next picture](episodes/181207/base/32.jpg)

The selected notebook also ran through the organizer’s local inference server for 30 game seconds. It made 149 decisions with zero agent errors or rejected inputs. The generated score row matched the gateway’s result. [Notebook fingerprint and gateway receipt](notebook-check.json)

Install Pillow. The command below rereads the HUD for every decision, relocates the player from the two rendered masks for every decision and intermediate picture, and checks the reported outcomes. Each `pixels.xz` holds the original 750 × 45 RGB HUDs and the lossless 200 × 125 brightness and hull masks used for steering. The sample full JPEGs include the ending HUD, a set of consecutive positions, and the first identical pictures that produced different movement keys when available.

```sh
python benchmarks/ship-motion/measure.py
```
