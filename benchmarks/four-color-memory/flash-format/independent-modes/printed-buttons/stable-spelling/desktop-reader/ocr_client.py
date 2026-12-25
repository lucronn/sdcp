"""SDCP desktop OCR routines exported by export_client.py."""
import csv
from dataclasses import dataclass
import io
from itertools import accumulate
import math
from pathlib import Path
import socket
import struct
import subprocess
import sys
import threading
import time
from PIL import Image, ImageOps, ImageStat
from ocr_worker import OCR_BORDER, OCR_SCALE, receive_exact


TSV_HEADER = b'level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n'

class ReadError(ValueError):
    def __init__(self, message, status):
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class Word:
    line: tuple
    text: str
    confidence: float
    # Half-open box in Tesseract's padded and enlarged input image.
    box: tuple


def read_words(tsv):
    words = []
    for row in csv.DictReader(io.StringIO(tsv), delimiter='\t', quoting=csv.QUOTE_NONE):
        if row['level'] != '5' or not row['text'].strip():
            continue
        confidence = float(row['conf'])
        if not math.isfinite(confidence) or not 0 <= confidence <= 100:
            raise ValueError('Invalid OCR confidence')
        line = tuple(row[k] for k in ('page_num', 'block_num', 'par_num', 'line_num'))
        box = tuple(int(row[k]) for k in ('left', 'top', 'width', 'height'))
        words.append(Word(line, row['text'].strip(), round(confidence, 1), box))
    return words


def transcription(words):
    lines = {}
    for word in words:
        lines.setdefault(word.line, []).append(word.text)
    return {'text': '\n'.join(' '.join(line) for line in lines.values()),
            'confidence': min((word.confidence for word in words), default=None)}


class LocalOCR:
    """A single killable worker per desktop, with the existing three-second read deadline."""
    def __init__(self):
        self.channel = self.process = self.run = None
        self.unavailable = False
        self.lock = threading.Lock()

    def _close(self):
        if self.channel is not None:
            self.channel.close()
            self.channel = None
        if self.process is not None:
            if self.process.poll() is None:
                self.process.kill()
            self.process.wait()
            self.process = None
        self.run = None

    def close(self):
        with self.lock:
            self._close()

    def _start(self, deadline):
        self.channel, child = socket.socketpair()
        with child:
            self.process = subprocess.Popen(
                [sys.executable, '-S', str(Path(__file__).with_name('ocr_worker.py')), str(child.fileno())],
                cwd=Path(__file__).resolve().parent,pass_fds=(child.fileno(),),
                stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        ready = receive_exact(self.channel,1,deadline)
        if ready == b'0':
            self.unavailable = True
            self._close()
        elif ready != b'1':
            raise ValueError('Invalid OCR worker handshake')

    def prepare(self):
        with self.lock:
            if self.process is None and not self.unavailable:
                try:
                    self._start(time.monotonic()+3)
                except (OSError,EOFError,ValueError):
                    self._close()

    def tsv(self, image, run):
        with self.lock:
            if self.unavailable:
                return None
            if self.process is not None and self.run is not None and self.run != run:
                self._close()
            deadline = time.monotonic()+3
            try:
                if self.process is None:
                    self._start(deadline)
                    if self.unavailable:
                        return None
                self.run = run
                self.channel.settimeout(max(.001,deadline-time.monotonic()))
                self.channel.sendall(struct.pack('!HH',*image.size)+image.tobytes())
                size, = struct.unpack('!I',receive_exact(self.channel,4,deadline))
                if size > 1_048_576:
                    raise ValueError('Invalid OCR result length')
                return TSV_HEADER + receive_exact(self.channel,size,deadline)
            except (OSError,EOFError,ValueError):
                self._close()
                raise


def label_ink(gray):
    """Separate dark glyphs from light button fills in a bounded, polarity-corrected area."""
    counts = list(accumulate(gray.histogram()))
    darkest = next(i for i, n in enumerate(counts) if n >= counts[-1] * .004)
    paper = next(i for i, n in enumerate(counts) if n >= counts[-1] * .40)
    if paper - darkest < 72:
        return gray
    midpoint = (darkest + paper) / 2
    return gray.point(lambda value: 0 if value < midpoint else 255)


def ocr_image(gray):
    enlarged = gray.resize((gray.width * OCR_SCALE, gray.height * OCR_SCALE), Image.Resampling.LANCZOS)
    return ImageOps.expand(enlarged, border=OCR_BORDER, fill='white')


def confirm_words(gray, words, worker, run):
    """Reread a few uncertain word boxes in isolation. Preserve the original text and geometry."""
    result = list(words)
    attempts = 0
    deadline = time.monotonic() + .25
    for i, word in enumerate(words):
        if word.confidence >= 65 or len(word.text) < 2:
            continue
        if attempts >= 4 or time.monotonic() >= deadline:
            break
        l, t, w, h = word.box
        x, y = (l-OCR_BORDER)//OCR_SCALE - 3, (t-OCR_BORDER)//OCR_SCALE - 3
        r = math.ceil((l+w-OCR_BORDER)/OCR_SCALE) + 3
        b = math.ceil((t+h-OCR_BORDER)/OCR_SCALE) + 3
        if not (0 <= x < r <= gray.width and 0 <= y < b <= gray.height):
            continue
        attempts += 1
        try:
            tsv = worker.tsv(ocr_image(gray.crop((x, y, r, b))), run)
            if tsv is None:
                break
            again = read_words(tsv.decode('utf-8'))
        except (OSError, EOFError, ValueError, KeyError):
            break
        if len(again) != 1 or again[0].text != word.text or again[0].confidence < 80:
            continue
        left, top, width, height = again[0].box
        left, top = left + x*OCR_SCALE, top + y*OCR_SCALE
        overlap = max(0, min(l+w, left+width) - max(l, left)) * max(0, min(t+h, top+height) - max(t, top))
        union = w*h + width*height - overlap
        if union > 0 and overlap >= .65*union:
            result[i] = Word(word.line, word.text, again[0].confidence, word.box)
    return result


def recognize(pixels, width, height, *, worker=None, run=None, label_contrast=False):
    # A white margin and enlarged glyphs help on tightly selected small UI labels.
    patch = Image.frombytes('RGBA', (width, height), pixels)
    canvas = Image.new('RGB', patch.size, 'white')
    canvas.paste(patch, mask=patch.getchannel('A'))
    # Padding a solid colored patch can make its border look like a glyph.
    if canvas.getcolors(maxcolors=1) is not None:
        return []
    gray = canvas.convert('L')
    if ImageStat.Stat(gray).median[0] < 128:
        gray = ImageOps.invert(gray)
    if label_contrast:
        gray = label_ink(gray)
    image = ocr_image(gray)
    try:
        if worker is not None:
            tsv = worker.tsv(image,run)
            if tsv is not None:
                words = read_words(tsv.decode('utf-8'))
                return confirm_words(gray, words, worker, run) if label_contrast else words
        output = io.BytesIO()
        image.save(output, format='PPM')
        result = subprocess.run(['tesseract', 'stdin', 'stdout', '-l', 'eng', '--psm', '6', 'tsv'],
                                input=output.getvalue(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                timeout=3, check=True)
        return read_words(result.stdout.decode('utf-8'))
    except (OSError, EOFError, subprocess.SubprocessError, ValueError, KeyError) as error:
        raise ReadError('The local text reader is unavailable.', 503) from error
