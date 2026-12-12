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


_BITS = 128            # the map's look is boiled down to this many yes/no values (a 16 x 8 grid of dark/light)
_SAME_MAP = 20         # two looks with at most this many differing values are the same map (dots and mobs move)


def _signature(img):
    """128 yes/no values for a minimap picture: which cells of a coarse 16 x 8 grid are lighter than the middle."""
    import cv2
    import numpy as np
    gray = img if img.ndim == 2 else cv2.cvtColor(img[:, :, :3], cv2.COLOR_BGR2GRAY)
    small = cv2.resize(cv2.GaussianBlur(gray, (0, 0), 1.5), (16, 8), interpolation=cv2.INTER_AREA)
    return (small.ravel() > np.median(small)).astype(np.uint8)


def _to_hex(bits):
    return '%032x' % int(''.join(str(int(b)) for b in bits), 2)


def _from_hex(text):
    return [int(c) for c in bin(int(text, 16))[2:].zfill(_BITS)]


def live_key():
    """Cache name of the map that is showing right now, made from the live minimap (its size and its coarse look),
    or None while no minimap can be read. The same map gives the same name every time: a name that already exists
    and looks the same is reused, so a moving dot or a mob does not make a "new" map."""
    try:
        from src.common import config
        cap = getattr(config, 'capture', None)
        img = (cap.minimap or {}).get('minimap') if cap else None
        if img is None:
            img = getattr(cap, 'minimap_sample', None) if cap else None
        if img is None:
            return None
        h, w = img.shape[:2]
        bits = _signature(img)
        prefix = f'map_{w}x{h}_'
        if os.path.isdir(DIR):
            best, best_d = None, _SAME_MAP + 1
            for name in os.listdir(DIR):
                if name.startswith(prefix) and name.endswith('.csv') and len(name) == len(prefix) + 32 + 4:
                    try:
                        other = _from_hex(name[len(prefix):-4])
                    except ValueError:
                        continue
                    d = sum(1 for x, y in zip(bits, other) if x != y)
                    if d < best_d:
                        best, best_d = name[:-4], d
            if best:
                return best
        return prefix + _to_hex(bits)
    except Exception:
        return None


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
