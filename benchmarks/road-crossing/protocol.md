### Four roads, registered before play

The [frozen traffic reader](https://github.com/lucronn/sdcp/issues/397) crossed Parcel Dash in 9.45 game seconds. It took eight taps. The ranked player waited for all 149 turns.

Three independent coding agents wrote the four games after I froze the player. One wrote the last two. I specified the crossing directions, control families, two settings, eight rows, the score display and an opening long enough to test one hop. The authors chose the art, wording and traffic. These are variations of one task.

I tested a single tap in each game at frame 4. Each six-second check earned one light. The slowest response took 5.53 ms.

| Game | Seed | First player | First light at frame | HTML SHA-256 |
| --- | ---: | --- | ---: | --- |
| Pinebell Pass | 2814910005 | #389 | 8 | `05d3bed979d08a83302c839dfee8c7f8ffca32fe790845b4b9b49044e5d406e8` |
| Quay Shift | 2668747018 | #397 | 8 | `1f5b1d83dddb57bbdb9e4655257a7378c886c14f123abde1bce86c056443169e` |
| Cabana Crab | 1650682259 | #389 | 8 | `c45734a4cc365f07fe82382cb5628a9e1da927407a77a6390d9d34de078428df` |
| Lunar Commute | 1807663592 | #397 | 8 | `e225c3b82eb0aaf65d3ca62b787d61f3c9fa66d292394626ffcfd2fd4fee79b0` |

Each player gets one 30-second run per game. I’ll count the furthest safe row from the lights, check all 149 decisions against the 200 ms deadline and replay each recorded turn. The threshold is two higher scores on new roads, zero losses over all five pairs and passing the earlier checks.

- Registration SHA-256 `d965df84de3bd9f05f02534448ed9d0ab2f898cf6e09aa871d187380e2df05ab`
- Opening checks SHA-256 `daf14f7fd993ab5e2fc3579065fd6ca06536a116c20bbe292b3a161866631799`
