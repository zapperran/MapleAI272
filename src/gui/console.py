"""Keeps a copy of everything the bot prints, so the window can show it as an activity log."""

import os
import sys
import threading
import collections

_lines = collections.deque(maxlen=3000)      # (number, text)
_lock = threading.Lock()
_count = 0
_partial = ''
_file = None


def _add(text):
    global _count, _partial
    with _lock:
        _partial += text
        while '\n' in _partial:
            line, _partial = _partial.split('\n', 1)
            _count += 1
            _lines.append((_count, line.rstrip('\r')))
            if _file is not None:
                try:
                    _file.write(line.rstrip('\r') + '\n')
                    _file.flush()
                except Exception:
                    pass


class _Tee:
    """Passes everything on to the real console and also records it."""

    def __init__(self, stream):
        self._stream = stream

    def write(self, text):
        try:
            if self._stream is not None:
                self._stream.write(text)
        except Exception:
            pass
        try:
            _add(text)
        except Exception:
            pass
        return len(text)

    def flush(self):
        try:
            if self._stream is not None:
                self._stream.flush()
        except Exception:
            pass

    def isatty(self):
        return bool(self._stream is not None and getattr(self._stream, 'isatty', lambda: False)())

    def __getattr__(self, name):
        if self._stream is None:
            raise AttributeError(name)
        return getattr(self._stream, name)


def install(log_path='mapleai.log'):
    """Start recording stdout and stderr (and keep a copy in LOG_PATH, rewritten on every start,
    because the shortcut no longer opens a console window). Safe to call more than once."""
    global _file
    if _file is None and log_path:
        try:
            _file = open(log_path, 'w', encoding='utf-8', errors='replace')
        except Exception:
            _file = None
    if not isinstance(sys.stdout, _Tee):
        sys.stdout = _Tee(sys.stdout)
    if not isinstance(sys.stderr, _Tee):
        sys.stderr = _Tee(sys.stderr)


def lines_since(number):
    """Lines recorded after line NUMBER, as (number, text) pairs."""
    with _lock:
        return [item for item in _lines if item[0] > number]
