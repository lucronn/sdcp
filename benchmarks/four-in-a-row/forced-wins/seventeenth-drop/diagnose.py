"""Grade each possible 17th drop after checking the C++ referee on 48 solved games."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import subprocess

HERE = Path(__file__).resolve().parent


def bits(columns):
    return [sum(1 << (7 * col + row) for col, cells in enumerate(columns)
                for row, disc in enumerate(cells) if disc == player) for player in 'XO']


def diagnose(originals):
    cases = json.loads((HERE.parent / 'positions.json').read_bytes())['cases']
    moves = json.loads((originals / 'development-release.json').read_bytes())['moves']
    columns = [[] for _ in range(7)]
    for move in moves[:16]:
        col = columns[move['column']]
        assert len(col) == 5 - move['row']
        col.append({'player': 'X', 'computer': 'O'}[move['side']])
    inputs = [(i, *bits(case['board']), 100000) for i, case in enumerate(cases)]
    inputs.append((len(cases), *bits(columns), 600000))
    with TemporaryDirectory() as temp:
        exe = Path(temp) / 'disc-referee'
        subprocess.run(['c++', '-std=c++17', '-O3', HERE / 'diagnose.cpp', '-o', exe], check=True)
        rows = subprocess.check_output([exe], text=True, input=''.join(
            ' '.join(map(str, row)) + '\n' for row in inputs)).splitlines()
    assert len(rows) == len(inputs)
    for i, case in enumerate(cases):
        index, *scores = rows[i].split()
        assert int(index) == i
        assert {str(c): int(v) for c, v in enumerate(scores) if v != '-3'} == case['scores']
    index, *scores = rows[-1].split()
    assert int(index) == len(cases)
    scores = list(map(int, scores))
    assert scores == [-1,-1,-1,-1,1,-1,-1]
    return dict(verified_reference_positions=len(cases), columns_bottom_first=[''.join(col) for col in columns],
                ordinal=17, grades_left_to_right=scores, budget_per_column=600000)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('originals', type=Path)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    args.output.write_text(json.dumps(diagnose(args.originals), indent=2) + '\n')
