"""Collect the organizer's practice receipts and both local duration logs after a run."""
import gzip
import json
from pathlib import Path
import sys


def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def collect(folder):
    receipt = json.loads((folder/'practice.json').read_text())
    episodes = receipt.get('episodes', [receipt])
    details = json.loads((folder/'gga_run_details.json').read_text())['per_game_results']
    cadences = {r['game_id']:r['cadence_stats'] for r in details}
    raw = folder/'notebook/agent-timings.jsonl'
    collected = []
    for episode in episodes:
        root = folder/episode['evidence_directory']
        joined = root/'decision-timings.jsonl'
        turns = lines(root/'turns.jsonl')
        collected.append(dict(practice={k:episode[k] for k in (
            'game','game_s','steps','agent_errors','refused','dropped','wall_capped_s','notebook_sha256',
            'source_sha256','gateway_reading','practice_score','decision_timing') if k in episode},
            cadence=cadences[episode['game']], turns=turns, decisions=lines(joined) if joined.exists() else None))
    return dict(server=lines(raw) if raw.exists() else None, episodes=collected)


if __name__=='__main__':
    value = json.dumps(collect(Path(sys.argv[1])), separators=(',', ':')).encode()
    Path(sys.argv[2]).write_bytes(gzip.compress(value, mtime=0))
