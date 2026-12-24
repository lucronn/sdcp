# Answer on the last light

The Simon player watches a sequence of colored lights, then clicks them back in order. The previous release waited for a timer after every sequence. The revised player knows how many flashes to expect from the round it just finished. Once it has seen every flash in order and the last lamp goes dark, it can answer. A missing picture or a different sequence makes it stop. The first round still waits because the start click also lights a lamp. [Player change](end-of-cue.patch) · [Conditions registered before play](registration.md)

On the first one-minute Mac game, the players received 84 identical pictures before they made different decisions. At 4.20 seconds the revised player answered. The earlier release waited until 4.60. Round seven ended at 26.8 versus 29.2 seconds. By the end the game showed 11 completed rounds against 10. These numbers come from the game's visible counter and the organizer's accepted clicks. The public organizer supplied no raw game score and wrote 0.0 to both output rows. [13-second side-by-side](../../../media/practice-demos/last-pictured-flash/answer-on-the-last-light.mp4) · [Measurements](diagnostic.json) · [Original camera and controls](https://github.com/lucronn/sdcp/releases/download/last-pictured-flash/mac-a.tar.xz)

## Two fresh sequences

| Board | Hosts | Round seven, earlier player | Round seven, revised player | Completed in one minute |
| --- | --- | ---: | ---: | --- |
| E | Mac and Ubuntu | 29.2 s | 26.8 s | 10 → 11 |
| F | Mac and Ubuntu | 29.0 s | 26.6 s | 10 → 11 |

On both fresh boards the first requested answer in each established round came 50 ms after the last lit picture, down from 450 ms. The opening kept its original delay. Each game supplied 299 replies and 1,196 camera samples. The scorer checked the full pictured sequence, the acknowledged color of each click and the counter in two consecutive frames. It checked the colors of unfinished answers separately. A click on the last turn can have no following acknowledgment. The scorer records such a request separately. [Mac round data](results.json) · [Mac counter crops](mac-counters.png) · [Ubuntu counter crops](linux-counters.png) · [Original Mac and Ubuntu games](https://github.com/lucronn/sdcp/releases/download/last-pictured-flash/memory-games.tar.xz)
