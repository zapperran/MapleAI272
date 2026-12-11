"""A menu for loading routines and command books."""

import tkinter as tk
from src.gui.menu.file import File
from src.gui.menu.update import Update
from src.gui.menu.appearance import Appearance


class Menu(tk.Menu):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)

        self.file = File(self, tearoff=0)
        self.update = Update(self, tearoff=0)
        self.theme = Appearance(self, tearoff=0)
