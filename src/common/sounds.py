"""Short sound effects (assets/alerts/<name>.wav): the start and stop sounds. They play on their own
mixer channel without waiting, so they never hold the bot up or cut off the rune alert."""

import os

_ALERTS = os.path.join('assets', 'alerts')
_loaded = {}


def play(name, volume=0.7):
    """Plays assets/alerts/NAME.wav in the background. Returns False if it could not (no file, no sound
    device), so the caller can fall back to a beep."""
    try:
        import pygame
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        sound = _loaded.get(name)
        if sound is None:
            sound = pygame.mixer.Sound(os.path.join(_ALERTS, name + '.wav'))
            _loaded[name] = sound
        sound.set_volume(volume)
        sound.play()
        return True
    except Exception as e:
        print(f"[!] Could not play the '{name}' sound: {e}")
        return False
