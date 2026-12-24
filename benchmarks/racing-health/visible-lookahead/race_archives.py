"""Extract a verified racing capture, including duplicate camera hard links."""
from hashlib import file_digest
from contextlib import contextmanager
from os import fstat
import subprocess
import tarfile


@contextmanager
def verified_source(item, archive):
    with archive.open('rb') as source:
        if (fstat(source.fileno()).st_size != item['bytes']
                or file_digest(source, 'sha256').hexdigest() != item['sha256']):
            raise ValueError(f'Race archive differs from its manifest: {archive}')
        yield source


@contextmanager
def members(source):
    source.seek(0)
    with subprocess.Popen(['zstd', '-dc'], stdin=source, stdout=subprocess.PIPE) as decoder:
        with decoder.stdout:
            with tarfile.open(fileobj=decoder.stdout, mode='r|', bufsize=262144) as compressed:
                yield compressed
            while decoder.stdout.read(262144):
                pass
        if decoder.wait():
            raise ValueError(f'Could not decompress {source.name}')


def unpack_archive(item, archive, folder):
    with verified_source(item, archive) as source, members(source) as compressed:
        folder.mkdir()
        compressed.extractall(folder, filter='data')
