# Replay an original Off Line race through a contest notebook

The tagged notebook was downloaded and rebuilt on Ubuntu x86-64. I started a fresh participant for each of the four original one-minute games and sent its recorded pictures, clocks, pending input and tool catalog through the organizer's normal prediction endpoint. The notebook returned **1,196 of 1,196** recorded actions exactly. [Watch both courses](two-fresh-courses.mp4) · [Hosted replay](https://github.com/lucronn/sdcp/actions/runs/50883276181) · [Original Linux result](first-linux/relay.json) · [Tested release](https://github.com/lucronn/sdcp/releases/tag/bounded-racing-car-search)

## First Linux replay

| Live recording | Requests sent to the endpoint | Exact recorded replies | First differing frame |
|---|---:|---:|---:|
| Course A, previous release | 299 | [299](first-linux/A-parent.jsonl) | None |
| Course A, smaller search | 299 | [299](first-linux/A-candidate.jsonl) | None |
| Course B, smaller search | 299 | [299](first-linux/B-candidate.jsonl) | None |
| Course B, previous release | 299 | [299](first-linux/B-parent.jsonl) | None |

I also replayed the same download on an Apple silicon Mac using the original Kaggle ZIP. All 1,196 parsed request and reply records matched Linux, including action parameters. Key order in some JSON objects differed between hosts. [Mac endpoint result](other-host/mac.json) · [Four per-course comparisons](other-host/comparison.json)

The first race recorder only saved the opening clock and omitted the remaining key-hold time and older camera strip. The updated recorder restored each request and checked it against the packet supplied to the organizer endpoint before forwarding it. 292 turns reported a running key program and 0 included a picture older than the normal between-turn camera strip. The delivered countdown went from 59.8 to 0.2 seconds in each recording. [Recorder change](https://github.com/lucronn/sdcp/commit/20b869045e8de650e5fa9995ec489c8661a1c106) · [Check registered before the races](https://github.com/lucronn/sdcp/issues/96#issuecomment-7923913083)

The 32.4-second recording plays both courses at 4× speed. Each pair shows the previous and trial players in two separately played races with the same seed. The two players matched on every one of the 598 live decisions across the two courses. All 2,392 corresponding camera frames also matched byte for byte. I compared 18 decoded video panels with their original JPEG crops. [Picture references by video frame](film-frames.json) · [Film check](film-check.json) · [Original scores and recordings](../fresh-races/)

## Reproduce

This command starts the downloaded participant and sends the captured requests through the organizer's prediction endpoint. It restores the actual per-turn clock, remaining key-hold time, both camera strips, previous input receipt, held keys and tool catalog. Each game gets a fresh participant. The recorded answer is used to check the returned action after the call.

Use the Python dependencies in the [stock Linux environment](../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). Supply a contest notebook, its matching source release for the practice launcher, and a race archive made by the complete recorder. Choose a new output directory.

```sh
python replay_notebook.py sdcp-contest.ipynb practice-source.tar.gz races.tar.xz replies
```

The command verifies the SDK sources and public game registry against the original Kaggle kit. To work offline, append `--kit /path/to/generalist-gaming-agent.zip`. The output includes every requested and returned action, the first difference in each run, and the original request and image hashes. A different action can affect subsequent gameplay, so later replies are comparisons on the recorded course. The older race archives omitted some observation fields and cannot support this full-request check.

Verify the saved Linux results with `python verify.py ../fresh-races/races.tar.xz first-linux`.
