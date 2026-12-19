"""Record how the frozen navigator dispatches witnessed flower opportunities."""

from hashlib import sha256


def attach(agent, log):
    navigator = agent.dungeon
    memory = navigator.room_memory
    flower_class = type(memory.arrivals)
    steps = {}

    def wrap(cls, method, label, read):
        original = getattr(cls, method)

        def traced(subject, *args, **kwargs):
            result = original(subject, *args, **kwargs)
            flowers = agent.dungeon.room_memory.arrivals
            if flowers.landing is not None:
                steps[label] = read(subject, args, result)
            return result

        setattr(cls, method, traced)

    wrap(
        type(memory.reserves),
        "route",
        "reserve",
        lambda obj, args, result: dict(
            proposed=args[4], issued=result, reserve=obj.target
        ),
    )
    wrap(
        type(memory.pairs),
        "route",
        "pair",
        lambda obj, args, result: dict(
            proposed=args[4], issued=result, targets=list(obj.targets)
        ),
    )
    wrap(
        flower_class,
        "route",
        "flower",
        lambda obj, args, result: dict(
            proposed=args[1], issued=result, reserve=args[2]
        ),
    )
    for method in ("corridor_action", "stair_action"):
        wrap(type(navigator), method, method, lambda obj, args, result: result)

    observe = flower_class.observe
    issued = flower_class.issued
    remember = flower_class.remember

    def reading(subject, *args):
        steps.clear()
        return observe(subject, *args)

    def source(identity):
        floor, before, approach, board, key = identity
        return dict(
            floor=floor,
            before=sha256(before.encode()).hexdigest(),
            approach=approach,
            board=sha256(board.encode()).hexdigest(),
            ordinary=key,
        )

    def remembered(subject, identity, frame, direction):
        result = remember(subject, identity, frame, direction)
        if direction and direction != identity[-1]:
            log(
                dict(
                    kind="source_identity",
                    frame=frame,
                    identity=source(identity),
                    memory=[list(item) for item in subject.history[identity]],
                )
            )
        return result

    def finish(subject, frame, key):
        result = issued(subject, frame, key)
        landing = subject.landing
        if landing is None or frame != landing.now.frame:
            return result
        for ordinary in landing.neighbors:
            identity = subject.identity(ordinary)
            samples = subject.history.get(identity, ())
            if len(samples) == 2:
                a, b = samples
                if a[2] and a[2] == b[2] and a[2] != ordinary and b[0] != subject.visit:
                    log(
                        dict(
                            kind="live_dispatch",
                            frame=frame,
                            identity=source(identity),
                            witnesses=[a[1], b[1]],
                            alternative=a[2],
                            delivered_request=key,
                            stages=dict(steps),
                            charge=landing.now.charge,
                            food=landing.now.food,
                            required_reserve=agent.dungeon.room_memory.reserves.target,
                        )
                    )
        return result

    flower_class.observe = reading
    flower_class.issued = finish
    flower_class.remember = remembered
