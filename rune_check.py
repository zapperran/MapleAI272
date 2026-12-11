"""Checks the local rune solver on a screenshot.

Usage (PowerShell, in the main MapleAI folder):
    python rune_check.py rune.png

Take the screenshot while the four arrows are on screen (full game screen, not cropped).
It prints the arrows it reads, left to right, e.g. ['right', 'left', 'left', 'right'].
"""

import sys
import cv2
from src.detection import local_solver

if len(sys.argv) < 2:
    print(__doc__)
else:
    frame = cv2.imread(sys.argv[1])
    if frame is None:
        raise SystemExit(f'Could not open {sys.argv[1]}')
    print('Screenshot size:', frame.shape[1], 'x', frame.shape[0])
    print('Arrows:', local_solver.solve(frame, debug=True))
