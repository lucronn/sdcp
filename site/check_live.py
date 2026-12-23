"""Verify the published journal and test byte-range access to its recordings and posters."""

import argparse
import hashlib
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from threading import Lock
from urllib.error import HTTPError
from urllib.parse import urljoin
from urllib.request import Request, urlopen


class PagesCooldown:
    def __init__(self):
        self.lock = Lock()
        self.resume_at = 0.0
        self.interval = 1 / 24

    def defer(self, seconds):
        with self.lock:
            self.interval = 1 / 8
            self.resume_at = max(self.resume_at, time.monotonic() + seconds)

    def wait(self):
        while True:
            with self.lock:
                now = time.monotonic()
                remaining = self.resume_at - now
                if remaining <= 0:
                    self.resume_at = now + self.interval
                    return
            time.sleep(remaining)


def retry_delay(error, attempt):
    value = (error.headers or {}).get("Retry-After", "").strip()
    # A short server interval can persist across retries of the same file.
    minimum = (1, 30, 60, 120)[min(attempt, 3)]
    if re.fullmatch(r"[0-9]+", value):
        return max(minimum, int(value))
    try:
        deadline = parsedate_to_datetime(value)
        if deadline.tzinfo is not None:
            return max(minimum, deadline.timestamp() - time.time())
    except (OverflowError, TypeError, ValueError):
        pass
    return 30 * 2 ** min(attempt, 2)


def retry(check, url, attempts, cooldown):
    request_url = url
    for attempt in range(attempts):
        cooldown.wait()
        try:
            return check(request_url)
        except (OSError, ValueError) as error:
            limited = isinstance(error, HTTPError) and error.code == 429
            if limited:
                delay = retry_delay(error, attempt)
                cooldown.defer(delay)
                print(
                    f"Pages returned HTTP 429. Pausing live checks for {delay:.1f}s.",
                    file=sys.stderr,
                    flush=True,
                )
            if isinstance(error, HTTPError):
                error.close()
            if attempt + 1 == attempts:
                raise RuntimeError(f"{url}: {error}") from error
            if not limited:
                # A Pages edge may still hold a previous deployment.
                time.sleep(5)
                request_url = f"{url}&attempt={attempt + 2}"


def document(base, name, expected, cooldown):
    def fetch(url):
        with urlopen(url, timeout=15) as response:
            body = response.read()
        if hashlib.sha256(body).hexdigest() != expected:
            raise ValueError("published bytes still differ from the build")
        return body

    # GitHub Pages edges can serve the previous build for a ten-minute cache lifetime.
    return retry(fetch, urljoin(base, name) + "?v=" + expected, 145, cooldown)


def first_byte(url):
    request = Request(url, headers={"Range": "bytes=0-0"})
    with urlopen(request, timeout=15) as response:
        byte_range = response.headers.get("Content-Range", "")
        if (
            response.status != 206
            or not re.fullmatch(r"bytes 0-0/[1-9]\d*", byte_range)
            or len(response.read(2)) != 1
        ):
            raise ValueError(
                f"expected one byte of a nonempty file, got HTTP {response.status} {byte_range}"
            )


def verify(base, page_hash, catalog_hash):
    base = base.rstrip("/") + "/"
    cooldown = PagesCooldown()
    with ThreadPoolExecutor(max_workers=2) as pool:
        page = pool.submit(document, base, "index.html", page_hash, cooldown)
        data = pool.submit(document, base, "catalog.json", catalog_hash, cooldown)
        page.result()
        catalog = json.loads(data.result())
    recordings = catalog["recordings"]
    notebook = catalog["contest_notebook"]
    def verify_notebook(url):
        with urlopen(url, timeout=30) as response:
            if hashlib.file_digest(response, "sha256").hexdigest() != notebook["sha256"]:
                raise ValueError("The public contest notebook differs from the selected release")
    retry(verify_notebook, notebook["url"] + "?v=" + notebook["sha256"], 4, cooldown)
    urls = [
        urljoin(base, row[field]) + "?v=" + catalog_hash
        for row in recordings
        for field in ("url", "poster")
    ]
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda url: retry(first_byte, url, 4, cooldown), urls))
    print(
        f"Verified {len(catalog['milestones'])} published progress entries, "
        f"{len(recordings)} recordings and {len(recordings)} posters on Pages "
        f"at commit `{catalog['commit'][:12]}`. Downloaded the verified contest notebook from `{notebook['release']}`."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("page_sha256")
    parser.add_argument("catalog_sha256")
    args = parser.parse_args()
    verify(args.url, args.page_sha256, args.catalog_sha256)
