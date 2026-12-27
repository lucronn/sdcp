# Buying the same generator

On the March Cavebots map both players moved the pointer to the same building site at **15.8 seconds**. The game showed a generator for one iron and six stone. At 16.0 seconds both saw exactly the same picture. The selected notebook waited. The trial had two consecutive pictures with the same offer and an acknowledgment that the pointer move had landed. It pressed Q. [Watch both games at quarter speed](https://lucronn.github.io/sdcp/#replay-a0b3307b4f4bf3ff) · [Frozen test](protocol.md) · [Notebook change](reader.patch)

| March practice game on Mac | Q pressed | First picture confirming payment | Stone before → after | Blocks excavated | Buildings bought |
| --- | ---: | ---: | ---: | ---: | ---: |
| Selected | 16.6 s | 17.0 s | 8 → 2 | 11 | 1 |
| First visible offer | 16.0 s | 16.4 s | 8 → 2 | 11 | 1 |

Both games lasted 30 seconds. Each player answered all 149 decisions and had 148 confirmed prior inputs. The first different decision was frame 320. The first different decision picture arrived on frame 328. The same-site payment was 0.60 seconds earlier. Both showed 29 seconds of continuous battle and the organizer recorded 0.0 with no raw score. [March timings and verified photo digests](mac-march.json) · [All 999 installed tests](tests.txt) · [Ubuntu comparison](https://github.com/lucronn/sdcp/actions/runs/52037361194)

The film shows 15 decision pictures from each game. Each picture is held for 0.8 seconds, giving quarter-speed playback. The stone counter comes directly from that picture. The Q and payment captions use the original input and debit receipts. [Frame list](film-inputs.json) · [Film generator](film.py)

On two older ten-minute games, the selected player approached 189 sites. Looking only at the pictures and receipts available at each first decision, the trial found 10 early offers. The selected player went on to pay for all 10, each time three decisions later. The original player made 25 purchases in total. This check reproduced all 5,998 original moves and measured when the new reader could see the offer. Only the live comparisons measure the effect of spending earlier. [Every site visit](recorded-offers.json) · [Replay the check](recorded_offers.py)
