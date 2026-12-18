"""Independent rolling JPEG courses for checking steering as the field accelerates."""
import json
from pathlib import Path
import sys
from generated import policy
from transfer import ScrollingCourse

class FastCourse(ScrollingCourse):
    def apply(self, tick):
        # The shared fixture's motion is six pixels per tick on a steady course.
        speed = self.rates[min(len(self.rates) - 1, tick // 180)]
        self.distance += speed - 6
        super().apply(tick)

def run(agent, seed, rates):
    game = FastCourse(seed, False)
    game.rates = rates
    driver = agent()
    while game.tick < 1100 and game.hp:
        game.advance(driver.step(game.observation(), []))
    return dict(seed=seed, rates=rates, score=game.score, survival_frames=game.tick, hits=game.hits, potions=game.potions)

if __name__ == '__main__':
    label=sys.argv[1]
    agent=policy(Path(label+'.py').resolve())
    with open('trials-'+label+'.jsonl','x',buffering=1) as dst:
        for i in range(12):
            rates = ([6,9,12,15,18,21] if i % 3 == 0 else
                     [12,15,18,21,24] if i % 3 == 1 else [6])
            print(json.dumps(run(agent,27011+409*i,rates)),file=dst)
