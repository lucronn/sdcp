"""Compare the two-minute episodes separately from the initial 30-second trials."""

import json

from boards import check_board, digits
from check_external import HERE, check_game, contents


def check():
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    candidate = json.loads((HERE / "short-identity.json").read_bytes())["candidate"]
    primary = json.loads((HERE / "external.json").read_bytes())
    folder = HERE / "longer"
    labels = digits()
    results = {}
    for axis, game in (("a", "breakout"), ("b", "pong")):
        pair = {}
        for role, book in (("baseline", protocol["parent"]), ("short", candidate)):
            name = role + "-" + axis
            evidence = check_game(name, protocol, book, folder, 2)
            hits = [r["time"] for r in evidence["returns"]]
            passes = [r["time"] for r in evidence["beyond_paddle"] or ()]
            row = dict(
                notebook=book,
                seed=evidence["seed"],
                opening=evidence["opening"],
                same_opening_as_30_seconds=evidence["opening"]
                == primary[game][role]["opening"],
                turns=evidence["decisions"],
                scheduled=599,
                drawn_pictures_delivered=evidence["game_pictures"],
                gateway_round_trip_ms=evidence["gateway_round_trip_ms"],
                return_times=hits,
                pass_times=passes if axis == "b" else None,
                far_edge_pass_times=[r["time"] for r in evidence["beyond_far_paddle"]]
                if axis == "b"
                else None,
                last_witnessed_return_or_pass_s=max(hits + passes, default=None),
                replaced=evidence["replaced"],
                refused=evidence["refused"],
                dropped=evidence["dropped"],
            )
            if axis == "a":
                row["board"] = check_board(
                    contents(folder / (name + ".tar.xz")), labels
                )
            pair[role] = row
        assert pair["short"]["opening"] == pair["baseline"]["opening"]
        assert pair["short"]["seed"] == pair["baseline"]["seed"]
        results[game] = pair
    return results


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
