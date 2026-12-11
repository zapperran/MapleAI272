"""A real dropdown list: a small popup under a box with the choices, a search field when the list is long,
and keyboard control (Up / Down / Enter / Escape). Used by the Command book and Minimap boxes (View > Setup)."""

import tkinter as tk
from tkinter import ttk
from src.gui import theme

ROW = 22


class DropdownPopup:
    def __init__(self, anchor, items, on_pick, current=None, extra=None, min_width=0, max_rows=12):
        """ITEMS: list of (label, value). EXTRA: optional (label, value) pinned at the bottom (e.g. Browse...).
        ON_PICK(value) is called with the chosen value. CURRENT is the value to highlight."""
        self.anchor, self.on_pick, self.extra = anchor, on_pick, extra
        self.items = list(items)
        self.current = current
        self.top = tk.Toplevel(anchor)
        self.top.withdraw()
        self.top.overrideredirect(True)
        self.top.configure(bg=theme.RUBY_LIGHT)
        inner = tk.Frame(self.top, bg=theme.INSET)
        inner.pack(fill='both', expand=True, padx=1, pady=1)

        self.search = tk.StringVar()
        self.entry = None
        if len(self.items) > 10:
            self.entry = tk.Entry(inner, textvariable=self.search, font=theme.bold_font(9), bg=theme.INSET, fg=theme.TEXT,
                                  insertbackground=theme.TEXT, relief='flat', highlightthickness=1,
                                  highlightbackground=theme.BORDER, highlightcolor=theme.RUBY_LIGHT)
            self.entry.pack(fill='x', padx=6, pady=(6, 2), ipady=3)
            self.search.trace_add('write', lambda *a: self._fill())

        row = tk.Frame(inner, bg=theme.INSET)
        row.pack(fill='both', expand=True, padx=2, pady=2)
        self.rows = min(max_rows, max(3, len(self.items) + (1 if extra else 0)))
        self.list = tk.Listbox(row, height=self.rows, font=theme.bold_font(9), bg=theme.INSET, fg=theme.TEXT,
                               selectbackground=theme.RUBY, selectforeground=theme.ON_ACCENT, activestyle='none',
                               relief='flat', highlightthickness=0, borderwidth=0, exportselection=False)
        bar = ttk.Scrollbar(row, orient='vertical', command=self.list.yview)
        self.list.configure(yscrollcommand=bar.set)
        self.list.pack(side='left', fill='both', expand=True)
        self._bar = bar
        self._shown = []
        self._fill()

        width = max(min_width, anchor.winfo_width(),
                    max([theme.bold_font(9).measure(label) for label, _ in self.items + ([extra] if extra else [])]
                        + [0]) + 48)
        self.top.update_idletasks()
        height = self.top.winfo_reqheight()
        x, y = anchor.winfo_rootx(), anchor.winfo_rooty() + anchor.winfo_height() + 2
        screen_h = anchor.winfo_screenheight()
        if y + height > screen_h - 40:                       # no room below: open upwards
            y = max(0, anchor.winfo_rooty() - height - 2)
        self._width = width
        self.top.geometry(f'{width}x{height}+{x}+{y}')
        self.top.deiconify()
        self.top.lift()
        (self.entry or self.list).focus_force()

        self.list.bind('<ButtonRelease-1>', self._click)
        self.list.bind('<Motion>', self._hover)
        for w in (self.top, self.list, self.entry):
            if w is not None:
                w.bind('<Escape>', lambda e: self.close())
                w.bind('<Return>', lambda e: self._choose())
                w.bind('<Down>', lambda e: self._move(1))
                w.bind('<Up>', lambda e: self._move(-1))
        self._outside = anchor.winfo_toplevel().bind('<Button-1>', self._maybe_close, add='+')
        self.top.bind('<FocusOut>', lambda e: self.top.after(120, self._lost_focus))

    # ---- content -------------------------------------------------------------------------------
    def _fill(self):
        text = self.search.get().strip().lower()
        shown = [it for it in self.items if text in it[0].lower()]
        if self.extra:
            shown.append(self.extra)
        self._shown = shown
        self.list.delete(0, 'end')
        for label, _ in shown:
            self.list.insert('end', ' ' + label)
        if self.extra:
            self.list.itemconfigure(len(shown) - 1, fg=theme.MUTED)
        start = next((i for i, (_, v) in enumerate(shown) if v == self.current), 0 if shown else None)
        if start is not None:
            self.list.selection_set(start)
            self.list.see(start)
            self.list.activate(start)
        if len(shown) > self.rows:
            self._bar.pack(side='right', fill='y')
        else:
            self._bar.pack_forget()
        self.list.configure(height=max(3, min(self.rows, len(shown))))     # the box shrinks to what matches
        if getattr(self, '_width', None):
            self.top.update_idletasks()
            self.top.geometry(f'{self._width}x{self.top.winfo_reqheight()}')

    def _hover(self, e):
        i = self.list.nearest(e.y)
        if 0 <= i < len(self._shown):
            self.list.selection_clear(0, 'end')
            self.list.selection_set(i)

    def _move(self, d):
        cur = self.list.curselection()
        i = (cur[0] if cur else -1) + d
        i = max(0, min(len(self._shown) - 1, i))
        self.list.selection_clear(0, 'end')
        self.list.selection_set(i)
        self.list.see(i)
        return 'break'

    def _click(self, e):
        i = self.list.nearest(e.y)
        if 0 <= i < len(self._shown):
            self.list.selection_clear(0, 'end')
            self.list.selection_set(i)
            self._choose()

    def _choose(self):
        cur = self.list.curselection()
        if not cur or cur[0] >= len(self._shown):
            return
        value = self._shown[cur[0]][1]
        self.close()
        self.on_pick(value)

    # ---- closing -------------------------------------------------------------------------------
    def _maybe_close(self, e):
        try:
            inside = str(e.widget).startswith(str(self.top))
        except Exception:
            inside = False
        if not inside:
            self.close()

    def _lost_focus(self):
        try:
            if self.top.winfo_exists() and self.top.focus_displayof() is None:
                self.close()
        except tk.TclError:
            pass

    def close(self):
        try:
            self.anchor.winfo_toplevel().unbind('<Button-1>', self._outside)
        except Exception:
            pass
        try:
            self.top.destroy()
        except tk.TclError:
            pass
        popups = getattr(self.anchor, '_popup', None)
        if popups is self:
            self.anchor._popup = None
