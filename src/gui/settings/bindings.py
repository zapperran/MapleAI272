"""Key boxes that are bound to a saved setting, and the Controls panel."""

import tkinter as tk
from src.common import config
from src.gui import theme
from src.gui.keybox import KeyBox
from src.gui.interfaces import LabelFrame, Frame


def binding_box(parent, target, name, clearable=False, width=96):
    """A KeyBox for TARGET.config[NAME] (TARGET is a Configurable: the bot, the listener ...). A change is saved
    at once, and only while the bot is not running."""

    def changed(value):
        if config.enabled:
            print('\n[!] Cannot change key bindings while MapleAI is enabled')
            return False
        if value:
            for other, key in target.config.items():
                if other != name and key == value:
                    print(f"[!] '{value}' is also used for '{other}'")
        target.config[name] = value
        target.save_config()
        return True

    return KeyBox(parent, value=target.config.get(name, ''), width=width, clearable=clearable, command=changed)


def label(parent, text):
    return tk.Label(parent, text=theme.title_case(text), anchor='w', font=theme.bold_font(9), fg=theme.MUTED, bg=theme.bg_of(parent))


class Controls(LabelFrame):
    """The keys MapleAI listens for, plus the key the bot presses to talk to NPCs and pick things up."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, 'Controls', **kwargs)
        self.add_info('The keys MapleAI itself listens for, and Interact: the game key for NPC / Gather, which '
                      'the bot presses to activate a rune. The bot needs all of these, so they can not be '
                      'left empty.')
        rows = (('Start / stop', config.listener, 'Start/stop'),
                ('Reload routine', config.listener, 'Reload routine'),
                ('Record position', config.listener, 'Record position'),
                ('Interact (NPC / Gather)', config.bot, 'Interact'))
        grid = Frame(self)
        grid.pack(fill='both', expand=True)
        grid.columnconfigure((0, 1), weight=1, uniform='c')
        grid.rowconfigure((0, 1), weight=1)
        for i, (text, target, name) in enumerate(rows):
            cell = Frame(grid)
            cell.grid(row=i // 2, column=i % 2, sticky='ew', padx=6, pady=4)
            cell.columnconfigure(0, weight=1)
            label(cell, text).grid(row=0, column=0, sticky='w')
            binding_box(cell, target, name).grid(row=0, column=1, sticky='e')
