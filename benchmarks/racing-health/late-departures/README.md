# When the car and the stripe disagree

The driver gets a point estimate of the car’s center from the largest dense patch of car-colored pixels. The game supplies a second signal. The stripe stays green while the car is scoring and turns purple when it leaves.

On two earlier runs, the estimated center jumped outside the scoring lane while the stripe was still green. The car had no sideways keys scheduled. Its steering corrections pushed it off the stripe for **seven frames** in each recording.

| Earlier driver | Decision | Car x | Stripe x | Original steering | With the check | Purple in the original |
| --- | ---: | ---: | ---: | --- | --- | --- |
| Released | 403.20 s | 118 | 127.5 | Two ticks right | Hold | 403.50–403.80 s |
| Refill experiment | 542.60 s | 139 | 127.5 | Two ticks left, one up | Hold | 542.90–543.20 s |

The new check reads the green pixels in the middle of the same picture. It only discards the car estimate when the road is moving so fast that the next command would arrive after every visible obstacle had passed. It checks the next picture again. [Participant change](planner.patch) · [Boundary tests](test_fast_stripe.py)

I replayed **5,998 original replies** with both earlier participants. The table gives the first changed command when adding the check to each. The changed games need their own scores. [Camera and command measurements](diagnosis.json) · [Replay script](diagnose.py) · [Original recordings](../queued-refill/full/)

The contest candidate starts from the released notebook. Its build passed 1,016 installed tests with all seven native helpers. [Trial rules](protocol.md) · [Package hashes](package.json) · [First fresh games](https://github.com/lucronn/sdcp/actions/runs/52069751367) · [Project issue](https://github.com/lucronn/sdcp/issues/306)
