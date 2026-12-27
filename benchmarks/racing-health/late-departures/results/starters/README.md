# Three other public games

Both frozen notebooks played each game for 30 seconds. The two sides matched on **447 decision pictures and 447 replies**. Each game delivered 596 original pictures and recorded 149 decisions, 148 follow-up receipts and zero input timeouts. The separate organizer replay returned the same controls for every request. The measurements below use the public practice scorer.

| Game | Released | Stripe check | Original cameras and receipts | Size and SHA-256 |
| --- | ---: | ---: | --- | --- |
| Blarglike | 15 | 15 | [Both runs](https://github.com/lucronn/sdcp/releases/download/green-stripe-check/starters-blarglike.tar.gz) | [Manifest](blarglike-archive.json) |
| Cavebots | 29 | 29 | [Both runs](https://github.com/lucronn/sdcp/releases/download/green-stripe-check/starters-cavebots.tar.gz) | [Manifest](cavebots-archive.json) |
| Asteroid Capitalist | $540 | $540 | [Both runs](https://github.com/lucronn/sdcp/releases/download/green-stripe-check/starters-asteroid_capitalist.tar.gz) | [Manifest](asteroid_capitalist-archive.json) |

Each archive stores identical files once. I checked all files against both original job artifacts, then fetched each public download and checked its SHA-256. After extracting a pair into its own directory, run the verifier with the extracted parent of `selected` and `trial`, the released practice source and the pinned organizer kit. [Notebook and source](https://github.com/lucronn/sdcp/releases/tag/green-stripe-check) · [Released practice source](https://github.com/lucronn/sdcp/releases/tag/faint-piece-colors) · [Public run](https://github.com/lucronn/sdcp/actions/runs/52069751367)

```sh
python ../../audit_pair.py starters asteroid_capitalist /path/to/pair /path/to/source /path/to/kit
```
