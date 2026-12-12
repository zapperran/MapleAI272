import time
import tkinter as tk
from src.gui.interfaces import LabelFrame
from src.gui import theme
from src.common import config


class Live(LabelFrame):
    """Live numbers: where the character is, what it is doing, how long it has been running."""

    ROWS = ('Position', 'Heading to', 'Rune', 'Attack', 'Running for', 'Runes solved')

    def __init__(self, parent, rows=None, title='Live', **kwargs):
        super().__init__(parent, title, **kwargs)
        self.grid_columnconfigure(1, weight=1)
        self.vars = {}
        small = theme.bold_font(9)
        for row, name in enumerate(rows or self.ROWS):
            self.grid_rowconfigure(row, weight=1)
            self.vars[name] = tk.StringVar(value='-')
            tk.Label(self, text=name, font=small, fg=theme.MUTED, bg=theme.CARD, anchor='w') \
                .grid(row=row, column=0, padx=(2, 10), pady=2, sticky=tk.W)
            theme.Slot(self, self.vars[name], width=232).grid(row=row, column=1, pady=2, sticky=tk.E)
        self._started = None
        self._total = 0.0

    def _uptime(self):
        now = time.time()
        if config.enabled:
            if self._started is None:
                self._started = now
            elapsed = self._total + (now - self._started)
        else:
            if self._started is not None:
                self._total += now - self._started
                self._started = None
            elapsed = self._total
        m, s = divmod(int(elapsed), 60)
        h, m = divmod(m, 60)
        return f'{h}:{m:02d}:{s:02d}' if h else f'{m}:{s:02d}'

    def refresh(self):
        # Rows this copy doesn't show are simply ignored
        class _Skip:
            def set(self, _): pass
        v = {name: self.vars.get(name, _Skip()) for name in self.ROWS}
        px, py = config.player_pos
        v['Position'].set(f'{px:.3f}, {py:.3f}')

        bot = getattr(config, 'bot', None)
        heading = '-'
        try:
            if bot is not None and bot.rune_active:
                heading = 'the rune'
            else:
                loc = getattr(config.routine.sequence[config.routine.index], 'location', None)
                if loc:
                    heading = f'{loc[0]:.2f}, {loc[1]:.2f}'
        except Exception:
            pass
        v['Heading to'].set(heading if config.enabled else '-')

        cooldown = getattr(config, 'rune_cooldown', None)
        if cooldown is not None and cooldown.active:
            v['Rune'].set('on cooldown')
        elif bot is not None and bot.rune_active:
            v['Rune'].set(f'active at {bot.rune_pos[0]:.2f}, {bot.rune_pos[1]:.2f}')
        else:
            v['Rune'].set('none')

        thread = getattr(config, 'tb_thread', None)
        if not config.enabled:
            attack = 'stopped'
        elif not (thread and thread.is_alive()):
            attack = 'no chain loaded'
        elif getattr(config, 'tb_pause', 0) or getattr(config, 'attack_paused', False):
            attack = 'paused (moving / rune)'
        else:
            attack = 'chaining'
        v['Attack'].set(attack)

        v['Running for'].set(self._uptime())
        solved = getattr(config, 'runes_solved', 0)
        failed = getattr(config, 'runes_failed', 0)
        v['Runes solved'].set(f'{solved}  ({failed} failed)')
