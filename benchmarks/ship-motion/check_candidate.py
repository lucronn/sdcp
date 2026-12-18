from agent import recent_ship_drift


def check():
    rule = recent_ship_drift
    assert rule((10, 10), (13, 11), (14, 13), 0.2, 0.1, 15) == (2, 4)
    assert rule((10, 10), (12, 10), (12, 10), 0.2, 0.1, 15) == (0, 0)
    assert rule((10, 10), None, (14, 10), 0.2, 0.1, 15) is None
    assert rule((10, 10), (30, 10), (14, 10), 0.2, 0.1, 15) is None
    assert rule((10, 10), (11, 10), (29, 10), 0.2, 0.1, 15) is None
    assert rule((10, 10), (11, 10), (12, 10), 0.4, 0.1, 15) is None
    assert rule((10, 10), (11, 10), (12, 10), 0.2, 0.01, 15) is None


if __name__ == "__main__":
    check()
    print("Seven motion and fallback checks passed.")
