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
        self.root.minsize(width, height)
        self._compact = False
        self._full_size = (width, height)      # the size to come back to when compact mode is switched off
        self._full_min = (width, height)
        self.root.resizable(True, True)       # lets the maximize button work (the layout stretches to fit)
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
        self.navigation.pack(expand=True, fill='both')
        self.navigation.bind('<<NotebookTabChanged>>', self._resize_window)
        self.root.focus()
        if prefs.get('compact', False):
            self.set_compact(True, save=False)       # start small, so the window only ever appears once

        # Build every page now, while the window is still invisible, then show it (once)
        self._prewarm()
        # Restore previous session after a short delay (so window is shown)
        self.root.after(150, self._restore_session)

    def _toggle_compact(self):
        self.set_compact(not self._compact)

    def set_compact(self, on, save=True):
        """Compact mode: a small window with just the essentials of each page (the View page shows the
        minimap and the activity log, Edit the minimap and the position, Settings the controls and the
        frequent skill). Switching it off brings the window back to the size it had."""
        on = bool(on)
        if on == self._compact:
            return
        root = self.root
        if on:
            if root.winfo_ismapped() and root.winfo_width() > 200:
                self._full_size = (root.winfo_width(), root.winfo_height())     # also remembers a resized window
            need = self.tabs.winfo_reqwidth() + 44        # the button strip must fit
            w = min(max(GUI.COMPACT_SIZE[0], need), root.winfo_screenwidth() - 20)
            h = min(GUI.COMPACT_SIZE[1], root.winfo_screenheight() - 80)
            root.minsize(w, h)
            size = (w, h)
        else:
            root.minsize(*self._full_min)
            size = (max(self._full_size[0], self._full_min[0]), max(self._full_size[1], self._full_min[1]))
        self._compact = on
        for page in (self.view, self.edit, self.settings):
            try:
                page.set_compact(on)
            except Exception as e:
                print(f'[!] Compact mode: {e}')
        root.geometry(f'{size[0]}x{size[1]}')
        self.tabs.set_toggle(on)
        if save:
            prefs.set('compact', on)

    def _prewarm(self):
        """Visits every page once while the window is invisible, so the panel images are already built
        and switching tabs later is instant. Ends by making the window visible."""
        try:
            for tab in self.navigation.tabs():
                self.navigation.select(tab)
                self.root.update()
            self.navigation.select(self.navigation.tabs()[0])
            self.root.update()
        except Exception:
            pass
        finally:
            try:
                self.root.attributes('-alpha', 1.0)
            except Exception:
                pass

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
        minimap_path = data.get('minimap', '')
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
        if minimap_path and os.path.isfile(minimap_path):
            config.selected_minimap_path = minimap_path
            config.gui.view.status.set_minimap(os.path.basename(minimap_path))
        if not has_file:
            config.routine.switch_map()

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

        layout_thread = threading.Thread(target=self._save_layout)
        layout_thread.daemon = True
        layout_thread.start()

        self.root.mainloop()

    def _tick_minimap(self):
        """Draws the minimap on the window's own thread (Tk is not meant to be driven from another one).
        It skips the work while another page is showing."""
        started = time.perf_counter()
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
