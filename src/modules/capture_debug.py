"""
Run this from the MapleAI project folder (D:\\MSAI\\auto-maple-release-3.0.4) while the
game is visible:   python capture_debug.py

It shows how the bot finds the MapleStory window, saves what it captures, and prints how well
the minimap corner templates match.
"""

import ctypes
from ctypes import wintypes
import cv2
import mss
import mss.windows
import numpy as np

user32 = ctypes.windll.user32
user32.SetProcessDPIAware()

TL = cv2.imread('assets/minimap_tl_template.png', 0)
BR = cv2.imread('assets/minimap_br_template.png', 0)
print('Templates loaded:', None if TL is None else TL.shape, None if BR is None else BR.shape)

# 1. List windows with "Maple" in the title, so we can see the exact title
titles = []
EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)


def _collect(hwnd, _):
    if user32.IsWindowVisible(hwnd):
        length = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        if 'maple' in buf.value.lower():
            titles.append(repr(buf.value))
    return True


user32.EnumWindows(EnumProc(_collect), 0)
print('Visible windows with "maple" in the title:', titles)

# 2. Find the window exactly like the bot does
handle = user32.FindWindowW(None, 'MapleStory')
rect = wintypes.RECT()
user32.GetWindowRect(handle, ctypes.pointer(rect))
print('FindWindowW handle:', handle)
print('Window rect (left, top, right, bottom):', rect.left, rect.top, rect.right, rect.bottom)
region = {
    'left': max(0, rect.left),
    'top': max(0, rect.top),
    'width': max(rect.right - max(0, rect.left), 37),
    'height': max(rect.bottom - max(0, rect.top), 22),
}
print('Capture region:', region)

# 3. Capture it and save what the bot sees
mss.windows.CAPTUREBLT = 0
with mss.mss() as sct:
    shot = sct.grab(region)
    frame = np.array(shot)
    screen = np.array(sct.grab(sct.monitors[1]))
print('Captured frame shape:', frame.shape, '| mean brightness:', round(float(frame.mean()), 1))
cv2.imwrite('debug_frame.png', frame)
cv2.imwrite('debug_screen.png', screen)
print('Saved debug_frame.png (what the bot sees) and debug_screen.png (whole main monitor)')

# 4. Match the corner templates on the captured frame
gray = cv2.cvtColor(frame, cv2.COLOR_BGRA2GRAY)
for name, t in (('TL', TL), ('BR', BR)):
    if gray.shape[0] < t.shape[0] or gray.shape[1] < t.shape[1]:
        print(name, 'frame is smaller than the template, cannot match')
        continue
    res = cv2.matchTemplate(gray, t, cv2.TM_CCOEFF_NORMED)
    _, score, _, loc = cv2.minMaxLoc(res)
    print(f'{name} template: best score {score:.3f} at {loc}')
