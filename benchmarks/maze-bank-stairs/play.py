"""Run the frozen ten-minute July practice notebook and retain the fork pictures."""
import argparse
from pathlib import Path
import sys


def play(project, official, notebook, output, day):
    sys.path.insert(0, str(project))
    import practice_notebook as practice

    first_room_pictures = set()

    class Pictures(practice.Observations):
        def record(self, log, packet, reply, elapsed_ms):
            super().record(log, packet, reply, elapsed_ms)
            frame = packet['frame']
            junctions = ({856, 7304, 7312, 7344, 7944, 8060, 8064, 8068, 8072, 8080, 8104}
                         if day == '2026-07-23' else {9540, 9544, 9548, 9552, 9600, 9608, 9616, 9624, 10440, 10448})
            take = frame in junctions
            if self.last_hud and self.last_hud[1]['frame'] == frame:
                floor = self.last_hud[1]['floor']
                if floor in (53, 54, 55) and floor not in first_room_pictures:
                    first_room_pictures.add(floor)
                    take = True
            if take:
                (self.folder / f'junction-{frame}.jpg').write_bytes(packet['image'])

    practice.Observations = Pictures
    opts = argparse.Namespace(notebook=notebook, output=output, official=official,
                              games='blarglike', minutes=10,
                              practice_date=practice.practice_day(day),
                              profile_decisions=False, reuse_tool_catalog=True,
                              hash_frames=True, cave_digs=False, maze_motion=True)
    with practice.official_dataset(official) as data:
        practice.practice(opts, data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('project', 'official', 'notebook', 'output'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--day', choices=('2026-07-23', '2026-04-24'), default='2026-07-23')
    args = parser.parse_args()
    play(args.project, args.official, args.notebook, args.output, args.day)
