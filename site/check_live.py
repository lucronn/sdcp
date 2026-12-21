"""Verify the published journal and test byte-range access to its recordings and posters."""

import argparse
import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin
from urllib.request import Request, urlopen


def retry(check, url, attempts):
    for attempt in range(attempts):
        try:
            # A Pages edge may have cached the old document on the first request.
            request_url = f"{url}&attempt={attempt + 1}" if attempt else url
            return check(request_url)
        except (OSError, ValueError) as error:
            if attempt + 1 == attempts:
                raise RuntimeError(f"{url}: {error}") from error
            time.sleep(5)


def document(base, name, expected):
    def fetch(url):
        with urlopen(url, timeout=15) as response:
            body = response.read()
        if hashlib.sha256(body).hexdigest() != expected:
            raise ValueError("published bytes still differ from the build")
        return body

    # GitHub Pages edges can serve the previous build for a ten-minute cache lifetime.
    return retry(fetch, urljoin(base, name) + "?v=" + expected, 145)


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
    with ThreadPoolExecutor(max_workers=2) as pool:
        page = pool.submit(document, base, "index.html", page_hash)
        data = pool.submit(document, base, "catalog.json", catalog_hash)
        page.result()
        catalog = json.loads(data.result())
    recordings = catalog["recordings"]
    urls = [
        urljoin(base, row[field]) + "?v=" + catalog_hash
        for row in recordings
        for field in ("url", "poster")
    ]
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda url: retry(first_byte, url, 4), urls))
    print(
        f"Verified {len(catalog['milestones'])} published progress entries, "
        f"{len(recordings)} recordings and {len(recordings)} posters on Pages "
        f"at commit `{catalog['commit'][:12]}`."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("page_sha256")
    parser.add_argument("catalog_sha256")
    args = parser.parse_args()
    verify(args.url, args.page_sha256, args.catalog_sha256)
