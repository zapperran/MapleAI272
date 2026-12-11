"""Displays MapleAI's current settings and allows the user to edit them.

Two columns of equal width. Every row inside a panel is built the same way (name on the left, the
control on the right), so the panels line up with each other."""

import tkinter as tk
from src.gui.interfaces import KeyBindings
from src.gui.settings.pets import Pets
from src.gui.settings.item_buffs import ItemBuffs
from src.gui.interfaces import Tab, Frame
from src.gui import theme
from src.common import config


class Settings(Tab):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, 'Settings', **kwargs)

        self.grid_columnconfigure(0, weight=1, uniform='settings')
        self.grid_columnconfigure(1, weight=1, uniform='settings')
        self.grid_rowconfigure(0, weight=1)

        self.column1 = Frame(self, bg=theme.BG)
        self.column1.grid(row=0, column=0, sticky=tk.NSEW, padx=(18, 9), pady=(12, 16))
        self.column2 = Frame(self, bg=theme.BG)
        self.column2.grid(row=0, column=1, sticky=tk.NSEW, padx=(9, 18), pady=(12, 16))
        for column in (self.column1, self.column2):
            column.grid_columnconfigure(0, weight=1)

        # left column: MapleAI controls, in-game keys, item buffs (the last panel takes the spare height)
        self.controls = KeyBindings(self.column1, 'MapleAI Controls', config.listener)
        self.controls.grid(row=0, column=0, sticky=tk.EW)
        self.common_bindings = KeyBindings(self.column1, 'In-game Keybindings', config.bot)
        self.common_bindings.grid(row=1, column=0, sticky=tk.EW, pady=(12, 0))
        self.column1.grid_rowconfigure(2, weight=1)
        self.item_buffs = ItemBuffs(self.column1)
        self.item_buffs.grid(row=2, column=0, sticky=tk.NSEW, pady=(12, 0))

        # right column: pets, then the command book's keys (that panel takes the spare height)
        self.pets = Pets(self.column2)
        self.pets.grid(row=0, column=0, sticky=tk.EW)
        self.column2.grid_rowconfigure(1, weight=1)
        self.class_bindings = KeyBindings(self.column2, 'No Command Book Selected', None)
        self.class_bindings.grid(row=1, column=0, sticky=tk.NSEW, pady=(12, 0))

    def update_class_bindings(self):
        self.class_bindings.destroy()
        class_name = config.bot.command_book.name.replace('_', ' ').title()
        self.class_bindings = KeyBindings(self.column2, f'{class_name} Keybindings', config.bot.command_book)
        self.class_bindings.grid(row=1, column=0, sticky=tk.NSEW, pady=(12, 0))
