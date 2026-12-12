"""The Profits page: the live minimap, the numbers for the run that is going now with a running average of every
past run, and a button that opens the list of past runs. It is the same picture as the report that appears when a
run ends, except that it keeps updating."""

import tkinter as tk
from tkinter import ttk
from src.common import config, prefs
from src.gui.interfaces import Tab
from src.gui.profits.table import ProfitTable
from src.gui.profits.history import open_history
from src.gui.view.minimap import Minimap
from src.gui import theme


class Profits(Tab):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, 'Profits', **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.minimap = Minimap(self)
        self.minimap.FULL_SIZE = (760, 280)                  # a little shorter than on View: the table has to fit under it
        self.minimap.set_compact(False)
        self.minimap.grid(row=0, column=0, padx=18, pady=(12, 6))
        self.table = ProfitTable(self)
        self.table.grid(row=1, column=0, sticky=tk.NSEW, padx=18, pady=(0, 4))
        bar = tk.Frame(self, bg=theme.BG)
        bar.grid(row=2, column=0, sticky=tk.EW, padx=22, pady=(2, 12))
        self.require = tk.BooleanVar(value=prefs.get('require_inventory', True))
        self.require_box = ttk.Checkbutton(bar, text='Pause the macro when the Inventory window is not showing',
                                           variable=self.require, command=self._save_require)
        self.require_box.pack(side=tk.LEFT)
        self.history_button = theme.CrystalButton(bar, 'Past Runs', command=lambda: open_history(self), kind='soft',
                                                  width=130)
        self.history_button.pack(side=tk.RIGHT)
        self.after(400, self._refresh)

    def _save_require(self):
        prefs.set('require_inventory', bool(self.require.get()))

    def set_compact(self, on):
        """Compact: a smaller minimap above the numbers of the current run."""
        self.minimap.set_compact(on)
        if not on:
            self.minimap.FULL_SIZE = (760, 280)
            self.minimap.WIDTH, self.minimap.HEIGHT = self.minimap.FULL_SIZE
            self.minimap.canvas.configure(width=self.minimap.WIDTH, height=self.minimap.HEIGHT)

    def _refresh(self):
        tracker = getattr(config, 'tracker', None)
        try:
            if tracker is not None and self.winfo_ismapped():
                self.table.render(tracker.snapshot())
        except Exception as e:
            print(f'[!] Profits page: {e}')
        self.after(500, self._refresh)
