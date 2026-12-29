### Four new games, registered before play

I tested the [frozen instruction repair](https://github.com/lucronn/sdcp/issues/397#issuecomment-8178593999) on Parcel Dash first. Eight taps took it all the way across in 9.45 game seconds. #389 first, then the repair. Both 149-turn replays matched.

Three independent agents then wrote these four games without seeing SDCP or the earlier games. One wrote the last two. I specified four directions, the control families, the scoring lights, a safe first hop and the rendering requirements. The authors picked their own gameplay details, writing and graphics. I kept the four positions, seeds and alternating order from the original comparison. The game files and instructions are new.

A single independent keypress earned one light in every game. Each check lasted six seconds. The slowest of those replies took 8.30 ms.

| Game | Seed | First player | Frame of first light | HTML SHA-256 |
| --- | ---: | --- | ---: | --- |
| Quay Crab | 2814910005 | #389 | 8 | `6ba367b10f9782140fbcbbd486ccdd991b8709892213ed6954eef2fdfe534dc9` |
| Gecko Gap | 2668747018 | Revised reader | 8 | `dc78f881b01b08abe744d2c002b96f99755a22e2cba021474288ce201ea3fd4d` |
| Ferry Fox | 1650682259 | #389 | 8 | `0511462b8a5c89647e1d6f525224e4844da41c42b4f24245030f96a7c3abbf5b` |
| Orbit Diner | 1807663592 | Revised reader | 8 | `97e35633140258c2dcd7ca63f850002b982e85a9441cdcb2de346e9772801c29` |

Each gets 30 seconds. I’ll read the furthest row from the lights and require two higher scores, no lower score, the known-game target and the earlier checks. As a separate diagnostic, I’ll also replay the earlier traffic reader on each recording up to its first different action. That can show whether changing the instruction reader mattered on these pictures.

- Registration SHA-256 `8b54e58385c34db2cbbf91ed8467875ce24cf3120c867cc2e1d4fe9a4c9a4b3d`
- Opening checks SHA-256 `7093a0976067391ab6a56e718a9606e44e1cea335f95241a0015e8a6d7db7b53`
- Earlier traffic reader SHA-256 `b101fd85f59724d788b992726e6285481234cca351258cf45b3229aa3e1de46a`
