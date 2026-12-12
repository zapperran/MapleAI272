"""Safety watch: reacts when another player's dot shows up on the minimap while MapleAI is running.

Each kind of dot has its own reaction (see SafetySettings):
    Strangers = red dots, Party = orange dots, Guild = pale blue dots.
The reactions, mildest first: Ignore, Only warn me, Pause until they leave, Stop MapleAI, Close the game.
Close the game ends the game's program straight away (the quit window would only get in the way) and then
tells you why, and suggests restarting and changing channel.
"""

import os
import time
import threading
from src.common import config, sounds
from src.common.interfaces import Configurable

REACTIONS = ('Ignore', 'Only warn me', 'Pause until they leave', 'Stop MapleAI', 'Close the game')
COLORS = (('Strangers', 'red'), ('Party', 'orange'), ('Guild', 'blue'))      # setting name, dot color
WHO = {                     # how a dot is described: one, many, dot color
    'Strangers': ('a stranger', 'strangers', 'red'),
    'Party': ('a party member', 'party members', 'orange'),
    'Guild': ('a guild member', 'guild members', 'blue'),
}


def describe(setting, count):
    one, many, color = WHO[setting]
    return f'{one} ({color} dot)' if count == 1 else f'{count} {many} ({color} dots)'

CHECK_EVERY = 0.1           # seconds between looks at the minimap
REACT_AFTER = 0.15          # a dot must be seen on two looks in a row (about 0.2 s): one stray frame does not count
RESUME_AFTER = 4.0          # seconds with no dots before a paused MapleAI carries on


class SafetySettings(Configurable):
    DEFAULT_CONFIG = {
        'Enabled': True,
        'Strangers': 'Close the game',
        'Party': 'Close the game',
        'Guild': 'Close the game',
        'Game name': 'Swordie Plus',        # the game's program or window name, used to close it
    }

    def get(self, key):
        value = self.config.get(key, self.DEFAULT_CONFIG[key])
        if key in ('Strangers', 'Party', 'Guild') and value not in REACTIONS:
            return self.DEFAULT_CONFIG[key]
        return value

    def set(self, key, value):
        if key in self.DEFAULT_CONFIG:
            self.config[key] = value


def rank(reaction):
    return REACTIONS.index(reaction) if reaction in REACTIONS else 0


#################################
#       Closing the game        #
#################################
def _exe_name(pid):
    """The program file name (lower case, like 'swordie plus.exe') of a process, or ''."""
    import ctypes
    kernel = ctypes.windll.kernel32
    handle = kernel.OpenProcess(0x1000, False, pid)         # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return ''
    try:
        buf = ctypes.create_unicode_buffer(1040)
        size = ctypes.c_ulong(1040)
        if kernel.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return os.path.basename(buf.value).lower()
        return ''
    finally:
        kernel.CloseHandle(handle)


def _alive(pid):
    import ctypes
    kernel = ctypes.windll.kernel32
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return False
    try:
        code = ctypes.c_ulong()
        return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259    # STILL_ACTIVE
    finally:
        kernel.CloseHandle(handle)


def find_game_windows(name):
    """Visible windows whose program or title contains NAME. Never MapleAI's own."""
    import win32gui
    import win32process
    want = name.strip().lower()
    if want.endswith('.exe'):
        want = want[:-4]
    found = []
    if not want:
        return found

    def visit(hwnd, _):
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd)
            if title:
                pid = win32process.GetWindowThreadProcessId(hwnd)[1]
                if pid != os.getpid() and (want in title.lower() or want in _exe_name(pid)):
                    found.append((hwnd, pid, title))
        return True

    win32gui.EnumWindows(visit, None)
    return found


def close_game(name):
    """Ends the game's program at once. Returns True if a game window was found and its program is gone."""
    import subprocess
    windows = find_game_windows(name)
    if not windows:
        return False
    pids = {pid for _, pid, _ in windows}
    for hwnd, pid, title in windows:
        print(f"[!] Safety: ending '{title}'")
    for pid in pids:
        subprocess.run(['taskkill', '/PID', str(pid), '/F'], capture_output=True)
    deadline = time.time() + 5
    while time.time() < deadline and any(_alive(p) for p in pids):
        time.sleep(0.2)
    return not any(_alive(p) for p in pids)


