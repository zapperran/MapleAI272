"""One-off helper: cuts the class-neutral engine template (tools/engine_template.txt) out of thunder_breaker.py.

You do not need to run this. It is kept so the template can be re-cut if the Thunder Breaker engine changes.
Run from the project folder:  python tools/build_engine.py
"""
import re
import sys

import os
SRC = 'resources/command_books/thunder_breaker.py' if os.path.isfile('resources/command_books/thunder_breaker.py') else 'thunder_breaker.py'
OUT = 'tools/engine_template.txt'
lines = open(SRC, encoding='utf-8').read().split('\n')


def region(a, b):
    """Lines a..b (1-based, inclusive)."""
    return '\n'.join(lines[a - 1:b])


def find(prefix, start=1):
    for i in range(start - 1, len(lines)):
        if lines[i].startswith(prefix):
            return i + 1
    sys.exit(f'marker not found: {prefix!r}')


L_KNOBS = find('# --- Speed / "human" timing knobs')
L_PRESS = find('# Extra presses for skills')
L_CMDS = find('#########################', L_PRESS)        # the "Commands" banner
L_FLASH = find('# --- Flash jump')
L_RUNE = find('def _rune_interrupt')
L_STEP = find('def step(')
L_ROT = find('def skill_rotation_main_attack')
L_ADJ_COMMENT = find('# Adjust (the bot')
L_ADJ = find('class Adjust(Command)')
L_BUFF = find('class Buff(Command)')

parts = {
    'knobs': region(L_KNOBS, L_PRESS - 1),          # timing, presets, apply_speed, combat.json, ROAM/TURN/ROPE
    'cmds': region(L_CMDS, L_FLASH - 1),            # throttle, _cast, _chain
    'rune': region(L_RUNE, L_STEP - 1),             # rune helpers, attacker thread, walls, settle, walk, jump_off
    'rotation': region(L_ROT, L_ADJ - 1),           # skill_rotation_main_attack + nudge helpers
    'adjust': region(L_ADJ, L_BUFF - 1),
}

# ---- class-neutral log lines: print(f'[thunder_breaker] ...') -> _log(f'...')
for k, v in parts.items():
    v = re.sub(r"print\((f?)(['\"])\[thunder_breaker\] ", r"_log(\1\2", v)
    v = v.replace("n.split('.')[-1] == 'thunder_breaker'", "n.split('.')[-1] == SLUG")
    v = v.replace('thunder_breaker', '@@SLUG@@')
    parts[k] = v

# ---- class-neutral behaviour: stuck detection and wall learning only make sense when the chain moves the character
def swap(key, old, new, count=1):
    assert parts[key].count(old) == count, (key, old[:40], parts[key].count(old))
    parts[key] = parts[key].replace(old, new)


swap('knobs', 'Turns chaining Tidal Crash / Thunderbolt while the bot travels', 'Turns chaining the chain skills while the bot travels')
swap('rune', 'STUCK_AFTER = 2.0 ', 'STUCK_AFTER = 3.0 ')
swap('rune', "    idle_ok = (not config.enabled or getattr(config, 'tb_pause', 0) or getattr(config, 'attack_paused', False)\n               or _precise())",
             "    idle_ok = (not config.enabled or getattr(config, 'tb_pause', 0) or getattr(config, 'attack_paused', False)\n               or _precise() or not ATTACK_CHAIN)")
swap('rune', "Tidal Crash always dashes, so if the character is chaining towards an\n    outer edge and does not move at all, it is pushing against the map's wall.",
             "Only for classes whose chain skill dashes (LEARN_WALLS): if the character is\n    chaining towards an outer edge and does not move at all, it is pushing against the map's wall.")
swap('rune', "(and dashing with Tidal Crash) all the time", "(and dashing, for classes whose chain skill dashes) all the time")
swap('rune', "            _learn_walls()\n", "            if LEARN_WALLS:\n                _learn_walls()\n")
parts['rune'] = "LEARN_WALLS = @@LEARN@@          # learn the map's walls by bumping into them (only for chain skills that dash)\n\n\n" + parts['rune']

