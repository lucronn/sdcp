import unittest
from email.utils import formatdate
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from check_live import PagesCooldown, retry, retry_delay


class PagesRetryTests(unittest.TestCase):
    def limited(self, value=None):
        headers = {} if value is None else {"Retry-After": value}
        error = HTTPError(
            "https://example.test/recording", 429, "Too Many Requests", headers, None
        )
        self.addCleanup(error.close)
        return error

    def setUp(self):
        self.now = 100.0
        self.cooldown = PagesCooldown()
        self.addCleanup(patch.stopall)
        patch("check_live.time.monotonic", side_effect=lambda: self.now).start()
        patch("check_live.time.sleep", side_effect=self.advance).start()

    def advance(self, seconds):
        self.now += seconds

    def test_limited_read_waits_then_retries_the_same_url(self):
        requests = []

        def check(url):
            requests.append((url, self.now))
            if len(requests) == 1:
                raise self.limited("12")
            return b"x"

        url = "https://example.test/replay.mp4?v=revision"
        self.assertEqual(retry(check, url, 2, self.cooldown), b"x")
        self.assertEqual(requests, [(url, 100.0), (url, 112.0)])

    def test_another_file_respects_the_longest_shared_cooldown(self):
        with self.assertRaises(RuntimeError):
            retry(
                Mock(side_effect=self.limited("20")),
                "https://example.test/a",
                1,
                self.cooldown,
            )
        self.cooldown.defer(3)
        when = retry(lambda url: self.now, "https://example.test/b", 1, self.cooldown)
        self.assertEqual(when, 120.0)

    def test_http_dates_and_missing_or_malformed_delay(self):
        with patch("check_live.time.time", return_value=1800000000):
            self.assertEqual(
                retry_delay(self.limited(formatdate(1800000045, usegmt=True)), 0), 45
            )
        self.assertEqual(retry_delay(self.limited(), 0), 30)
        self.assertEqual(retry_delay(self.limited("later"), 1), 60)
        self.assertEqual(retry_delay(self.limited(), 4), 120)

    def test_stale_documents_still_get_a_fresh_request(self):
        check = Mock(side_effect=[ValueError("stale bytes"), b"new"])
        url = "https://example.test/catalog.json?v=revision"
        self.assertEqual(retry(check, url, 2, self.cooldown), b"new")
        self.assertEqual(
            [call.args[0] for call in check.call_args_list], [url, url + "&attempt=2"]
        )
        self.assertEqual(self.now, 105.0)

    def test_following_files_share_the_pace_after_a_short_retry_after(self):
        self.cooldown.wait()
        self.cooldown.wait()
        self.assertAlmostEqual(self.now, 100 + 1 / 24)
        self.cooldown.defer(2)
        times = []
        for _ in range(6):
            self.cooldown.wait()
            times.append(self.now)
        for i, when in enumerate(times):
            self.assertAlmostEqual(when, 102 + 1 / 24 + i / 8)

    def test_repeated_short_retry_after_backs_off_on_the_same_file(self):
        times = []
        def read(url):
            times.append((url, self.now))
            if len(times) < 4:
                raise self.limited("1")
            return b"x"

        url = "https://example.test/poster.jpg?v=release"
        self.assertEqual(retry(read, url, 4, self.cooldown), b"x")
        self.assertEqual(times, [(url, t) for t in (100, 101, 131, 191)])
        self.assertEqual(retry_delay(self.limited("90"), 2), 90)
