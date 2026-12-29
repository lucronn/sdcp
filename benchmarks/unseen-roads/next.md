### Player freeze for the next attempt

The [last instruction fix](https://github.com/lucronn/sdcp/issues/397#issuecomment-8178724321) changed zero decisions on the second set. I’ve now separated direction keys from destinations and changed how SDCP reads the first reward for entering a lane. I also added two narrow scans when paint obscures motion at the center of a lane. The player checks that both scans agree and treats the entire visible outline as occupied.

Two patch builds and the installed build produced the same file. The installed suite passed 1,112 tests. All 230 regressions and the four crossing suites passed, including 17 new checks.

I’ll run the new player once on Parcel Dash and both previous sets, using the original #389 recordings and opening checks. These are nine familiar games. Then three independent agents will write four new games after the freeze. I’ll publish the game hashes and controls before either player tries the new set.

The same target applies. I need six rows on Parcel Dash, two higher scores on the four new games, no losses on that five-game comparison and successful retention checks. I’ll report the other eight repeats separately. Each run has 149 requests in 30 seconds with a 200 ms deadline per reply. The earlier unseen results stand.

- New player SHA-256 `ee8983ab5844b01fcfd31b0ec8d7f96e6869a1ddae9809e18319f842871b2397`
- Ranked #389 SHA-256 `34ba5f74331404a30becdd0f58142ab0566c4cdf056124175f63f7c8af242baa`
- Parcel Dash registration `88615f6d6ca5612f7ecd2b9eebb26f03d41f9a8885adb451630aaeb68d0b9442`
- Original four repeats `ce0acd5f7aa00094bf3dc1f942f9e3b91b64227b5be0413ba3eed40146842ce9`
- Second four repeats `6f721fd0d3c00996cd22c40a926b1223bdc504b00066906c7c6e61c68b322d5a`