# ---- Adjust: the rope lift part uses the class-neutral helpers
adj = parts['adjust']
old = """                    y_before = config.player_pos[1]
                    press(Key.ROPE_LIFT, 1)
                    _settle(0.5, ROPE_WAIT[1])
                    if y_before - config.player_pos[1] < 0.02:
                        _flash_jump(up=True)          # backup for the rope
                        _settle(0.4, FLASH_UP_WAIT[1])"""
new = """                    y_before = config.player_pos[1]
                    _lift()                           # Rope Lift if the class has it, else a flash jump / teleport up
                    _settle(0.5, ROPE_WAIT[1] if _has('ROPE_LIFT') else FLASH_UP_WAIT[1])
                    if y_before - config.player_pos[1] < 0.02:
                        _boost(up=True)               # backup
                        _settle(0.4, FLASH_UP_WAIT[1])"""
assert old in adj, 'Adjust rope block not found'
parts['adjust'] = adj.replace(old, new)

# ---- rotation: warn once if the class has no chain key yet
rot = parts['rotation']
old = """    _announce('skill_rotation_main_attack()')"""
new = """    _announce('skill_rotation_main_attack()')
    if not ATTACK_CHAIN:
        _once('no_chain', 'no chain skill has a key yet - open Settings > Skills and set the keys of your '
                          'attack skills (MapleAI only moves until you do)')"""
assert old in rot
parts['rotation'] = rot.replace(old, new)

MOVEMENT = r'''# --- Mobility. Flash jump: the jump key pressed twice in quick succession. Teleport (the mage classes): the
# Teleport key. While travelling either one covers a lot of ground; held with Up they also lift the character,
# which is the way up for classes without a rope skill.
MOVE_MODE = '@@MODE@@'        # 'flash' or 'teleport': which of the two this class uses to travel
FLASH_GAP = (0.06, 0.11)      # pause between the two jump presses (min, max)
FLASH_CHANCE = 0.4            # how often a travel step adds a flash jump (no rune)
FLASH_MIN_DIST = 0.10         # only boost when the target is at least this far away (minimap fraction)
RUNE_WALK_DIST = 0.16         # with a rune up, closer than this to it the character only walks (no boosts)
FLASH_UP_WAIT = (0.5, 0.9)    # how long to wait for a boost upwards to finish
TELEPORT_GAP = (0.28, 0.50)   # shortest pause between two teleports (min, max), picked at random each time
TELEPORT_CHANCE = 0.85        # teleport classes spam it while travelling


def _has(name):
    """True if the skill/key NAME has a key bound (empty = not set or switched off in Settings > Skills)."""
    return bool(getattr(Key, name, ''))


def _flash_jump(up=False):
    """Presses the jump key twice in quick succession (a flash jump). With UP, the Up key is held as well, which
    jumps high into the air. The left/right key is not touched: whoever is moving the character already holds it."""
    if up:
        key_down('up')
        time.sleep(random.uniform(0.03, 0.06))
    try:
        _throttle()
        press(Key.JUMP, 1, down_time=_hold(), up_time=random.uniform(*FLASH_GAP))
        _throttle(wait=False)       # the second press has to follow right away, or it is no flash jump
        press(Key.JUMP, 1, down_time=_hold(), up_time=0.03)
    finally:
        if up:
            key_up('up')


_last_teleport = [0.0]


def _teleport(direction=None):
    """Presses Teleport. DIRECTION 'up' or 'down' holds that key for the press; None keeps whatever left/right key
    the bot is already holding. Returns False if Teleport has no key."""
    if not _has('TELEPORT'):
        return False
    pause = _last_teleport[0] + random.uniform(*TELEPORT_GAP) - time.time()
    if pause > 0:
        time.sleep(pause)
    held = direction in ('up', 'down')
    if held:
        key_down(direction)
        time.sleep(random.uniform(0.03, 0.06))
    try:
        _throttle()
        press(Key.TELEPORT, 1, down_time=_hold(), up_time=_gap())
    finally:
        if held:
            key_up(direction)
    _last_teleport[0] = time.time()
    return True


def _boost(up=False):
    """The class's travel burst: Teleport for the teleport classes (once it has a key), otherwise a flash jump."""
    if MOVE_MODE == 'teleport' and _has('TELEPORT'):
        _teleport('up' if up else None)
    else:
        _flash_jump(up=up)


def _boost_chance():
    return TELEPORT_CHANCE if MOVE_MODE == 'teleport' and _has('TELEPORT') else FLASH_CHANCE


def _lift():
    """One try at going up: Rope Lift if the class has that skill, otherwise a flash jump / teleport with Up held."""
    if _has('ROPE_LIFT'):
        press(Key.ROPE_LIFT, 1)
    else:
        _boost(up=True)


_told = set()


def _once(what, message):
    """Prints MESSAGE the first time WHAT happens."""
    if what not in _told:
        _told.add(what)
        _log(message)

'''

