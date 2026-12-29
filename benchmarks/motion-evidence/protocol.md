### Four games registered before first play

Three independent coding agents wrote these games after the [notebook freeze](https://github.com/lucronn/sdcp/issues/393#issuecomment-8176221294). They knew the game types and the score display. I kept the player code and results out of their briefs. In a separate six-second test, one input earned one point in each game. Each test recorded 116 pictures, 29 decisions and 28 receipts. The slowest reply took 4.151 ms.

| Game | Seed | First player | First point in opening test, frame | HTML SHA-256 |
| --- | ---: | --- | ---: | --- |
| Copper Tide | 2143714890 | #389 | 38 | `4ea3f4eb02398f6850530d45497b93e53e80b0426fbd10e64f03158cddc952b3` |
| Jade Wake | 2651737375 | #393 | 9 | `c80383f3df3784eef4b977f5671cc12058bb4c046db85f65491cea9b99da7766` |
| Tidekeeper | 1055324885 | #389 | 37 | `0c4b88eb3b419cc9828721df84f78548b82b5bde99de995019dfad451987a8dd` |
| Thorn Orchard | 79600627 | #393 | 9 | `fb11ecf6fca80e1e3388473b92d7d10e1ba467fd6163b88cf7a51d27a077433a` |

Both notebooks get 30 seconds per game at 640 × 400. I’ll check matching pictures up to the first different action, read the eight lights, enforce the 200 ms deadline and replay every response. I’ll preserve invalid runs and repeat them with the same settings.

To advance, #393 must score higher in at least three of the four rematches and two of these four games. Any loss or unverified comparison keeps #389 in the practice slot.

Registration SHA-256 `5dfbb72c7202f5f8d8003122dded43c687865222386e968a28ea940973f3f5ec`

Opening report SHA-256 `8d56d004c10a4f79deb3380ac3ccc07b32a512930b5eac47cd1b1de44ff7b409`
