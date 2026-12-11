import tkinter as tk
from src.gui.interfaces import LabelFrame
from src.gui import theme
from src.common import config, utils


class Status(LabelFrame):
    """What is loaded: the command book and the minimap. Click either one to change it.
    (There is no routine row: the waypoints are built from the minimap automatically.)"""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, 'Setup', **kwargs)
        self.grid_columnconfigure(1, weight=1)

        self.curr_cb = tk.StringVar()                    # the Edit tab also reads this one
        self.curr_minimap = tk.StringVar()
        self._cb_text = tk.StringVar(value='(click to load)')
        self._mm_text = tk.StringVar(value='(click to pick)')
        self.curr_cb.trace_add('write', lambda *a: self._cb_text.set(self.curr_cb.get() or '(click to load)'))
        self.curr_minimap.trace_add('write', lambda *a: self._mm_text.set(self.curr_minimap.get() or '(click to pick)'))

        small = theme.bold_font(9)
        rows = (('Command book', self._cb_text, self._pick_command_book),
                ('Minimap', self._mm_text, self._pick_minimap))
        for row, (label, var, action) in enumerate(rows):
            self.grid_rowconfigure(row, weight=1)
            tk.Label(self, text=label, font=small, fg=theme.MUTED, bg=theme.CARD, anchor='w') \
                .grid(row=row, column=0, padx=(2, 10), pady=3, sticky=tk.W)
            theme.Slot(self, var, width=232, height=30, command=action).grid(row=row, column=1, pady=3, sticky=tk.E)

    # Same actions as File > Load Command Book / Load Minimap (they already refuse while the bot runs).
    def _pick_command_book(self):
        from src.gui.menu.file import File
        utils.async_callback(self, File._load_commands)()

    def _pick_minimap(self):
        from src.gui.menu.file import File
        utils.async_callback(self, File._load_minimap)()

    def set_cb(self, string):
        self.curr_cb.set(string or '')

    def set_routine(self, string):
        """Kept so older code that still calls it does not break. The routine is automatic now."""
        pass

    def set_minimap(self, string):
        """Set the displayed minimap filename."""
        self.curr_minimap.set(string or '')
