# Ranked Vision v5 input replay

The two archives contain the GPU and Mac input ledgers, camera hashes, pictured score witnesses and sampled JPEGs. Each run uses the eight games and one seed from its numbered Kaggle practice notebook. The Mac replays previously acknowledged inputs through the released organizer.

Run the public verifier from the repository root with Python 3.12 or later, NumPy and Pillow.

```sh
python3 benchmarks/local-competition-judge/replay_evidence.py verify benchmarks/ranked-vision/dec31/v5-input-replay/points-practice.tar.gz --benchmarks benchmarks
python3 benchmarks/local-competition-judge/replay_evidence.py verify benchmarks/ranked-vision/dec31/v5-input-replay/points-fresh.tar.gz --benchmarks benchmarks
```

The expected output for each command is recorded with its archive digest. [First seed](points-practice-verification.json) · [Second seed](points-fresh-verification.json)
