import gc
import unittest
from weakref import ref

from agent import flower_intercept_board


class RoomLifetime(unittest.TestCase):
    def setUp(self):
        self.addCleanup(flower_intercept_board.cache_clear)
        flower_intercept_board.cache_clear()
        self.rooms = [
            tuple(1 if i == wall else 0 for i in range(16)) for wall in range(12)
        ]

    def test_a_retained_forecast_outlives_eviction_and_its_last_owner_releases_it(self):
        _, forecast = flower_intercept_board(self.rooms[0])
        before = forecast(2, 5, 5).hex()
        reference = ref(forecast.args[0])
        enabled = gc.isenabled()
        gc.disable()
        try:
            for room in self.rooms[1:]:
                flower_intercept_board(room)
            self.assertEqual(forecast(2, 5, 5).hex(), before)
            self.assertIsNotNone(reference())
            del forecast
            self.assertIsNone(reference())
        finally:
            if enabled:
                gc.enable()

    def test_returned_callable_accepts_the_original_keywords_and_reuses_its_cache(self):
        _, forecast = flower_intercept_board(self.rooms[0])
        self.assertIs(flower_intercept_board(self.rooms[0])[1], forecast)
        positional = forecast(2, 5, 5)
        cache = forecast.args[0]
        before = cache.cache_info()
        self.assertEqual(forecast(destination=2, flower=5, remaining=5), positional)
        self.assertGreater(cache.cache_info().hits, before.hits)
        self.assertEqual(before.maxsize, 32768)
