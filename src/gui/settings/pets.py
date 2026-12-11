import tkinter as tk
from src.gui.interfaces import LabelFrame, Frame
from src.gui import theme
from src.common.interfaces import Configurable


class Pets(LabelFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, 'Pets', **kwargs)

        self.pet_settings = PetSettings('pets')
        self.auto_feed = tk.BooleanVar(value=self.pet_settings.get('Auto-feed'))
        self.num_pets = tk.IntVar(value=self.pet_settings.get('Num pets'))

        self.grid_columnconfigure(0, weight=1)
        small = theme.bold_font(9)

        tk.Label(self, text='Auto-feed', font=small, fg=theme.MUTED, anchor='w') \
            .grid(row=0, column=0, sticky=tk.W, padx=(2, 10), pady=4)
        check = tk.Checkbutton(self, variable=self.auto_feed, text='On', command=self._on_change,
                               font=small)
        check.grid(row=0, column=1, sticky=tk.E, pady=4)

        tk.Label(self, text='Number of pets to feed', font=small, fg=theme.MUTED, anchor='w') \
            .grid(row=1, column=0, sticky=tk.W, padx=(2, 10), pady=4)
        radio_group = Frame(self)
        radio_group.grid(row=1, column=1, sticky=tk.E, pady=4)
        for i in range(1, 4):
            radio = tk.Radiobutton(radio_group, text=str(i), variable=self.num_pets, value=i,
                                   command=self._on_change, font=small)
            radio.pack(side=tk.LEFT, padx=(8, 0))

    def _on_change(self):
        self.pet_settings.set('Auto-feed', self.auto_feed.get())
        self.pet_settings.set('Num pets', self.num_pets.get())
        self.pet_settings.save_config()


class PetSettings(Configurable):
    DEFAULT_CONFIG = {
        'Auto-feed': False,
        'Num pets': 1
    }

    def get(self, key):
        return self.config[key]

    def set(self, key, value):
        assert key in self.config
        self.config[key] = value
