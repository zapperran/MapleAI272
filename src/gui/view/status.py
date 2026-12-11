import os
import tkinter as tk
from src.common import config, utils
from src.gui.interfaces import LabelFrame
from src.gui import theme
from src.gui.dropdown import DropdownPopup

BROWSE = ('Browse files...', '__browse__')


class Status(LabelFrame):
    """What is loaded: the command book and the minimap. Each one is a dropdown that lists what is available,
    with Browse... at the bottom for a file somewhere else.
    (There is no routine row: the waypoints are built from the minimap automatically.)"""

    SLOT = 312

    def __init__(self, parent, **kwargs):
        super().__init__(parent, 'Setup', **kwargs)
        self.grid_columnconfigure(1, weight=1)

        self.curr_cb = tk.StringVar()                    # the file name that is loaded (the Edit tab reads it)
        self.curr_minimap = tk.StringVar()
        self._cb_text = tk.StringVar(value='Select a Command Book')
        self._mm_text = tk.StringVar(value='Select a Minimap')
        self.curr_cb.trace_add('write', lambda *a: self._cb_text.set(
            theme.friendly_name(self.curr_cb.get()) if self.curr_cb.get() else 'Select a Command Book'))
        self.curr_minimap.trace_add('write', lambda *a: self._mm_text.set(
            theme.friendly_name(self.curr_minimap.get()) if self.curr_minimap.get() else 'Select a Minimap'))

        small = theme.bold_font(9)
        self.slots = {}
        rows = (('Command Book', self._cb_text, 'cb'), ('Minimap', self._mm_text, 'mm'))
        for row, (label, var, which) in enumerate(rows):
            self.grid_rowconfigure(row, weight=1)
            tk.Label(self, text=label, font=small, fg=theme.MUTED, bg=theme.CARD, anchor='w') \
                .grid(row=row, column=0, padx=(2, 10), pady=3, sticky=tk.W)
            slot = theme.Slot(self, var, width=self.SLOT, height=30, command=lambda w=which: self._open(w))
            slot.grid(row=row, column=1, pady=3, sticky=tk.E)
            self.slots[which] = slot

    # ---- what the lists offer -----------------------------------------------------------------------
    @staticmethod
    def command_books():
        folder = os.path.join(config.RESOURCES_DIR, 'command_books')
        try:
            names = sorted(f for f in os.listdir(folder) if f.endswith('.py') and not f.startswith('_'))
        except OSError:
            names = []
        items = [(theme.friendly_name(n), os.path.join(folder, n)) for n in names]
        return sorted(items, key=lambda it: it[0].lower())

    @staticmethod
    def minimaps():
        from src.gui.menu.file import get_minimaps_dir
        folder = get_minimaps_dir()
        try:
            names = [f for f in os.listdir(folder) if f.lower().endswith('.png')]
        except OSError:
            names = []
        items = [(theme.friendly_name(n), os.path.join(folder, n)) for n in names]
        return sorted(items, key=lambda it: (it[0].rsplit(' ', 1)[0].lower(), _num(it[0])))

    def _open(self, which):
        slot = self.slots[which]
        old = getattr(slot, '_popup', None)
        if old is not None:                                  # clicking the box again closes the list
            old.close()
            slot._popup = None
            return
        if which == 'cb':
            items, current = self.command_books(), self._current_path('cb')
        else:
            items, current = self.minimaps(), self._current_path('mm')
        slot._popup = DropdownPopup(slot, items, lambda v, w=which: self._picked(w, v), current=current,
                                    extra=BROWSE, min_width=self.SLOT)

    def _current_path(self, which):
        if which == 'cb':
            book = getattr(config.bot, 'command_book', None)
            return os.path.join(config.RESOURCES_DIR, 'command_books', self.curr_cb.get()) if book else None
        return getattr(config, 'selected_minimap_path', None)

    def _picked(self, which, value):
        """The same actions as File > Load Command Book / Load Minimap (they refuse while the bot runs)."""
        from src.gui.menu.file import File
        path = None if value == BROWSE[1] else value
        action = File._load_commands if which == 'cb' else File._load_minimap
        utils.async_callback(self, action, path)()

    # ---- called by the loaders ----------------------------------------------------------------------
    def set_cb(self, string):
        self.curr_cb.set(string or '')

    def set_routine(self, string):
        """Kept so older code that still calls it does not break. The routine is automatic now."""
        pass

    def set_minimap(self, string):
        self.curr_minimap.set(string or '')


def _num(label):
    tail = label.rsplit(' ', 1)[-1]
    return int(tail) if tail.isdigit() else 0
