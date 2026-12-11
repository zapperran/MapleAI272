"""The Edit page's minimap: exactly the View page's picture (same size, placement and marks), plus a
white circle on the point that is selected in the routine or in the recorded positions."""

import cv2
from src.common import config, utils
from src.routine.components import Point
from src.gui.view.minimap import Minimap as LiveMinimap


class Minimap(LiveMinimap):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self._location = None           # the selected point (None = nothing selected)
        self.after(250, self._tick)

    def _tick(self):
        try:
            if self.winfo_ismapped():
                self.display_minimap()
        except Exception:
            pass
        self.after(250, self._tick)

    def display_minimap(self, data=None):
        # Before the live minimap exists, fall back to the first picture the capture saved
        live = getattr(config.capture, 'minimap', None)
        sample = getattr(config.capture, 'minimap_sample', None)
        if data is None and not live and sample is not None:
            data = {'minimap': sample, 'rune_active': False, 'rune_pos': (0, 0), 'path': [],
                    'player_pos': tuple(config.player_pos)}
        super().display_minimap(data)

    def _decorate(self, img):
        if self._location is not None:
            utils.draw_location(img, self._location, (255, 255, 255))
            cv2.circle(img, utils.convert_to_absolute(self._location, img), 2, (255, 255, 255), -1, cv2.LINE_AA)

    def draw_point(self, location):
        """Marks the point at LOCATION as the selected one."""

        self._location = location
        self.display_minimap()

    def draw_default(self):
        """Shows the minimap with no point selected."""

        self._location = None
        self.display_minimap()

    def redraw(self):
        """Marks the point selected in the routine if there is one, otherwise clears the mark."""

        selects = self.parent.routine.components.listbox.curselection()
        if len(selects) > 0:
            obj = config.routine[int(selects[0])]
            if isinstance(obj, Point):
                self.draw_point(obj.location)
                self.parent.record.clear_selection()
                return
        self.draw_default()
