# When the car and the stripe disagree

**The new driver scored 3,533 to 3,530 on the public course.** I kept the existing contest notebook. Both new layouts tied and I had required at least one more win. [Watch the first turn](../../../media/practice-demos/racing-green-stripe/hold-the-line.mp4) · [Registered test](protocol.md) · [Decision](results/qualification.json)

| Ten-minute road | Released | Stripe check | Frames on green | Crashes | Original games |
| --- | ---: | ---: | --- | --- | --- |
| Standard | 3,530 | 3,533 | 11,745 / 11,753 | 0 / 0 | [Pair](https://github.com/lucronn/sdcp/releases/download/green-stripe-check/stock-off_line.tar.gz) · [Checksums](results/stock/off_line-archive.json) |
| New layout A | 1,908 | 1,908 | 11,230 / 11,230 | 1 / 1 | [Pair](https://github.com/lucronn/sdcp/releases/download/green-stripe-check/a-off_line.tar.gz) · [Checksums](results/a/off_line-archive.json) |
| New layout B | 3,505 | 3,505 | 11,671 / 11,671 | 0 / 0 | [Pair](https://github.com/lucronn/sdcp/releases/download/green-stripe-check/b-off_line.tar.gz) · [Checksums](results/b/off_line-archive.json) |

On the standard road, the drivers made the same moves for 403.20 seconds. At that point both saw the same picture. The released player turned right for two ticks and the revision held still. The first different picture arrived a quarter of a second later. The car in the original game went off the green line for seven frames. The revision picked up one more green frame at 574.40 seconds. The two cars finished **0.40 seconds** apart in time on green. [Both commands and every scoring difference](results/stock/stripe-difference.json) · [Film measurements](film.json)

The first fresh layout produced identical pictures and actions throughout. Both cars crashed at 335.30 seconds. Their best visible score was 1,908 just before the crash. On layout B they made 15 different decisions starting at 542.20 seconds and earned exactly the same green frames. [First layout](results/a/) · [Second layout](results/b/stripe-difference.json)

Each race replay matched all 2,999 original replies. I checked 11,996 delivered pictures per race against the organizer requests, read the visible scores and stripe colors again and matched 2,998 follow-up receipts per notebook. The practice scores come from the pictured game. The gateway returned a null raw score and a 0.0 placeholder. The other three games matched on 447 decision pictures, actions and scores. [Starter games](results/starters/) · [Recheck a downloaded pair](audit_pair.py) · [Comparison](verify.py)

## What the driver saw

The driver estimates the car’s center from the dense patch of car-colored pixels. The game supplies a second signal. The stripe stays green while the car is scoring and turns purple when it leaves.

On two earlier runs, the estimated center jumped outside the scoring lane while the stripe was still green. The car had no sideways keys scheduled. Its steering corrections pushed it off the stripe for **seven frames** in each recording.

| Earlier driver | Decision | Car x | Stripe x | Original steering | With the check | Purple in the original |
| --- | ---: | ---: | ---: | --- | --- | --- |
| Released | 403.20 s | 118 | 127.5 | Two ticks right | Hold | 403.50–403.80 s |
| Refill experiment | 542.60 s | 139 | 127.5 | Two ticks left, one up | Hold | 542.90–543.20 s |

The new check reads the green pixels in the middle of the same picture. It only discards the car estimate when the road is moving so fast that the next command would arrive after every visible obstacle had passed. It checks the next picture again. [Participant change](planner.patch) · [Boundary tests](test_fast_stripe.py)

I replayed **5,998 original replies** with both earlier participants. The table gives the first changed command when adding the check to each. [Camera and command measurements](diagnosis.json) · [Replay script](diagnose.py) · [Original recordings](../queued-refill/full/)

The experiment starts from the released notebook. Its build passed 1,016 installed tests with all seven native helpers. [Trial rules](protocol.md) · [Package hashes](package.json) · [First fresh games](https://github.com/lucronn/sdcp/actions/runs/52069751367) · [Project issue](https://github.com/lucronn/sdcp/issues/306)