STEP = r'''def step(direction, target):
    """
    Performs one movement step in the given DIRECTION towards TARGET.
    Left / right: the chain skills (they usually move AND damage) with the direction key already held by
    the bot, plus a flash jump or teleport when the target is far. Up: line up under the target, then Rope Lift
    (or a flash jump / teleport with Up held for classes without one). Down: drop through the platform and
    wait until the character has landed.
    """
    _announce('step()')
    if DEBUG:
        _log(f't+{time.time() - _T0:6.2f}s step {direction:5} '
             f'player=({config.player_pos[0]:.3f}, {config.player_pos[1]:.3f}) '
             f'target=({target[0]:.3f}, {target[1]:.3f})')
    if direction == 'up':
        rope = _has('ROPE_LIFT')
        wait_max = ROPE_WAIT[1] if rope else FLASH_UP_WAIT[1]
        if _precise():
            with _NoAttack():
                if abs(target[0] - config.player_pos[0]) > ROPE_ALIGN_TOL:
                    _walk_to_x(target[0])
                y_before = config.player_pos[1]
                _lift()
                _settle(0.5, wait_max)
                if y_before - config.player_pos[1] < 0.02:
                    # Nothing happened: with a rope skill try a boost upwards, then jump off sideways
                    # (most likely the character is hanging on a ladder or rope)
                    if rope:
                        _boost(up=True)
                        _settle(0.4, FLASH_UP_WAIT[1])
                    if y_before - config.player_pos[1] < 0.02:
                        _jump_off(target[0])
            return
        # No rune: go up, then straight back to chaining. Only if it keeps doing nothing, jump off.
        y_before = config.player_pos[1]
        with _NoAttack():
            _lift()
            time.sleep(0.25)
        time.sleep(0.4)
        if y_before - config.player_pos[1] < 0.02:
            _rope_fails[0] += 1
            if _rope_fails[0] == 1 and rope:
                with _NoAttack():
                    _boost(up=True)
                    time.sleep(random.uniform(*FLASH_UP_WAIT))
                if y_before - config.player_pos[1] >= 0.02:
                    _rope_fails[0] = 0
            elif _rope_fails[0] >= 2:
                _jump_off(target[0])
                _rope_fails[0] = 0
        else:
            _rope_fails[0] = 0
        return
    if direction == 'down':
        with _NoAttack():
            press(Key.JUMP, 1, down_time=0.08, up_time=0.05)
            if _precise():
                _settle(0.15, 1.2)
        if not _precise():
            time.sleep(0.15)
        return
    _face(direction)
    far = abs(target[0] - config.player_pos[0]) >= (RUNE_WALK_DIST if _precise() else FLASH_MIN_DIST)
    # Far from the target, a flash jump / teleport first covers more ground (always while rushing to a rune;
    # near the rune the bot slows down and lines up, so no boosts there)
    if far and (_precise() or random.random() < _boost_chance()):
        _boost()
    if _precise() or not CHAIN_WHILE_MOVING:
        time.sleep(0.15)        # a rune is up, or chaining while moving is off: just walk (the direction key is held)
    elif _attack_active():
        time.sleep(0.15)        # the background attacker is already chaining
    elif MOVE_CHAIN:
        _chain(MOVE_CHAIN)
    else:
        time.sleep(0.15)


'''

