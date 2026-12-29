### Four games registered before first play

Three independent coding agents wrote these games after the [notebook freeze](https://github.com/lucronn/sdcp/issues/391#issuecomment-8175111413). They knew the game types and the score display. I kept the player code and results out of their briefs. In a separate six-second test, one input earned one point in each game. Each test recorded 116 pictures, 29 decisions and 28 receipts. The slowest reply took 7.17 ms.

| Game | Seed | First player | First point in opening test, frame | HTML SHA-256 |
| --- | ---: | --- | ---: | --- |
| Floe Volley | 1120938110 | #389 | 35 | `d6b1636fbee465b18169817e64a41955951547cb8079b98b542b70cefc325481` |
| Tideglow | 2841573677 | #391 | 9 | `f639c3de19d7ac4b288fbd428a1d7651c6a50017858636d23eebe6205a82fe7c` |
| Glass Tide | 3757010376 | #389 | 33 | `1c91095ae1af8a0294d29a21b4668cd200242cbbf2f106c386fdd0512a849a23` |
| Skyfair | 1413992165 | #391 | 9 | `59ef23f339f6d6101001e09d4b826f768132728bdcb34a04175328e8a9bf4715` |

Both notebooks get 30 seconds per game at 640 × 400. I’ll check matching pictures up to the first different action, read the eight lights, enforce the 200 ms deadline and replay every response. I’ll preserve invalid runs and repeat them with the same settings.

To advance, #391 must score higher in at least three of the four rematches and two of these four games. Any loss or unverified comparison keeps #389 in the practice slot.

Registration SHA-256 `7c2d96b3fa7ba3edb43afb32d87de088297aa550441c955b92860ae5d9aa8fc8`

Opening report SHA-256 `f4c5b5d1a61321ae18a26ea54803d2d17ba475fe0fdc5a37491af3f01b97eca4`
