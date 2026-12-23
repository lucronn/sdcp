# The racer waited for the same crash three times

The car can afford one hit when its health is full. On road 473280 it took that offer just as four orange obstacles came down the stripe. I replayed its original pictures and steering on all three lives. It chose to wait each time. With the usual obstacle penalty, the same route planner chose **wait, down, left, left**. Eight frames later, the unchanged car’s pictured health was 58%, 63% and 58%. [Original pictures, orange boxes, health and queued keys](choices.json) · [Play the 30-second comparison](three-crashes.mp4)

## Change one reply

I changed that one response in three independent, two-minute Linux games. Every subsequent control came from the selected notebook. A picture from an earlier experiment could trigger one steering reply in each diagnostic. This code stays outside the contest entrant.

| Changed life | Request | First changed picture | Original crash score | Changed score at the two-minute finish |
| --- | ---: | ---: | ---: | ---: |
| 1 | 33.60 s | 33.90 s | 218 | **675** |
| 2 | 71.80 s | 72.10 s | 214 | **452** |
| 3 | 110.00 s | 110.30 s | 212 | **243** |

The first-life change gave the car **675 points with zero crashes**, up from its original best of 218 with three crashes. The first 677, 1,441 and 2,205 pictures matched in the three separate games, and each received all 599 decisions. The later changes had less race time left to earn points. [Measured prefixes, accepted keys and full scores](results.json) · [Original recordings](archives.json) · [Photographed result cards](scorecards.png)

## Did an earlier turn matter?

Four earlier first-life decisions had also changed on all three archived lives when I raised the obstacle penalty. None of the four single substitutions kept the first life going longer. Two changed the later lives considerably.

| Changed reply | First-life points | First crash | Full-race best | Total crashes |
| --- | ---: | ---: | ---: | ---: |
| 2.00 s | 217 | 38.25 s | 458 | 1 |
| 13.40 s | 195 | 35.40 s | 218 | 3 |
| 17.00 s | 222 | 38.25 s | 222 | 3 |
| 17.20 s | 221 | 38.25 s | 463 | 1 |

The unmodified control missed its second and third scheduled decisions. The repeat matched all 599 original replies and all 2,396 native pictures. The archived baseline used for every intervention had a complete clock. [First attempts](first-results.json) · [Repeat rule](repeat.md) · [All original runs](archives.json)

I then built a general reader that counts obstacles already visible ahead of the car. It takes the same steering decision using the picture and the keys already queued. [General change and qualification](traffic/registration.md)

To rebuild the eight notebooks and replay the evidence, install Python 3.12, the [practice dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), a C compiler, libjpeg, patch and zstd. Run this command from the study directory with a new output path.

```sh
python verify.py /tmp/sdcp-three-crashes
```
