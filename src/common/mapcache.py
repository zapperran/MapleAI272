"""Remembers each map's routine (its points) between runs, so recorded points are not lost when the
bot is closed and are loaded again as soon as that map is selected.

One CSV per map in .settings/maps, named after the minimap picture (Map_Train_with_No_Destination_5.csv).
It uses the normal routine format, so it can also be opened with File > Load Routine.
"""

import os
import re

DIR = os.path.join('.settings', 'maps')


def key(minimap_path=None):
    """Cache name for a minimap picture path ('default' when no minimap is selected)."""
    if not minimap_path:
        return 'default'
    name = os.path.splitext(os.path.basename(minimap_path))[0]
    return re.sub(r'[^A-Za-z0-9._-]+', '_', name) or 'default'


def path(k):
    return os.path.join(DIR, k + '.csv')


def exists(k):
    return os.path.isfile(path(k))


def write(k, text):
    os.makedirs(DIR, exist_ok=True)
    tmp = path(k) + '.tmp'
    with open(tmp, 'w') as f:
        f.write(text)
    os.replace(tmp, path(k))        # never leaves a half-written file behind


def forget(k):
    try:
        os.remove(path(k))
    except OSError:
        pass
