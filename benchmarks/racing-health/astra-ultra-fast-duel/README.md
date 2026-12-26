# Inside the turn

Two independent, one-minute runs of the organizer’s *Off Line* racing game. SDCP uses the selected contest notebook’s specialized local policy. GPT-6.3 Astra uses one hosted session with Ultra effort and Fast service. Both games used the same seed, organizer version, Mac, legal controls and 20 Hz clock. [Play the narrated comparison](https://lucronn.github.io/sdcp/#replay-5f5302979c1f3683) · [Download the 1080p film](https://github.com/lucronn/sdcp/releases/download/astra-ultra-fast-duel/inside-the-turn.mp4) · [Read every public caption and call](transcript.md)

| One 60-second course | SDCP | GPT-6.3 Astra |
| --- | ---: | ---: |
| Best verified score visible on camera | 350 | 46 |
| Returned driving calls | 297 | 7 |
| Calls applied within the episode | 297 | 6 |
| Median dispatch to command | 1.83 ms | 1.94 s |
| 95th percentile, nearest rank | 3.46 ms | 177.17 s |

Two identical Space presses opened each game and are excluded from the call statistics. One returned Astra call arrived after the game ended. Its image came from 21.60 seconds on the game clock. It was dispatched at 23.20 seconds and took 177.17 wall seconds. Astra’s median among the 6 calls the game accepted was 1.94 s. The film holds the last supplied photo as the road moves. The public transcript labels the late reply after the finish. [Measurements](results.json) · [Organizer receipts and tool arguments](transcript.json)

## In the film

| Film time | What to watch |
| --- | --- |
| 0:00 | Meet the two drivers. |
| 0:05 | One uninterrupted minute, both game clocks at normal speed. Each live road is a crop of the actual camera. |
| 1:05 | SDCP’s frame 96 beside its steering masks. The organizer’s key log shows Left, neutral, Right and Down over four frames. |
| 1:13 | The photo Astra received beside the live road when its second drive call came back. |
| 1:21 | Scores, median times and in-time driving calls for both cars. |

The green stripe earns points. Orange squares cause damage and blue squares restore health. Best verified score uses the highest corroborated HUD points or result card within the minute, even if the car then crashed and restarted. The scored frames and exact scoreboard readings are in the [original recordings](https://github.com/lucronn/sdcp/releases/download/astra-ultra-fast-duel/inside-the-turn-evidence.tar.gz). This is one local practice comparison on a fixed course.

## What the panels show

Each turn carried the current organizer JPEG and public observation fields, including clock, keys and queued program. Both drivers kept their own state across turns. The host supplied a single picture per turn. The two starting screens and first driving picture match byte for byte. Astra’s full input photo is resized for the panel. Its public caption appears when its tool returns.

SDCP’s steering mask shows the actual first inputs to its route planner. The audit reconstructs them by running the selected code on the original camera bytes. When only the color reader ran, the panel shows that read. The white cross marks the measured car center. All 297 replayed driving commands matched the live commands. [Readback code](audit.py)

Astra’s captions are its verbatim public statements from the drive tool. SDCP’s captions describe measured features. The full transcript records keys, translated organizer commands, call and turn IDs, frame hashes and receipts. The organizer applies changes on a four-frame grid, so a returned command can differ from the keys held in that frame. [Public transcript](transcript.md) · [Narration captions](narration.vtt)

SDCP timing covers its local policy function. Astra timing runs from turn dispatch until the public drive call, including network round trip, inference and caption generation. Reading the receipt and closing each hosted turn happened while the game continued, before dispatching the next picture. [Race runner](race.py) · [Astra tool and settings](model_lane.py)

## Replay the evidence

Download and extract the [evidence bundle](https://github.com/lucronn/sdcp/releases/download/astra-ultra-fast-duel/inside-the-turn-evidence.tar.gz). It includes the independent cameras, original per-frame manifests and keys, public commands, receipts, mask images, organizer harness, selected notebook, installed participant modules and narration audio. The installed native helpers are from the recorded Apple Silicon run. The game ran for 1,200 frames per side. [Release](https://github.com/lucronn/sdcp/releases/tag/astra-ultra-fast-duel)

On the recorded platform, use Python 3.12 with the organizer dependencies, Pillow and NumPy. The film renderer also uses FFmpeg and the [typefaces tracked with the site](../../../site/fonts/). From the extracted directory, run the following commands.

    python study/audit.py . runtime participant study
    python study/film.py . study /path/to/sdcp/site/fonts output

The selected notebook’s SHA-256 is a60381c8f06a3924ddf6f38abbe0ad873b0498484e14d8b27f39efa4a49ee176. The session reported model gpt-6.3-astra, ultra effort and priority service. [Issue 275](https://github.com/lucronn/sdcp/issues/275)
