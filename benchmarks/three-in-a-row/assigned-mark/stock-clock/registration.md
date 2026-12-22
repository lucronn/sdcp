I’m testing the downloaded second-player release on the four standard ten-minute games. It passed all 596 decisions in the short games. The last release tested for the full ten minutes completed two games. Its successor added round continuation and has no full-run result of its own.

The first attempt uses the same six-core Debian ARM64 guest profile, 5 GiB of RAM, Chromium build, organizer ZIP, seeds and time limits. I’ll check both notebook saves, six compiled helpers and one persistent participant. Each game needs 600 game seconds, all 12,000 frames, at least 99% of 2,999 scheduled replies applied and zero callback errors, refused or dropped replies, input timeouts, wall caps or restarts. I’ll keep the original files even if a game falls short.

For the two games that previously stopped early, I’ll use the existing external three-second samples to compare the browser graphics process and participant by minute and check how often the guest was waiting for CPU. The samples measure CPU use, not individual frame latency. The entrant, organizer and observer are unchanged. The notebook's SHA-256 is `66749a054430baf595405886e75a73b3beb62912e0ae5f79ec46ce7bc60d7b19`.

[Released notebook](https://github.com/lucronn/sdcp/releases/tag/pictured-second-player) · [Last full measurement](https://github.com/lucronn/sdcp/tree/1a79aa8e/benchmarks/three-in-a-row/stock-clock)
