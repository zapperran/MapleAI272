"""The central program that ties all the modules together."""

import sys
import time
import traceback
from src.gui import console
console.install()          # keep a copy of everything printed: in the window's activity log and in mapleai.log


def _show_fatal(text):
    """With no console window, a crash at start-up would just vanish, so say what happened."""
    print(text)
    try:
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror('MapleAI could not start',
                             text[-1400:] + '\n\nThe full text is saved in mapleai.log')
        root.destroy()
    except Exception:
        pass


def main():
    from src.modules.bot import Bot
    from src.modules.capture import Capture
    from src.modules.notifier import Notifier
    from src.modules.listener import Listener
    from src.modules.gui import GUI

    bot = Bot()
    capture = Capture()
    notifier = Notifier()
    listener = Listener()

    bot.start()
    while not bot.ready:
        time.sleep(0.01)

    capture.start()
    while not capture.ready:
        time.sleep(0.01)

    notifier.start()
    while not notifier.ready:
        time.sleep(0.01)

    listener.start()
    while not listener.ready:
        time.sleep(0.01)

    print('\n[~] Successfully initialized MapleAI')

    gui = GUI()
    gui.start()


if __name__ == '__main__':
    try:
        main()
    except SystemExit:
        raise
    except BaseException:
        _show_fatal(traceback.format_exc())
        sys.exit(1)