#################################
#         The watcher           #
#################################
class Safety:
    def __init__(self):
        self.settings = SafetySettings('safety')
        config.safety = self
        self.ready = False
        self.level = 0              # the strongest reaction already taken for the dots now on the map
        self.paused = False         # MapleAI was paused by this watch and will carry on by itself
        self.thread = threading.Thread(target=self._main)
        self.thread.daemon = True

    def start(self):
        print('\n[~] Started safety watch')
        self.thread.start()

    def look(self, minimap):
        """The strongest reaction asked for by the dots on MINIMAP, and what is behind it: (setting, count) pairs."""
        from src.modules.notifier import count_other_players
        worst, found = 0, []
        for setting, color in COLORS:
            reaction = self.settings.get(setting)
            if rank(reaction) == 0:
                continue
            n = count_other_players(minimap, config.player_pos, (color,))
            if n:
                r = rank(reaction)
                if r > worst:
                    worst, found = r, [(setting, n)]
                elif r == worst:
                    found.append((setting, n))
        return worst, found

    def _main(self):
        self.ready = True
        seen = clear = None
        while True:
            try:
                time.sleep(CHECK_EVERY)
                self.step(time.time())
            except Exception as e:
                print(f'\n[!] Safety watch: {e}')
                time.sleep(2)

    def step(self, now):
        """One look at the minimap. Split out of the loop so it can be tested."""
        state = self.__dict__.setdefault('_state', {'seen': None, 'clear': None})
        if not self.settings.get('Enabled'):
            self.level, self.paused = 0, False
            state['seen'] = state['clear'] = None
            return
        if self.paused and config.enabled:          # you pressed Start yourself: you are in charge again
            self.paused = False
        active = config.enabled or self.paused
        capture = getattr(config, 'capture', None)
        minimap = capture.minimap.get('minimap') if capture is not None and capture.minimap else None
        if not active or minimap is None:
            state['seen'] = None
            return
        worst, found = self.look(minimap)
        if worst:
            state['clear'] = None
            if state['seen'] is None:
                state['seen'] = now
            if now - state['seen'] >= REACT_AFTER and worst > self.level:
                self.level = worst
                self.react(worst, found)
        else:
            state['seen'] = None
            if self.level:
                if state['clear'] is None:
                    state['clear'] = now
                elif now - state['clear'] >= RESUME_AFTER:
                    self.level, state['clear'] = 0, None
                    if self.paused:
                        self.paused = False
                        if not config.enabled:
                            print('[~] Safety: the map is clear, carrying on')
                            from src.modules.listener import Listener
                            Listener.toggle_enabled()

    def react(self, level, found):
        from src.modules.listener import Listener
        who = ' and '.join(describe(setting, n) for setting, n in found)
        reaction = REACTIONS[level]
        if reaction == 'Only warn me':
            print(f'[!] Safety: {who} on the map')
            return
        if reaction == 'Pause until they leave':
            print(f'[!] Safety: {who} on the map, pausing until they leave')
            if config.enabled:
                Listener.toggle_enabled()
            self.paused = True
            return
        self.paused = False
        if config.enabled:
            Listener.toggle_enabled()
        if reaction == 'Stop MapleAI':
            print(f'[!] Safety: {who} on the map, MapleAI stopped')
            return
        name = self.settings.get('Game name')
        print(f'[!] Safety: {who} on the map, ending the game')
        closed = close_game(name)
        when = time.strftime('%I:%M %p').lstrip('0')
        if closed:
            sounds.play('game_closed', 0.8)         # assets/alerts/game_closed.wav, along with the message
            text = (f'MapleAI ended the game at {when}.\n\n'
                    f'Why: {who[0].upper() + who[1:]} appeared on the minimap while MapleAI was running, '
                    f'and Safety is set to close the game for that.\n\n'
                    'Next time: restart the game and change channel before you start MapleAI again, so you '
                    'do not land on the same map with them.')
        else:
            text = (f'MapleAI stopped at {when}, but could not end the game.\n\n'
                    f'Why: {who[0].upper() + who[1:]} appeared on the minimap while MapleAI was running.\n\n'
                    f"No game named '{name}' was found, or it would not close. Set the game's name in "
                    'Settings > Safety, or close it yourself. Then restart the game and change channel before '
                    'you start MapleAI again.')
        print('[!] Safety: ' + text.split('\n\n')[1])
        gui = getattr(config, 'gui', None)
        if gui is not None:
            gui.show_notice('MapleAI Safety', text)
