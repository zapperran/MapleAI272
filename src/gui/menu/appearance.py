"""The Theme menu: pick the colors MapleAI uses. The choice is saved and applies on the next start."""

import tkinter as tk
from tkinter.messagebox import showinfo
from src.common import prefs, config
from src.gui import theme
from src.gui.interfaces import MenuBarItem


class Appearance(MenuBarItem):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, 'Theme', **kwargs)
        self.choice = tk.StringVar(value=theme.current_theme)
        for name in theme.THEMES:
            self.add_radiobutton(label=name, variable=self.choice, value=name,
                                 selectcolor=theme.RUBY_LIGHT, command=self._chosen)

    def _chosen(self):
        name = self.choice.get()
        if name not in theme.THEMES:
            return
        prefs.set('theme', name)
        try:
            theme.retheme(config.gui.root, name)          # recolors the open window; nothing is rebuilt
        except Exception as e:
            print(f'[!] Could not switch the theme while open: {e}')
            showinfo('Theme', f'{name} is saved.\n\nClose and reopen MapleAI to see it.')
