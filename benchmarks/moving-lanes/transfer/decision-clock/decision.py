"""Read the frozen participant's time grid on one original organizer observation."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


def inspect(source, kit, game, frame):
    sys.path[:0] = [str(source.resolve()),str(kit.resolve()),str(Path(__file__).resolve().parent.parent/'multiple-frogs')]
    from agent import Agent
    import moving_lanes
    from replay import replay

    expected = '6eb06ec8007dd7b6be04fbb29ea34c908773a15a72e22bb918b04a1b762ade5d'
    assert sha256(Path(moving_lanes.__file__).read_bytes()).hexdigest() == expected
    step = Agent.step
    planner = moving_lanes.timed_river_move
    result = {}
    active = False

    class ReachedFrame(Exception):
        pass

    def trace(call, event, value):
        if event != 'return' or call.f_code is not planner.__code__:
            return
        state = call.f_locals
        options = state.get('arrivals', [])
        if options:
            result['predicted_slots_to_finish_hop'] = state['tick']
            result['earliest_first_moves'] = sorted({first for first, _, _ in options})
            result['earliest_hops_fit_old_clock'] = any(even for _, even, _ in options)
            result['finish_x_after_issued_move'] = sorted({x for row,x,first,_ in state['current']
                                                          if row==0 and first==value})

    def measured(board, lanes, turn, delay, uncertainty, previous):
        if not active:
            return planner(board,lanes,turn,delay,uncertainty,previous)
        result.update(row=board.row, frog_x=board.x, board_width=board.width, pitch=board.pitch,
                      visible_open_bays=board.goals, decision_s=turn, measured_contact_s=delay,
                      contact_uncertainty_s=uncertainty, released_first=previous,
                      visible_lanes=[dict(speed_px_s=l.speed, spans=l.spans) for l in lanes[:board.row+1]])
        sys.setprofile(trace)
        try:
            result['trial_first'] = planner(board,lanes,turn,delay,uncertainty,previous)
        finally:
            sys.setprofile(None)
        return result['trial_first']

    def observed(player, obs, tools):
        nonlocal active
        active = obs.frame == frame
        answer = step(player,obs,tools)
        if active:
            result.update(frame=frame, seconds=obs.elapsed_s, jpeg=sha256(obs.image).hexdigest(),
                          issued=[answer.tool,answer.params])
            raise ReachedFrame()
        return answer

    Agent.step = observed
    moving_lanes.timed_river_move = measured
    try:
        replay(source,kit,game)
    except ReachedFrame:
        return result
    finally:
        Agent.step = step
        moving_lanes.timed_river_move = planner
    raise ValueError('Requested frame is absent from the recording')


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','kit','game'):
        p.add_argument(name,type=Path)
    p.add_argument('frame',type=int)
    args=p.parse_args()
    print(json.dumps(inspect(args.source,args.kit,args.game,args.frame),indent=2))
