"""Evaluate each frozen policy on independently drawn JPEG racing courses."""
import argparse
import json
from pathlib import Path
from generated import Course, policy

class ScrollingCourse(Course):
    def __init__(self, seed, changing):
        self.distance = 0
        self.changing = changing
        super().__init__(seed)

    def visible(self):
        for tile in self.tiles:
            y = tile[1] + self.distance
            if not tile[5] and -12 < y < 268:
                yield tile, y

    def apply(self, tick):
        if self.changing:
            # Switch at varying points, while keeping the same car controls.
            first = 100 + self.seed % 93
            second = first + 180 + self.seed % 127
            self.distance += 6 if tick < first else (7.5 if tick < second else 9)
        else:
            self.distance += 6
        super().apply(tick)

def run(agent, layout):
    game = ScrollingCourse(layout['seed'], layout['course'] == 'changing')
    player = agent()
    while game.tick < 1200 and game.hp:
        action = player.step(game.observation(), [])
        if action.tool not in ('skip', 'sequence'):
            raise ValueError(action)
        game.advance(action)
    return dict(**layout, score=game.score, survival_frames=game.tick, hit_frames=game.hits,
                potions=game.potions, health=round(game.hp,2))

if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('policy')
    parser.add_argument('out')
    parser.add_argument('start',type=int)
    parser.add_argument('end',type=int)
    args=parser.parse_args()
    with Path(args.out).open('x',buffering=1) as stream:
        agent=policy(Path(args.policy).resolve())
        for layout in json.loads(Path('layouts.json').read_text())[args.start:args.end]:
            print(json.dumps(run(agent,layout)),file=stream)
