import threading
import tkinter as tk
from src.gui import theme
from src.common import config


class Banner(tk.Frame):
    """Top of the View page: logo, title, run state and the big Start / Stop button."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg=theme.BG, **kwargs)
        self.grid_columnconfigure(1, weight=1)

        self.icon = None
        try:
            icon = tk.PhotoImage(file='assets/icon.png')
            factor = max(1, icon.width() // 30)
            self.icon = icon.subsample(factor, factor)
            tk.Label(self, image=self.icon, bg=theme.BG).grid(row=0, column=0, rowspan=2, padx=(0, 10))
        except Exception:
            pass

        self.title_img = theme.heading_image('MapleAI', 30, theme.RUBY_LIGHT, shadow=theme.TITLE_SHADOW)
        if self.title_img:
            self.title_label = tk.Label(self, image=self.title_img, bg=theme.BG)
        else:
            self.title_label = tk.Label(self, text='MapleAI', bg=theme.BG, fg=theme.RUBY_LIGHT,
                                        font=(theme.FONT, 15, 'bold'))
        self.title_label.grid(row=0, column=1, rowspan=2, sticky=tk.W)
        # attack speed (turtle = careful, dog = balanced, rabbit = fast): only shown in compact mode, where
        # the full Attack Speed panel is hidden
        self.speed = tk.Frame(self, bg=theme.BG)
        self.speed_buttons = {}
        for i, (name, icon) in enumerate((('Careful', 'turtle'), ('Balanced', 'dog'), ('Fast', 'rabbit'))):
            b = theme.CrystalButton(self.speed, '', command=lambda n=name: self.choose_speed(n), kind='soft',
                                    width=44, height=28, icon=icon, tip=name)
            b.pack(side=tk.LEFT, padx=(0 if i == 0 else 4, 0))
            self.speed_buttons[name] = b
        self._speed_shown = None
        right = tk.Frame(self, bg=theme.BG)
        right.grid(row=0, column=2, rowspan=2, sticky=tk.E)
        self.chip = theme.StatusChip(right, 'STOPPED', 'off', width=112)
        self.chip.pack(side=tk.LEFT, padx=(0, 14))
        self.button = theme.CrystalButton(right, '▶  Start', command=self.toggle, kind='primary',
                                          width=124, height=34, size=11)
        self.button.pack(side=tk.LEFT)
        self._shown = None

    def set_compact(self, on):
        if on:
            self.speed.grid(row=0, column=1, rowspan=2, sticky=tk.E, padx=(0, 10))
            self._speed_shown = None
            self.refresh_speed()
        else:
            self.speed.grid_remove()

    @staticmethod
    def _module():
        book = getattr(getattr(config, 'bot', None), 'command_book', None)
        return getattr(book, 'module', None)

    def choose_speed(self, name):
        module = self._module()
        if module is not None and hasattr(module, 'apply_speed'):
            module.apply_speed(name)
            self.refresh_speed()
            try:
                config.gui.view.combat.refresh(force=True)      # keeps the full panel in step
            except Exception:
                pass

    def refresh_speed(self):
        module = self._module()
        supported = module is not None and hasattr(module, 'apply_speed')
        current = getattr(module, 'SPEED_NAME', None) if supported else None
        if (supported, current) == self._speed_shown:
            return
        self._speed_shown = (supported, current)
        for name, b in self.speed_buttons.items():
            b.configure(kind='primary' if name == current else 'soft',
                        state='normal' if supported else 'disabled')

    def retheme(self):
        """The title is a picture drawn in the theme's colors: draw it again."""
        img = theme.heading_image('MapleAI', 30, theme.RUBY_LIGHT, shadow=theme.TITLE_SHADOW)
        if img:
            self.title_img = img
            self.title_label.configure(image=img)

    def toggle(self):
        from src.modules.listener import Listener
        if not config.enabled and getattr(getattr(config, 'bot', None), 'command_book', None) is None:
            print('\n[!] Load a command book first (File > Load Command Book). No routine file is needed.')
            return
        threading.Thread(target=Listener.toggle_enabled, daemon=True).start()
        self.after(700, self._focus_game)

    def _focus_game(self):
        """Hand the keyboard back to the game, otherwise the bot's key presses would go to this window."""
        if not config.enabled:
            return
        try:
            import ctypes
            from src.modules.capture import _find_game_window
            handle = _find_game_window()
            if handle:
                ctypes.windll.user32.SetForegroundWindow(handle)
        except Exception:
            pass

    def refresh(self):
        if self.speed.winfo_ismapped():
            self.refresh_speed()
        state = bool(config.enabled)
        if state != self._shown:
            self._shown = state
            if state:
                self.chip.set('RUNNING', 'on')
                self.button.configure(text='■  Stop', kind='dark')
            else:
                self.chip.set('STOPPED', 'off')
                self.button.configure(text='▶  Start', kind='primary')
