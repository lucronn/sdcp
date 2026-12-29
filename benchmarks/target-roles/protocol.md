### Four games registered before first play

Three independent coding agents wrote the games after the [notebook freeze](https://github.com/lucronn/sdcp/issues/395#issuecomment-8177173044). Their briefs specified the game types, inputs, clock and scoring display. They worked without access to either player or the results.

All three authors chose yellow targets and red mines independently. One even chose the title Pearl Drift again. Its HTML, instructions, paths and scoring example differ from the rematch. I asked one author to vary the visual theme after two proposed pearls. This is a narrow test of transfer.

I ran a six-second opening test on each game with an independent one-input program. All four earned exactly one point. Each recorded 116 pictures, 29 turns and 28 receipts. The slowest reply took 7.964 ms.

| Game | Seed | Plays first | Frame of first point in opening test | HTML SHA-256 |
| --- | ---: | --- | ---: | --- |
| Pearl Drift | 413474653 | #389 | 9 | `31bc771ea8e69941574ec4453491767c4362f3f873ce953cce28966fe7be60cc` |
| Sunbreak Range | 2192062924 | #395 | 11 | `9de85b69cf85114f51fe74820f33856fa89a831809bdb141224ca33dde032494` |
| Canopy Rally | 1486566948 | #389 | 25 | `7cdb323bb9486d699d3e88d8f5ab213e2516ce5e27cd161742ddb5ca7be3ec3f` |
| Scrap Orbit | 2963224715 | #395 | 11 | `854d8ebc495a8fc871291f6db8c86d872619276679a9c0ec2f77dfa3779448a9` |

I’ll compare each pair for 30 seconds per player with identical initial conditions at 640 × 400. Each reply has 200 ms. I’ll check that the pictures match until the first different response, grade all eight lights, check the input receipts and replay every action. Invalid runs stay in the log and I repeat them under the same settings.

#395 needs to improve on at least three rematches and two new games with no losses and complete evidence.

Registration SHA-256 `84a2b9597656da897f979dffc06ca8a4d10da7129bc986d97493569c3d5637aa`

Opening checks SHA-256 `d60bd1341232c6248390b469ce7acebd09b3cfe080d71772c1ebf8f6322b2968`
