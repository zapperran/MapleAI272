"""User friendly GUI to interact with MapleAI."""

import os
import time
import threading
import tkinter as tk
from tkinter import ttk
from src.common import config, settings, session
from src.gui import Menu, View, Edit, Settings, theme


class GUI:
    # Lower rate (10) reduces Tkinter canvas/itemconfig image leak over long runs (was 30)
    DISPLAY_FRAME_RATE = 10
    RESOLUTIONS = {
        'DEFAULT': '1400x880',     # one size for every page, so the window never jumps between tabs
    }

    def __init__(self):
        config.gui = self

        self.root = tk.Tk()
        self.root.title('MapleAI')
        icon = tk.PhotoImage(file='assets/icon.png')
        self.root.iconphoto(False, icon)
        self.root.geometry(GUI.RESOLUTIONS['DEFAULT'])
        self.root.resizable(False, False)
        theme.apply_theme(self.root)
        self.root.configure(bg=theme.BG)

        # Initialize GUI variables
        self.routine_var = tk.StringVar()

        # Build the GUI. The File / Update menus open from glass buttons (no white Windows menu bar).
        self.menu = Menu(self.root)

        top = tk.Frame(self.root, bg=theme.BG)
        top.pack(side=tk.TOP, fill=tk.X, padx=14, pady=(8, 0))
        self.navigation = ttk.Notebook(self.root)
        self.tabs = theme.PillTabs(top, self.navigation, extras=[
            ('File', lambda b: self._open_menu(b, self.menu.file)),
            ('Update', lambda b: self._open_menu(b, self.menu.update)),
        ])
        self.tabs.pack(side=tk.LEFT)

        self.view = View(self.navigation)
        self.edit = Edit(self.navigation)
        self.settings = Settings(self.navigation)

        self.tabs.build()
        self.navigation.pack(expand=True, fill='both')
        self.navigation.bind('<<NotebookTabChanged>>', self._resize_window)
        self.root.focus()

        # Restore previous session after a short delay (so window is shown)
        self.root.after(100, self._restore_session)
        self.root.after(400, self._prewarm)

    def _prewarm(self):
        """Visits every page once while the window is invisible, so the panel images are already built
        and switching tabs later is instant."""
        try:
            self.root.attributes('-alpha', 0.0)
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
        if routine_path and os.path.isfile(routine_path) and config.bot.command_book is not None:
            try:
                config.routine.load(routine_path)
            except Exception:
                pass
        if minimap_path and os.path.isfile(minimap_path):
            config.selected_minimap_path = minimap_path
            config.gui.view.status.set_minimap(os.path.basename(minimap_path))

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
        """Callback to resize entire Tkinter window every time a new Page is selected."""

        nav = e.widget
        curr_id = nav.select()
        nav.nametowidget(curr_id).focus()      # Focus the current Tab
        page = nav.tab(curr_id, 'text')
        self.tabs.refresh()
        if self.root.state() != 'zoomed':
            if page in GUI.RESOLUTIONS:
                self.root.geometry(GUI.RESOLUTIONS[page])
            else:
                self.root.geometry(GUI.RESOLUTIONS['DEFAULT'])

    def start(self):
        """Starts the GUI as well as any scheduled functions."""

        display_thread = threading.Thread(target=self._display_minimap)
        display_thread.daemon = True
        display_thread.start()

        layout_thread = threading.Thread(target=self._save_layout)
        layout_thread.daemon = True
        layout_thread.start()

        self.root.mainloop()

    def _display_minimap(self):
        delay = 1 / GUI.DISPLAY_FRAME_RATE
        while True:
            self.view.minimap.display_minimap()
            time.sleep(delay)

    def _save_layout(self):
        """Periodically saves the current Layout object."""

        while True:
            if config.layout is not None and settings.record_layout:
                config.layout.save()
            time.sleep(5)


if __name__ == '__main__':
    gui = GUI()
    gui.start()
