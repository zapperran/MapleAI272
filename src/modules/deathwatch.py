"""Two things that mean the character is no longer where MapleAI left it:
  * the revive window ("Click OK or use the Interact/Harvest key to revive") shows when the character dies;
  * an NPC marker (a green dot with a white rim) on the minimap that was not there when MapleAI started usually
    means the character was moved to another map (after dying, or teleported).
The Safety watch (src/modules/safety.py) uses both and decides what to do about them."""
import os

import cv2
import numpy as np

TOP_FILE = os.path.join('assets', 'revive_top.png')      # the gravestone and the two lines of text, grey
OK_FILE = os.path.join('assets', 'revive_ok.png')        # the green OK button, grey
OK_OFFSET = (150, 162)          # where the OK button sits from the top-left of the first picture
SCALES = (1.0, 0.9, 1.1)        # the window is drawn at a fixed size, so the first one nearly always matches
TOP_THRESHOLD = 0.80
OK_THRESHOLD = 0.70


class ReviveFinder:
    def __init__(self):
        self.top = cv2.imread(TOP_FILE, cv2.IMREAD_GRAYSCALE)
        self.ok = cv2.imread(OK_FILE, cv2.IMREAD_GRAYSCALE)
        self.scale = SCALES[0]              # the scale that worked last time is tried first

    @property
    def loaded(self):
        return self.top is not None and self.ok is not None

    @staticmethod
    def _match(roi, template, scale):
        t = template if scale == 1.0 else cv2.resize(template, None, fx=scale, fy=scale,
                                                     interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
        if roi.shape[0] < t.shape[0] or roi.shape[1] < t.shape[1]:
            return 0.0, (0, 0)
        _, score, _, loc = cv2.minMaxLoc(cv2.matchTemplate(roi, t, cv2.TM_CCOEFF_NORMED))
        return score, loc

    def found(self, frame):
        """True when the revive window is on the game FRAME (BGR or BGRA). It is drawn in the middle of the screen."""
        if frame is None or not self.loaded:
            return False
        h, w = frame.shape[:2]
        roi = frame[int(h * 0.08):int(h * 0.85), int(w * 0.15):int(w * 0.85)]
        roi = cv2.cvtColor(roi, cv2.COLOR_BGRA2GRAY if roi.shape[2] == 4 else cv2.COLOR_BGR2GRAY)
        self._looks = getattr(self, '_looks', 0) + 1
        order = [self.scale] + [s for s in SCALES if s != self.scale]
        if self._looks % 4:
            order = order[:1]               # the other sizes are only tried now and then, to keep this cheap
        for s in order:
            score, (x, y) = self._match(roi, self.top, s)
            if score < TOP_THRESHOLD:
                continue
            ex, ey = int(x + OK_OFFSET[0] * s), int(y + OK_OFFSET[1] * s)       # the button must be where it should be
            pad = 10
            sub = roi[max(0, ey - pad):ey + int(self.ok.shape[0] * s) + pad, max(0, ex - pad):ex + int(self.ok.shape[1] * s) + pad]
            ok_score, _ = self._match(sub, self.ok, s)
            if ok_score >= OK_THRESHOLD:
                self.scale = s
                return True
        return False


#################################
#          NPC markers          #
#################################
def count_npcs(minimap):
    """Number of NPC markers on MINIMAP: small, compact green blobs that have a white rim."""
    if minimap is None or minimap.size == 0:
        return 0
    bgr = minimap[:, :, :3] if minimap.ndim == 3 else None
    if bgr is None:
        return 0
    hsv = cv2.cvtColor(np.ascontiguousarray(bgr), cv2.COLOR_BGR2HSV)
    green = ((hsv[:, :, 0] >= 36) & (hsv[:, :, 0] <= 60) & (hsv[:, :, 1] >= 150) & (hsv[:, :, 2] >= 110)).astype(np.uint8)
    white = (hsv[:, :, 1] < 80) & (hsv[:, :, 2] > 100)          # the rim can look grey on a dark map
    n, labels, stats, _ = cv2.connectedComponentsWithStats(green, connectivity=8)
    count = 0
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if not (3 <= w <= 16 and 3 <= h <= 16 and 8 <= area <= 120):
            continue
        if area < 0.35 * w * h:
            continue
        x0, y0, x1, y1 = max(0, x - 3), max(0, y - 3), min(green.shape[1], x + w + 3), min(green.shape[0], y + h + 3)
        rim = white[y0:y1, x0:x1] & (labels[y0:y1, x0:x1] != i)
        if rim.sum() >= 0.15 * (w + h):                   # the white rim round the green
            count += 1
    return count
