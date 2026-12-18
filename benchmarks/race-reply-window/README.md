# When the steering reaches the finish screen

A game can end while GPT is thinking. In the previous eight races, eight steering commands reached the game after it was already showing a score card.

The standard competition callback held the same picture for **854 ms** in a live probe. The driver returned an ordinary skip to keep its current keys. Its next callback received frame 32, one game-second after the frame 12 it had been holding. [Original packets and receipts](probe/probe.json)

I checked the last decision point before each of 17 archived road-steering commands arrived. On seven of the eight stale turns, the last two pictures already showed the same finish score. On one the picture changed too late. All eight commands delivered on a road passed this check. One more reached a menu without a confirmed finish score. Those earlier drivers were still waiting on GPT during the interval. [Every command and picture number](archived.json) · [Original race recordings](../held-out-racing/races)

Run `python3 benchmarks/race-reply-window/archive.py` with Pillow installed to reproduce the counts and test how the guard handles missing pictures, a gap, an unreadable score or a restart key. [Driver code](guard.py) · [Live comparison rules](https://github.com/lucronn/sdcp/issues/10#issuecomment-7833373215)