TAIL = r'''class Buff(Command):
    """Intentionally empty: no buffs are used. Kept because the bot expects a Buff command."""

    def __init__(self):
        super().__init__(locals())

    def main(self):
        pass


class FlashJump(Command):
    """Flash jumps (or teleports, for the teleport classes) in the given direction, then chains the chain skills.
    For up: Rope Lift if the class has it, otherwise a flash jump / teleport straight up."""

    def __init__(self, direction):
        super().__init__(locals())
        self.direction = settings.validate_arrows(direction)

    def main(self):
        if self.direction == 'up':
            y_before = config.player_pos[1]
            _lift()
            time.sleep(ROPE_WAIT[0] if _has('ROPE_LIFT') else random.uniform(*FLASH_UP_WAIT))
            if _has('ROPE_LIFT') and y_before - config.player_pos[1] < 0.02:
                _boost(up=True)
                time.sleep(random.uniform(*FLASH_UP_WAIT))
            return
        key_down(self.direction)
        time.sleep(0.05)
        _boost()
        _chain(MOVE_CHAIN)
        key_up(self.direction)


Teleport = FlashJump         # routines can use either name


# ---- One command per skill, built from the skill list (Settings > Skills), so routines can call them by name
def _command_name(skill_name):
    return ''.join(w[:1].upper() + w[1:] for w in re.split(r'[^A-Za-z0-9]+', skill_name) if w)


def _make_skill_command(sid, name, chain):
    if chain:
        def __init__(self, direction, attacks=2, repetitions=1):
            Command.__init__(self, {'__class__': None, 'self': self, 'direction': direction,
                                    'attacks': attacks, 'repetitions': repetitions})
            self.direction = settings.validate_horizontal_arrows(direction)
            self.attacks = int(attacks)
            self.repetitions = int(repetitions)

        def main(self):
            time.sleep(0.05)
            key_down(self.direction)
            time.sleep(0.05)
            for _ in range(self.repetitions):
                press(getattr(Key, sid), self.attacks, down_time=_hold(), up_time=_gap())
            key_up(self.direction)
            time.sleep(0.08)
        members = {'__init__': __init__, 'main': main}
    else:
        def main(self):
            press(getattr(Key, sid), 3)
        members = {'main': main}
    members['__doc__'] = f'Uses {name}.'
    return type(_command_name(name), (Command,), members)


def _pause_attacks_during(cls):
    """Makes the command CLS pause the background attack chain while it casts."""
    original = cls.main

    def main(self, *args, **kwargs):
        if _precise():
            return              # a rune is being claimed: no skills until it is solved
        with _NoAttack():
            return original(self, *args, **kwargs)
    cls.main = main


for _s in DEFAULT_SKILLS:
    if _s['role'] == 'Movement':
        continue
    _n = _command_name(_s['name'])
    if not _n or _n in globals():
        continue
    _c = _make_skill_command(_s['id'], _s['name'], _s['role'] == 'Chain')
    if _s['role'] != 'Chain':
        _pause_attacks_during(_c)
    globals()[_n] = _c
'''

template = '\n'.join([
    '@@HEADER@@', '',
    parts['knobs'], '',
    '@@PRESS_COUNTS@@', '', '',
    parts['cmds'], '',
    MOVEMENT,
    parts['rune'],
    STEP + parts['rotation'],
    parts['adjust'],
    TAIL,
])
open(OUT, 'w', encoding='utf-8').write(template)
print(f'wrote {OUT}: {template.count(chr(10))} lines')
