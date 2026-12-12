"""Safety settings: what MapleAI does when another player's dot shows up on the minimap."""

import tkinter as tk
from tkinter import ttk
from src.gui import theme
from src.gui.interfaces import LabelFrame, Frame
from src.gui.settings.bindings import label
from src.modules.safety import SafetySettings, REACTIONS, COLORS
from src.common import config

ROWS = (('Strangers', 'Strangers (red)'), ('Party', 'Party (orange)'), ('Guild', 'Guild (blue)'))


class SafetyCard(LabelFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, 'Safety', **kwargs)
        self.add_info('Watches the minimap while MapleAI is running. When another player\'s dot shows up '
                      'on the minimap at all, MapleAI does what you pick for that kind of dot.\n\n'
                      'Ignore: nothing.\nOnly warn me: a line in the Activity Log.\n'
                      'Pause until they leave: stops, then carries on by itself once the map is clear.\n'
                      'Stop MapleAI: stops and stays stopped.\n'
                      'Close the game: stops MapleAI and ends the game straight away, then shows you why and '
                      'suggests restarting and changing channel. Type the game\'s program or window name in '
                      'Game name.\n\nYellow is you and green is an NPC, so neither counts.')
        safety = getattr(config, 'safety', None)
        self.settings = safety.settings if safety is not None else SafetySettings('safety')

        self.enabled = tk.BooleanVar(value=bool(self.settings.get('Enabled')))
        self.name = tk.StringVar(value=self.settings.get('Game name'))
        self.vars = {key: tk.StringVar(value=self.settings.get(key)) for key, _ in ROWS}

        body = Frame(self)
        body.pack(fill='both', expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure((0, 1, 2, 3), weight=1)

        ttk.Checkbutton(body, text='Watch for other players', variable=self.enabled, command=self._save
                        ).grid(row=0, column=0, sticky='w', padx=6)
        right = Frame(body)
        right.grid(row=0, column=1, sticky='e', padx=6)
        label(right, 'Game name').pack(side=tk.LEFT, padx=(0, 8))
        entry = tk.Entry(right, textvariable=self.name, width=16, justify='center', font=theme.bold_font(9))
        entry.pack(side=tk.LEFT, ipady=3)
        entry.bind('<FocusOut>', lambda e: self._save())
        entry.bind('<Return>', lambda e: self._save())

        for i, (key, text) in enumerate(ROWS, start=1):
            label(body, text).grid(row=i, column=0, sticky='w', padx=6)
            menu = ttk.OptionMenu(body, self.vars[key], self.vars[key].get(), *REACTIONS,
                                  command=lambda v: self._save())
            menu.grid(row=i, column=1, sticky='e', padx=6)

    def _save(self):
        self.settings.set('Enabled', self.enabled.get())
        self.settings.set('Game name', self.name.get().strip())
        for key, _ in ROWS:
            self.settings.set(key, self.vars[key].get())
        self.settings.save_config()
