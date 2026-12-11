"""Small saved choices (tick boxes) that belong to MapleAI itself. Kept in .settings/prefs.json."""

import json
import os

PREFS_FILE = os.path.join('.settings', 'prefs.json')


def _read():
    try:
        with open(PREFS_FILE, 'r') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def get(key, default=None):
    return _read().get(key, default)


def set(key, value):
    data = _read()
    data[key] = value
    try:
        os.makedirs(os.path.dirname(PREFS_FILE), exist_ok=True)
        with open(PREFS_FILE, 'w') as f:
            json.dump(data, f, indent=2)
    except OSError:
        pass            # a choice that cannot be saved is just not remembered
