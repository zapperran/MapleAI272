"""Checks, from a picture of the game, that MapleAI can see the minimap and the pink rune marker on it.

Use it with the game on a map where a rune is showing on the minimap (the pink diamond):

    python tools\\rune_check.py                 grabs every monitor and looks for the minimap
    python tools\\rune_check.py picture.png      checks a screenshot you saved instead

It prints what it found and saves rune_check.png (the minimap outlined in green, the rune circled in red)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

import cv2
import numpy as np

from src.common import utils
from src.modules import capture, notifier


def grab_monitors():
    import mss
    shots = []
    with mss.mss() as sct:
        for i, mon in enumerate(sct.monitors[1:], start=1):
            shots.append((f'monitor {i}', np.array(sct.grab(mon))))
    return shots


def main():
    if len(sys.argv) > 1:
        img = cv2.imread(sys.argv[1])
        if img is None:
            sys.exit(f'Could not read {sys.argv[1]}')
        shots = [(os.path.basename(sys.argv[1]), img)]
    else:
        shots = grab_monitors()

    best = None
    for name, img in shots:
        frame = img[:, :, :3] if img.ndim == 3 and img.shape[2] == 4 else img
        tl, br, score, info = capture._minimap_find(frame)
        size = (br[0] - tl[0], br[1] - tl[1])
        ok = score >= capture.MM_MATCH_THRESHOLD and capture._plausible(size, info[0] if info else 1.0)
        print(f'{name}: {frame.shape[1]}x{frame.shape[0]}  minimap corners match {score:.2f} '
              f'(needs {capture.MM_MATCH_THRESHOLD:.2f})  ->  {"FOUND" if ok else "not found"}'
              + (f', {size[0]}x{size[1]} px at {tl}' if ok else ''))
        if ok and (best is None or score > best[0]):
            best = (score, name, frame, tl, br)

    if best is None:
        print('\nThe minimap was NOT found. Be on a map (not the login screen) and make sure nothing covers the '
              'top-left of the game, including the MapleAI window.')
        return
    _, name, frame, tl, br = best
    minimap = frame[tl[1]:br[1], tl[0]:br[0]]
    filtered = utils.filter_color(minimap, notifier.RUNE_RANGES)
    matches = utils.multi_match(filtered, notifier.RUNE_TEMPLATE, threshold=notifier.RUNE_MATCH_THRESHOLD)
    gray = filtered if filtered.ndim == 2 else cv2.cvtColor(filtered, cv2.COLOR_BGR2GRAY)
    score = 0.0
    if gray.shape[0] >= notifier.RUNE_TEMPLATE.shape[0] and gray.shape[1] >= notifier.RUNE_TEMPLATE.shape[1]:
        score = float(cv2.matchTemplate(gray, notifier.RUNE_TEMPLATE, cv2.TM_CCOEFF_NORMED).max())
    out = frame.copy()
    cv2.rectangle(out, tl, br, (0, 255, 0), 1)
    if matches:
        x, y = matches[0][0] + tl[0], matches[0][1] + tl[1]
        cv2.circle(out, (x, y), 9, (0, 0, 255), 1)
        rel = utils.convert_to_relative((matches[0][0], matches[0][1]), minimap)
        print(f'\nRUNE FOUND on the minimap at ({rel[0]:.3f}, {rel[1]:.3f})  (match {score:.2f}, needs '
              f'{notifier.RUNE_MATCH_THRESHOLD:.2f}). Detection works.')
    elif int(np.count_nonzero(gray)) >= 8:
        print(f'\nSomething rune-coloured is on the minimap, but it does not match the rune picture '
              f'(match {score:.2f}, needs {notifier.RUNE_MATCH_THRESHOLD:.2f}). Send me rune_check.png.')
    else:
        print('\nNo rune (pink diamond) was seen on the minimap in this picture. If one is showing, send me '
              'rune_check.png.')
    cv2.imwrite('rune_check.png', out[:min(out.shape[0], tl[1] + 400), :min(out.shape[1], tl[0] + 700)])
    print('Saved rune_check.png')


if __name__ == '__main__':
    main()
