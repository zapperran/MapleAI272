"""User friendly GUI to interact with MapleAI."""

import os
import time
import threading
import tkinter as tk
from tkinter import ttk
from src.common import config, settings, session, prefs
from src.gui import Menu, View, Edit, Settings, theme


class GUI:
    DISPLAY_FRAME_RATE = 15        # the minimap image is updated in place (no leak), so this can be higher
    SIZE = (1400, 880)             # the starting size of every page; the window can be made bigger
    COMPACT_SIZE = (680, 740)      # the window in compact mode (the width grows if the button strip needs it)

    def __init__(self):
        config.gui = self

        self.root = tk.Tk()
        self.root.attributes('-alpha', 0.0)   # invisible until every page is built, so the window appears once
        self.root.title('MapleAI')
        icon = tk.PhotoImage(file='assets/icon.png')
        self.root.iconphoto(False, icon)
        # Never taller or wider than the screen, but never below what the layout needs.
        width = min(GUI.SIZE[0], self.root.winfo_screenwidth() - 20)
        height = min(GUI.SIZE[1], self.root.winfo_screenheight() - 80)
        self.root.geometry(f'{width}x{height}')
        self._compact = False                  # which layout is showing; it follows the window size
        self._compact_request = False
        self._notices = []                     # (title, text) pairs waiting to be shown
        self._toasts = []                      # (title, text, seconds) small popups that close by themselves
        self._sync_job = None
        self._full_size = (width, height)      # the size to come back to when the Compact button is pressed again
        self._full_min = (width, height)       # at least this big (or maximized): the full layout, otherwise compact
        self.root.resizable(True, True)
        theme.apply_theme(self.root)
        self.root.configure(bg=theme.BG)

        # Initialize GUI variables
        self.routine_var = tk.StringVar()

        # Build the GUI. The File / Update / Theme menus open from glass buttons (no white Windows menu bar).
        self.menu = Menu(self.root)

        top = tk.Frame(self.root, bg=theme.BG)
        top.pack(side=tk.TOP, fill=tk.X, padx=14, pady=(8, 0))
        self.navigation = ttk.Notebook(self.root)
        self.tabs = theme.PillTabs(top, self.navigation, extras=[
            ('File', lambda b: self._open_menu(b, self.menu.file)),
            ('Update', lambda b: self._open_menu(b, self.menu.update)),
            ('Theme', lambda b: self._open_menu(b, self.menu.theme)),
        ], toggle=('Compact', self._toggle_compact))
        self.tabs.pack(side=tk.LEFT)

        self.view = View(self.navigation)
        self.edit = Edit(self.navigation)
        self.settings = Settings(self.navigation)

        self.tabs.build()
        self.root.minsize(*self._compact_min())
        self.navigation.pack(expand=True, fill='both')
        self.navigation.bind('<<NotebookTabChanged>>', self._resize_window)
        self.root.focus()
        if prefs.get('compact', False):
            self.set_compact(True, save=False)       # start small, so the window only ever appears once

        # Build every page now, while the window is still invisible, then show it (once)
        self._prewarm()
        self.root.bind('<Configure>', self._on_configure)      # the layout follows the window size from now on
        # Restore previous session after a short delay (so window is shown)
        self.root.after(150, self._restore_session)

    def _toggle_compact(self):
        self.set_compact(not self._compact)

    def request_compact_toggle(self):
        """Called from the keyboard thread: Tk must only be touched on its own thread, so the request is
        picked up by the window a moment later."""
        self._compact_request = True

    def show_notice(self, title, text):
        """Called from other threads: shows a message box on the window's own thread."""
        self._notices.append((title, text))

    def show_toast(self, title, text, seconds=5):
        """Called from other threads: a small popup that closes by itself after SECONDS (a click closes it sooner).
        It never takes the keyboard from the game, so it is safe to show while playing."""
        self._toasts.append((title, text, seconds))

    def _make_toast(self, title, text, seconds):
        import tkinter as tk
        win = tk.Toplevel(self.root)
        win.overrideredirect(True)                       # no title bar and no focus: the game keeps the keyboard
        win.attributes('-topmost', True)
        win.configure(bg=theme.BORDER)
        body = tk.Frame(win, bg=theme.CARD)
        body.pack(padx=2, pady=2)
        tk.Label(body, text=title, bg=theme.CARD, fg=theme.RUBY_LIGHT, font=(theme.FONT, 12, 'bold')).pack(
            padx=18, pady=(12, 2))
        tk.Label(body, text=text, bg=theme.CARD, fg=theme.TEXT, font=(theme.FONT, 10, 'bold'), justify='center',
                 wraplength=360).pack(padx=18, pady=(0, 8))
        bar = tk.Canvas(body, height=4, width=364, bg=theme.INSET, highlightthickness=0)
        bar.pack(padx=18, pady=(0, 12))
        fill = bar.create_rectangle(0, 0, 364, 4, fill=theme.RUBY, width=0)
        win.update_idletasks()
        w, h = win.winfo_reqwidth(), win.winfo_reqheight()
        win.geometry(f'{w}x{h}+{(win.winfo_screenwidth() - w) // 2}+{max(20, win.winfo_screenheight() // 8)}')
        start = time.time()

        def tick():
            left = 1.0 - (time.time() - start) / max(0.5, seconds)
            if left <= 0:
                close()
                return
            bar.coords(fill, 0, 0, int(364 * left), 4)
            win.after(50, tick)

        def close(_e=None):
            try:
                win.destroy()
            except Exception:
                pass

        for widget in (win, body) + tuple(body.winfo_children()):
            widget.bind('<Button-1>', close)
        tick()

    def _poll_requests(self):
        while self._toasts:
            title, text, seconds = self._toasts.pop(0)
            try:
                self._make_toast(title, text, seconds)
            except Exception as e:
                print(f'[!] Could not show the popup: {e}')
        if self._compact_request:
            self._compact_request = False
            self.set_compact(not self._compact)
        self.root.after(60, self._poll_requests)         # scheduled first: the message box below waits for you
        while self._notices:
            title, text = self._notices.pop(0)
            try:
                from tkinter import messagebox
                self.root.deiconify()
                messagebox.showwarning(title, text, parent=self.root)
            except Exception as e:
                print(f'[!] Could not show the message: {e}')

    def _compact_min(self):
        """The smallest the window can be made: the button strip has to fit."""
        self.root.update_idletasks()
        need = self.tabs.winfo_reqwidth() + 44
        return (min(need, self.root.winfo_screenwidth() - 20), min(600, self.root.winfo_screenheight() - 80))

    def set_compact(self, on, save=True):
        """The Compact button / hotkey: resizes the window to the small size (or back to the size it had).
        The layout itself follows the window size, so dragging the edges or maximizing works the same way."""
        on = bool(on)
        if on == self._compact:
            return
        root = self.root
        shown = root.winfo_ismapped()
        if shown and root.state() == 'zoomed':
            root.state('normal')
        w, h = root.winfo_width(), root.winfo_height()
        if on:
            if shown and w >= self._full_min[0] and h >= self._full_min[1]:
                self._full_size = (w, h)
            size = (min(max(GUI.COMPACT_SIZE[0], self._compact_min()[0]), root.winfo_screenwidth() - 20),
                    min(GUI.COMPACT_SIZE[1], root.winfo_screenheight() - 80))
        else:
            size = (max(self._full_size[0], self._full_min[0]), max(self._full_size[1], self._full_min[1]))
        root.geometry(f'{size[0]}x{size[1]}')
        self._apply_layout(on)                    # no waiting for the resize event: one repaint, already finished
        if save:
            prefs.set('compact', on)

    def _on_configure(self, event):
        if event.widget is not self.root or self._sync_job is not None:
            return
        self._sync_job = self.root.after(30, self._sync_layout)

    def _sync_layout(self):
        """Full layout when the window is big enough (or maximized), compact layout when it is smaller."""
        self._sync_job = None
        root = self.root
        if not root.winfo_ismapped():
            return
        w, h = root.winfo_width(), root.winfo_height()
        zoomed = root.state() == 'zoomed'
        want = (not zoomed) and (w < self._full_min[0] or h < self._full_min[1])
        if want != self._compact:
            self._apply_layout(want)
            prefs.set('compact', want)
        if not want and not zoomed:
            self._full_size = (w, h)              # remembers the size the person chose

    def _apply_layout(self, on):
        self._compact = on
        for page in (self.view, self.edit, self.settings):
            try:
                page.set_compact(on)
            except Exception as e:
                print(f'[!] Compact mode: {e}')
        self.tabs.set_toggle(on)
        self.root.update_idletasks()
        self._finish_draw(self.root)

    def _finish_draw(self, widget):
        """Draws every panel that is still waiting for its resize delay, and the two minimaps."""
        stack = [widget]
        while stack:
            w = stack.pop()
            if isinstance(w, theme.Card):
                w.flush()
            stack.extend(w.winfo_children())
        for page in (self.view, self.edit):
            try:
                if page.winfo_ismapped():
                    page.minimap.display_minimap()
            except Exception:
                pass
        widget.update_idletasks()

    def _prewarm(self):
        """Visits every page once while the window is invisible, so the panel images are already built
        and switching tabs later is instant. Ends by making the window visible."""
        try:
            for tab in self.navigation.tabs():
                self.navigation.select(tab)
                self.root.update()
            self._warm_other_layout()
            self.navigation.select(self.navigation.tabs()[0])
            self.root.update()
        except Exception:
            pass
        finally:
            try:
                self.root.attributes('-alpha', 1.0)
            except Exception:
                pass

    def _warm_other_layout(self):
        """Builds the panel pictures of the layout that is NOT showing (still invisible), so the first press of
        the Compact button is as quick as every later one."""
        root = self.root
        was = self._compact
        old = root.winfo_geometry()
        if was:
            size = (max(self._full_size[0], self._full_min[0]), max(self._full_size[1], self._full_min[1]))
        else:
            size = (min(max(GUI.COMPACT_SIZE[0], self._compact_min()[0]), root.winfo_screenwidth() - 20),
                    min(GUI.COMPACT_SIZE[1], root.winfo_screenheight() - 80))
        root.geometry(f'{size[0]}x{size[1]}')
        self._apply_layout(not was)
        for tab in self.navigation.tabs():
            self.navigation.select(tab)
            root.update()
        root.geometry(old.split('+')[0])
        self._apply_layout(was)
        root.update()

    def _open_menu(self, button, menu):
        """Pops a menu up just under the glass button that was clicked."""
        try:
            menu.tk_popup(button.winfo_rootx(), button.winfo_rooty() + button.winfo_height() + 2)
        finally:
            menu.grab_release()

    def _restore_session(self):
        """Load command book, routine, and minimap from last session."""
        data = session.load()
        if not data:
            return
        cb_path = data.get('command_book', '')
        routine_path = data.get('routine', '')
        if cb_path and os.path.isfile(cb_path):
            try:
                config.bot.load_commands(cb_path)
            except Exception:
                pass
        # auto.csv was only a placeholder from the days a routine file was needed: the points of each map
        # are saved on their own now, so only a routine file the user really made is loaded again.
        has_file = bool(routine_path and os.path.isfile(routine_path)
                        and os.path.basename(routine_path).lower() != 'auto.csv'
                        and config.bot.command_book is not None)
        if has_file:
            try:
                config.routine.load(routine_path)
            except Exception:
                has_file = False
        # (the points of the map on screen are loaded when MapleAI starts, see Routine.load_saved_for_map)

    def set_routine(self, arr):
        self.routine_var.set(arr)

    def clear_routine_info(self):
        """
        Clears information in various GUI elements regarding the current routine.
        Does not clear Listboxes containing routine Components, as that is handled by Routine.
        """

        self.view.status.set_routine('')

        self.edit.minimap.redraw()
        self.edit.routine.commands.clear_contents()
        self.edit.routine.commands.update_display()
        self.edit.editor.reset()

    def _resize_window(self, e):
        """Every page shares one window size now, so a tab change only needs to refocus and relight."""

        nav = e.widget
        nav.nametowidget(nav.select()).focus()      # Focus the current Tab
        self.tabs.refresh()

    def start(self):
        """Starts the GUI as well as any scheduled functions."""

        self.root.after(300, self._tick_minimap)
        self.root.after(200, self._poll_requests)

        layout_thread = threading.Thread(target=self._save_layout)
        layout_thread.daemon = True
        layout_thread.start()

        self.root.mainloop()

    def _guard_capture(self):
        """MapleAI reads the minimap from the screen, so a MapleAI window dragged over the game's minimap would be
        read instead of it (its own panels have the same rounded corners). While this window overlaps the part of the
        screen where the minimap is looked for, Windows is asked to leave it out of screen captures (the game shows
        through, and the window looks the same to you). It is back in screenshots as soon as it is moved away."""
        if os.name != 'nt':
            return
        rect = getattr(getattr(config, 'capture', None), 'search_rect', None)
        if rect is None:
            return
        root = self.root
        left, top = root.winfo_rootx() - 12, root.winfo_rooty() - 40
        right, bottom = left + root.winfo_width() + 24, top + root.winfo_height() + 52
        overlap = left < rect[2] and right > rect[0] and top < rect[3] and bottom > rect[1]
        if overlap == getattr(self, '_hidden_from_capture', None):
            return
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetParent(root.winfo_id()) or root.winfo_id()
            ctypes.windll.user32.SetWindowDisplayAffinity(hwnd, 0x11 if overlap else 0)   # WDA_EXCLUDEFROMCAPTURE / none
            self._hidden_from_capture = overlap
        except Exception:
            self._hidden_from_capture = overlap

    def _tick_minimap(self):
        """Draws the minimap on the window's own thread (Tk is not meant to be driven from another one).
        It skips the work while another page is showing."""
        started = time.perf_counter()
        now = time.time()
        if now - getattr(self, '_guard_at', 0) >= 0.5:
            self._guard_at = now
            try:
                self._guard_capture()
            except Exception:
                pass
        try:
            if self.view.minimap.canvas.winfo_ismapped():
                self.view.minimap.display_minimap()
        except Exception:
            pass
        wait = int(1000 / GUI.DISPLAY_FRAME_RATE - (time.perf_counter() - started) * 1000)
        self.root.after(max(1, wait), self._tick_minimap)

    def _save_layout(self):
        """Periodically saves the current Layout object."""

        while True:
            if config.layout is not None and settings.record_layout:
                config.layout.save()
            time.sleep(5)


if __name__ == '__main__':
    gui = GUI()
    gui.start()
