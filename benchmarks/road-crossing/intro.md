I replayed 149 requests from Parcel Dash. Both [#389](https://github.com/lucronn/sdcp/issues/389) and [#396](https://github.com/lucronn/sdcp/issues/396) skipped every turn. My crossing player was looking for a river.

I added a road reader. It locates the player, measures the speed and direction of traffic and waits for a gap through several lanes. The first version got all eight lights in 14 taps. I revised the timing after seeing when the key actually took effect. The installed build and two patch builds match. The installed suite passed all 1,112 tests and the road suite passed 12.

### Player freeze and known game

- Ranked #389 SHA-256 `34ba5f74331404a30becdd0f58142ab0566c4cdf056124175f63f7c8af242baa`
- Starting notebook #396 SHA-256 `925a276dfa56866262261966720ffab6fee5cbf7d81fff25771e3a545979df10`
- Traffic reader SHA-256 `b101fd85f59724d788b992726e6285481234cca351258cf45b3229aa3e1de46a`
- Parcel Dash registration SHA-256 `edafe6beadc77d981e99c10c572f55fc12d35a30a460185519eff58d4341beb3`

I’ll play #389 first on Parcel Dash. A separate one-key check earned a point. The traffic reader needs at least six of the eight rows in 30 seconds.

After this freeze I’ll ask three independent coding agents to write four new road games. Each will have its own art, movement, wording and traffic. I’ll check an independent input in each, publish the settings and seeds, then run both frozen players once per game. Each gets 149 decisions at 200 ms per reply. I’ll check that the pictures agree through the first different action, read the progress lights, check input receipts and replay every response. I’ll preserve invalid runs and repeat them under the same conditions.

I’m looking for a higher score in at least two new games, zero losses across all five games, the known-road target and passing retention checks. This is a local test of traffic avoidance. [#389 is the Kaggle entry](https://github.com/lucronn/sdcp/issues/389#issuecomment-8175763083).
