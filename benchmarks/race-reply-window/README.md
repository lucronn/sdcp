# When the steering reaches the finish screen

## Full side-by-side replay

[![Both drivers on the first course](../../media/racing-progress-full.jpg)](https://github.com/lucronn/sdcp/raw/refs/heads/main/media/racing-progress-full.mp4)

The 2:12 film plays both complete one-minute courses at game speed. The left driver forwards every completed model reply. The right driver can discard an old steering command when the latest game pictures show a finish. Both use the same GPT and SDCP road measurements.

| Time | In the film |
| --- | --- |
| 0:00 | Earlier screenshot timing test |
| 0:05 | Course A starts |
| 0:11 | Steering arrives on the 27-point finish screen |
| 0:29 | The 25-second wait on the 85-point finish |
| 1:05 | Course B starts |
| 2:05 | Scores and restart times |

With FFmpeg, Python and Pillow installed, run `python3 benchmarks/race-reply-window/full_film.py` to compare both decoded boards with all 4,800 original game pictures in order.

## Four live races

The guard discarded **2** steering replies on confirmed finish screens. Stale steering reached the game 2 times with the guard switched off and 0 with it on. Mean time back to the road was **2.96 seconds** and **2.34 seconds**, respectively, using the four-second cap. Course B fell from 91 points to 46, so the candidate stays in the practice driver.

| One-minute practice race | Forward reply | Check for a finish |
| --- | ---: | ---: |
| Course A peak | 78 | 85 |
| Course B peak | 91 | 46 |

In the first intercepted reply, GPT saw the road at 5s. At 6s the latest two pictures both showed a 27-point finish. The driver discarded the arrow and asked GPT for a new move. In another attempt, the game stayed on an 85-point finish for **25.35 seconds**. The offline notebook chose Space on the same original picture. The hosted driver was still waiting.

[![The road GPT saw and the actual finish screen](../../media/finish-before-steering.jpg)](https://github.com/lucronn/sdcp/raw/refs/heads/main/media/finish-before-steering.mp4)

Both drivers kept one GPT request in flight and continued receiving pictures. The control forwarded every completed reply. Among finishes with a fresh model reply, the median wait from the first confirmed public packet to that reply was 2.40 seconds with the control and 1.72 seconds with the guard. The latest picture used to check a reply was 0.20 game-seconds old when the input took effect (median).

Each version ran for two minutes with the same GPT, instructions, road measurements and limit of 30 calls per race. The control made 45 calls and the guard made 35. 2 guard calls began immediately after it discarded an arrow. The referee recorded all 4,800 game frames. Of 8 control finishes and 9 guarded finishes, 1 and 1 remained on screen at the end. The capped calculation omitted 0 and 0 finishes with less than four seconds of follow-up and no observed restart. [All four recordings and decisions](races) · [Score and timing calculations](live-results.json) · [Next experiment](https://github.com/lucronn/sdcp/issues/11)

Run `python3 benchmarks/race-reply-window/test_driver.py` to exercise the participant callback on the same recorded model reply in both modes. Run `python3 benchmarks/race-reply-window/live.py` to replay every packet, applied key, printed score and restart. The score audit retains missing digit reads and checks independently recognized score-card pixels.

## The earlier steering commands

A game can end while GPT is thinking. In the previous eight races, eight steering commands reached the game after it was already showing a score card.

The standard competition callback held the same picture for **854 ms** in a live probe. The driver returned an ordinary skip to keep its current keys. Its next callback received frame 32, one game-second after the frame 12 it had been holding. [Original packets and receipts](probe/probe.json)

I checked the last decision point before each of 17 archived road-steering commands arrived. On seven of the eight stale turns, the last two pictures already showed the same finish score. On one the picture changed too late. All eight commands delivered on a road passed this check. One more reached a menu without a confirmed finish score. Those earlier drivers were still waiting on GPT during the interval. [Every command and picture number](archived.json) · [Original race recordings](../held-out-racing/races)

Run `python3 benchmarks/race-reply-window/archive.py` with Pillow installed to reproduce the counts and test how the guard handles missing pictures, a gap, an unreadable score or a restart key. [Driver code](guard.py) · [Live comparison rules](https://github.com/lucronn/sdcp/issues/10#issuecomment-7833373215)

![Two original examples at the final check and at application](last-check.png)
