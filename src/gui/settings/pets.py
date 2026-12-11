import tkinter as tk
from tkinter import ttk
from src.gui.interfaces import LabelFrame, Frame
from src.gui.settings.bindings import binding_box, label
from src.common.interfaces import Configurable
from src.common import config


class Pets(LabelFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, 'Pets', **kwargs)
        self.add_info('Feeds your pets by pressing the Feed key. All pets together are fed about every 20 '
                      'minutes. Clear the key with the x if you do not want a key pressed.')

        self.pet_settings = PetSettings('pets')
        self.auto_feed = tk.BooleanVar(value=self.pet_settings.get('Auto-feed'))
        self.num_pets = tk.IntVar(value=self.pet_settings.get('Num pets'))

        body = Frame(self)
        body.pack(fill='both', expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure((0, 1, 2), weight=1)

        ttk.Checkbutton(body, text='Auto-feed', variable=self.auto_feed, command=self._on_change
                        ).grid(row=0, column=0, columnspan=2, sticky='w', padx=6)

        label(body, 'Pets to feed').grid(row=1, column=0, sticky='w', padx=6)
        radios = Frame(body)
        radios.grid(row=1, column=1, sticky='e', padx=6)
        for i in range(1, 4):
            ttk.Radiobutton(radios, text=str(i), variable=self.num_pets, value=i,
                            command=self._on_change).pack(side=tk.LEFT, padx=(0, 10))

        label(body, 'Feed key').grid(row=2, column=0, sticky='w', padx=6)
        binding_box(body, config.bot, 'Feed pet', clearable=True).grid(row=2, column=1, sticky='e', padx=6)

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
