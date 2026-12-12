"""The list of past runs on the Profits page."""

import tkinter as tk
from src.common import profits
from src.common.profits import FIELDS, LABELS, COLORS
from src.gui.interfaces import LabelFrame
from src.gui import theme

SHOWN = 8


class PastRuns(LabelFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, 'Past Runs', **kwargs)
        for col in range(2 + len(FIELDS)):
            self.grid_columnconfigure(col, weight=1)
        self._rows = []
        self._signature = None
        self._runs = []

    def retheme(self):
        self._signature = None
        self.refresh(self._runs)

    def refresh(self, runs):
        sig = (len(runs), runs[-1].get('when') if runs else None)
        if sig == self._signature:
            return
        self._signature = sig
        self._runs = runs
        for child in self.winfo_children():
            if isinstance(child, tk.Label):
                child.destroy()
        small, mid = theme.bold_font(10), theme.bold_font(11)
        heads = ('When', 'Time') + tuple(f'{LABELS[f]} / Hr' for f in FIELDS)
        for col, name in enumerate(heads):
            colour = COLORS.get(FIELDS[col - 2], theme.MUTED) if col >= 2 else theme.MUTED
            tk.Label(self, text=name, font=small, fg=colour, bg=theme.CARD, anchor='w' if col < 2 else 'e') \
                .grid(row=0, column=col, sticky=tk.EW, padx=(0, 8), pady=(0, 4))
        if not runs:
            tk.Label(self, text='Finished runs of a minute or longer are listed here.', font=small, fg=theme.MUTED,
                     bg=theme.CARD, anchor='w').grid(row=1, column=0, columnspan=len(heads), sticky=tk.EW)
            return
        for r, run in enumerate(reversed(runs[-SHOWN:]), start=1):
            earlier = runs[:len(runs) - r]                         # judged against the runs before it
            avg = profits.averages(earlier)
            tk.Label(self, text=run.get('when', ''), font=small, fg=theme.TEXT, bg=theme.CARD, anchor='w') \
                .grid(row=r, column=0, sticky=tk.EW, padx=(0, 8), pady=2)
            tk.Label(self, text=profits.fmt_duration(run.get('seconds', 0)), font=small, fg=theme.TEXT, bg=theme.CARD,
                     anchor='w').grid(row=r, column=1, sticky=tk.EW, padx=(0, 8), pady=2)
            for col, field in enumerate(FIELDS, start=2):
                rate = (run.get('hour') or {}).get(field)
                text = profits.fmt_rate(field, rate)
                tk.Label(self, text=text, font=mid, fg=profits.grade(rate, avg[field]) or theme.MUTED, bg=theme.CARD,
                         anchor='e').grid(row=r, column=col, sticky=tk.EW, padx=(0, 8), pady=2)
