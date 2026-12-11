import tkinter as tk
import cv2
from PIL import ImageTk, Image
from src.common import config, utils
from src.routine.components import Point
from src.gui.interfaces import LabelFrame


class Minimap(LabelFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, 'Minimap', **kwargs)

        self.WIDTH = 400
        self.HEIGHT = 300
        self.canvas = tk.Canvas(self, bg='black',
                                width=self.WIDTH, height=self.HEIGHT,
                                borderwidth=0, highlightthickness=0)
        self.canvas.pack(expand=True, fill='both', padx=5, pady=5)
        self.container = None
        self._location = None           # the Point shown on the minimap (None = just the minimap)
        self._size = None

        # The picture follows the size of the card, and is refreshed from the live minimap while this
        # page is showing (so it is never a stale or cut-off frame).
        self.canvas.bind('<Configure>', self._resized)
        self.after(500, self._tick)

        self.draw_default()

    def _source(self):
        """The newest minimap picture (RGB): the live one the bot is reading, else the first sample."""
        live = getattr(config.capture, 'minimap', None)
        if live and live.get('minimap') is not None and live['minimap'].size:
            return cv2.cvtColor(live['minimap'], cv2.COLOR_BGR2RGB)
        if config.capture.minimap_sample is not None:
            return cv2.cvtColor(config.capture.minimap_sample, cv2.COLOR_BGR2RGB)
        return None

    def _resized(self, event):
        if event.width > 20 and event.height > 20 and (event.width, event.height) != self._size:
            self._size = (event.width, event.height)
            self.WIDTH, self.HEIGHT = event.width, event.height
            self.container = None           # the picture is centred again for the new size
            self.canvas.delete('all')
            self._show()

    def _tick(self):
        try:
            if self.winfo_ismapped():
                self._show()
        except Exception:
            pass
        self.after(500, self._tick)

    def _show(self):
        minimap = self._source()
        if minimap is None:
            return
        img = self.resize_to_fit(minimap)
        if self._location is not None:
            utils.draw_location(img, self._location, (0, 255, 0))
        self.draw(img)

    def draw_point(self, location):
        """Draws a circle representing a Point centered at LOCATION."""

        self._location = location
        self._show()

    def draw_default(self):
        """Displays just the minimap sample without any markings."""

        self._location = None
        self._show()

    def redraw(self):
        """Re-draws the current point if it exists, otherwise resets to the default state."""

        selects = self.parent.routine.components.listbox.curselection()
        if len(selects) > 0:
            index = int(selects[0])
            obj = config.routine[index]
            if isinstance(obj, Point):
                self.draw_point(obj.location)
                self.parent.record.clear_selection()
            else:
                self.draw_default()
        else:
            self.draw_default()

    def resize_to_fit(self, img):
        """Returns a copy of IMG resized to fit the Canvas."""

        height, width, _ = img.shape
        ratio = min(self.WIDTH / width, self.HEIGHT / height)
        new_width = int(width * ratio)
        new_height = int(height * ratio)
        if new_height * new_width > 0:
            img = cv2.resize(img, (new_width, new_height), interpolation=cv2.INTER_AREA)
        return img

    def draw(self, img):
        """Draws IMG onto the Canvas."""

        if config.layout:
            config.layout.draw(img)     # Display the current Layout

        img = ImageTk.PhotoImage(Image.fromarray(img))
        if self.container is None:
            self.container = self.canvas.create_image(self.WIDTH // 2,
                                                      self.HEIGHT // 2,
                                                      image=img, anchor=tk.CENTER)
        else:
            self.canvas.itemconfig(self.container, image=img)
            self.canvas.coords(self.container, self.WIDTH // 2, self.HEIGHT // 2)
        self._img = img                 # Prevent garbage collection
