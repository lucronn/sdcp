"""Apply the revised exit check to the old participant's actual June observation."""
from hashlib import sha256
from dataclasses import replace
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def inspect(original, revised, kit, camera, recovered=None):
    sys.path[:0] = [str(original), str(kit), str(HERE.parent/'multiple-frogs')]
    from agent import Agent
    import moving_lanes
    from replay import replay

    spec = importlib.util.spec_from_file_location('revised_lanes', revised/'moving_lanes.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    old_step, old_check = Agent.step, moving_lanes.wait_for_bay_width
    frame = None
    result = {}

    class Found(Exception):
        pass

    def step(player, obs, tools):
        nonlocal frame
        frame = obs.frame
        answer = old_step(player, obs, tools)
        if frame == 1148:
            result.update(frame=frame, jpeg=sha256(obs.image).hexdigest(),
                          old_reply=[answer.tool,answer.params])
            raise Found()
        return answer

    def check(board, lanes, turn, delay, uncertainty):
        if frame == 1148:
            result.update(support=lanes[board.row].spans,
                          revised_direction=module.departure_move(board,lanes,turn,delay,uncertainty))
            if recovered is not None:
                hidden = moving_lanes.np.flatnonzero(~board.visible[board.row]).tolist()
                assert recovered['hidden'] == hidden and recovered['frame'] == frame
                known = moving_lanes.np.zeros(board.width,dtype=bool)
                for left,right in lanes[board.row].spans:
                    known[left:right] = True
                known[recovered['foreground']] = True
                updated = list(lanes)
                updated[board.row] = replace(lanes[board.row],spans=list(moving_lanes.runs(known)))
                result.update(counterfactual_with_history=module.departure_move(
                    board,updated,turn,delay,uncertainty))
        return old_check(board,lanes,turn,delay,uncertainty)

    Agent.step, moving_lanes.wait_for_bay_width = step, check
    try:
        replay(original,kit,camera)
    except Found:
        saved = json.loads((HERE.parent/'bay-footprint/june-miss.json').read_bytes())
        assert result['jpeg'] == saved['jpeg'] and result['old_reply'] == saved['issued']
        if recovered is not None:
            assert recovered['jpeg'] == result['jpeg']
        return {**saved, **result}
    finally:
        Agent.step, moving_lanes.wait_for_bay_width = old_step, old_check
    raise ValueError('Missing original decision')


if __name__ == '__main__':
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('original','revised','kit','game'):
        cli.add_argument(name,type=Path)
    cli.add_argument('--recovered',type=Path)
    args = cli.parse_args()
    evidence = json.loads(args.recovered.read_bytes()) if args.recovered else None
    print(json.dumps(inspect(args.original.resolve(),args.revised.resolve(),args.kit.resolve(),
                             args.game.resolve(),evidence),indent=2))
