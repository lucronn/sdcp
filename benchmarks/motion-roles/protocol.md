### Four games registered before first play

Three independent coding agents wrote these games after the [notebook freeze](https://github.com/lucronn/sdcp/issues/392#issuecomment-8175553570). They knew the game types and the score display. I kept the player code and results out of their briefs. In a separate six-second test, one input earned one point in each game. Each test recorded 116 pictures, 29 decisions and 28 receipts. The slowest reply took 13.674 ms.

| Game | Seed | First player | First point in opening test, frame | HTML SHA-256 |
| --- | ---: | --- | ---: | --- |
| Last Light | 3625193022 | #389 | 36 | `bfc7b66db0149c35e26f892f8e7b0216d0b9b0c03d8786592a227b22603bb5e4` |
| Flare Bay | 2122392304 | #392 | 9 | `ebdf85f9e40f92cd72108cf00fd9b4761e99e3b93ee32f068ea6c893ee8c0b81` |
| Mesa Rally | 3977387492 | #389 | 28 | `88e38b4d47b9a78391f34535e9f31c0045946522447b6aae5d5e07d7d3c44613` |
| Abyssal Ping | 761956750 | #392 | 11 | `743be00a297afc6d945521a847082174d2476c6a8923edd4693bdc1cd470c75c` |

Both notebooks get 30 seconds per game at 640 × 400. I’ll check matching pictures up to the first different action, read the eight lights, enforce the 200 ms deadline and replay every response. I’ll preserve invalid runs and repeat them with the same settings.

To advance, #392 must score higher in at least three of the four rematches and two of these four games. Any loss or unverified comparison keeps #389 in the practice slot.

Registration SHA-256 `7cc6e8408e97adb4616fa97280b1978815b44a1b983ca70969473b344509d708`

Opening report SHA-256 `eda02acd963bfb7c30f9eda419d7d8bc68a9648da6261f9675f0038965be670c`
