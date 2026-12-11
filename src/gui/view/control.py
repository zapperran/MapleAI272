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
            tk.Label(self, image=self.title_img, bg=theme.BG).grid(row=0, column=1, rowspan=2, sticky=tk.W)
        else:
            tk.Label(self, text='MapleAI', bg=theme.BG, fg=theme.RUBY_LIGHT,
                     font=(theme.FONT, 15, 'bold')).grid(row=0, column=1, rowspan=2, sticky=tk.W)
        right = tk.Frame(self, bg=theme.BG)
        right.grid(row=0, column=2, rowspan=2, sticky=tk.E)
        self.chip = theme.StatusChip(right, 'STOPPED', 'off', width=112)
        self.chip.pack(side=tk.LEFT, padx=(0, 14))
        self.button = theme.CrystalButton(right, '▶  Start', command=self.toggle, kind='primary',
                                          width=124, height=34, size=11)
        self.button.pack(side=tk.LEFT)
        self._shown = None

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
        state = bool(config.enabled)
        if state != self._shown:
            self._shown = state
            if state:
                self.chip.set('RUNNING', 'on')
                self.button.configure(text='■  Stop', kind='dark')
            else:
                self.chip.set('STOPPED', 'off')
                self.button.configure(text='▶  Start', kind='primary')
