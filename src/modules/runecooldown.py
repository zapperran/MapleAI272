"""Knows when the game's 10 minute rune cooldown is running, so MapleAI does not chase a rune it cannot use.

After a rune is used the game blocks the next one for 10 minutes. A rune can still show up early on the minimap
(changing map makes one spawn sooner). Two things tell the cooldown is on:
  * the small grey/purple buff icon in the top-right buff bar. It is there the whole time, until the countdown ends,
    so it is checked all the time (a masked template match on the top-right of the game, which is cheap);
  * the green text "You can't use another Rune yet. (Time left: N min)" that appears for a few seconds after you
    try to use a rune. It is found by its colour (no text reading), and only looked for after interacting.
The icon is the main signal. The text is the backup in case the icon is not recognised on some background: then the
cooldown is assumed to last a while and grows each time the text shows up again, so MapleAI never gets stuck trying.
More pictures of the icon (cropped from the game, any background) can be dropped into assets/rune_cooldown/ and are
all tried."""
import glob
import os
import time

import cv2
import numpy as np

ICON_FILE = os.path.join('assets', 'rune_cooldown_icon.png')
ICON_DIR = os.path.join('assets', 'rune_cooldown')
ICON_THRESHOLD = 0.68           # masked match score (the right spot scores ~0.8, anything else under ~0.5)
ICON_LOST_AFTER = 1.2           # seconds without the icon before the cooldown counts as over (the rune is then taken at once)
TEXT_MIN_PIXELS = 250           # green pixels that make up the cooldown message
TEXT_MIN_WIDTH = 120
TEXT_HOLD_FIRST = 8.0           # seconds to assume a cooldown after the text, while waiting for the icon to show
TEXT_HOLD_MAX = 600.0           # never assume more than the full 10 minutes


def _load_icons():
    icons = []
    paths = [ICON_FILE] + sorted(glob.glob(os.path.join(ICON_DIR, '*.png')))
    for path in paths:
        img = cv2.imread(path)
        if img is None:
            continue
        h, w = img.shape[:2]
        mask = np.full((h, w), 255, np.uint8)
        mask[max(0, h - 12):, :12] = 0                 # the countdown number in the bottom-left corner changes
        mask[:3, :] = 0
        mask[:, :2] = 0
        icons.append((img, cv2.merge([mask] * 3)))
    return icons


class RuneCooldown:
    def __init__(self):
        self.icons = _load_icons()
        self.icon_seen_at = 0.0
        self.icon_ever = False
        self.text_until = 0.0
        self.text_hits = 0
        self.last_report = 0.0
        self._checked_at = 0.0

    # ---- what the bot asks ----------------------------------------------------------------------
    @property
    def active(self):
        """True while the rune cooldown is running."""
        now = time.time()
        return (now - self.icon_seen_at) < ICON_LOST_AFTER or now < self.text_until

    # ---- fed with every full screenshot ---------------------------------------------------------
    def update(self, frame, min_interval=0.0):
        """Looks for the cooldown icon in the top-right of FRAME. Called a few times a second.
        MIN_INTERVAL: skip the work if the icon was already checked this recently."""
        if frame is None or not self.icons:
            return
        now = time.time()
        if now - self._checked_at < min_interval:
            return
        self._checked_at = now
        h, w = frame.shape[:2]
        roi = frame[0:max(120, int(h * 0.14)), int(w * 0.6):, :3]
        best = 0.0
        for icon, mask in self.icons:
            ih, iw = icon.shape[:2]
            if roi.shape[0] < ih or roi.shape[1] < iw:
                continue
            try:
                res = cv2.matchTemplate(roi, icon, cv2.TM_CCOEFF_NORMED, mask=mask)
            except cv2.error:
                continue
            res = np.nan_to_num(res, nan=0.0, posinf=0.0, neginf=0.0)
            best = max(best, float(res.max()))
        if best >= ICON_THRESHOLD:
            first = not self.icon_ever or (time.time() - self.icon_seen_at) >= ICON_LOST_AFTER
            self.icon_seen_at = time.time()
            self.icon_ever = True
            self.text_hits = 0              # the icon works, so the text hold no longer needs to grow
            if first:
                self._say('[~] Rune cooldown is running: not going for runes until it ends')
        self._best = best

    def text_visible(self, frame):
        """True if the green 'You can't use another Rune yet' message is on screen in FRAME."""
        if frame is None:
            return False
        h, w = frame.shape[:2]
        y0, y1, x0, x1 = int(h * 0.05), int(h * 0.22), int(w * 0.2), int(w * 0.8)
        roi = frame[y0:y1, x0:x1, :3].astype(np.int16)
        b, g, r = roi[:, :, 0], roi[:, :, 1], roi[:, :, 2]
        mask = (g >= 180) & (r <= 120) & (b <= 120) & ((g - r) >= 90) & ((g - b) >= 90)
        if int(mask.sum()) < TEXT_MIN_PIXELS:
            return False
        xs = np.flatnonzero(mask.any(axis=0))
        ys = np.flatnonzero(mask.any(axis=1))
        return (xs.max() - xs.min()) >= TEXT_MIN_WIDTH and (ys.max() - ys.min()) <= 30

    def on_interact(self, frame):
        """Call after pressing Interact at a rune. True if the game said the rune is on cooldown; the cooldown
        is then remembered so MapleAI leaves runes alone for a while."""
        if not self.text_visible(frame):
            return False
        self.text_hits += 1
        hold = TEXT_HOLD_FIRST if self.icon_ever else TEXT_HOLD_MAX
        hold = min(TEXT_HOLD_MAX, hold * (2 ** (self.text_hits - 1)))
        self.text_until = max(self.text_until, time.time() + hold)
        self._say(f'[~] The game says the rune is on cooldown: skipping runes for about {int(hold)} s')
        return True

    def _say(self, text):
        now = time.time()
        if now - self.last_report > 3:
            self.last_report = now
            print('\n' + text)
