"""The MapleAI look: pure black with deep-red ruby-crystal glass.

Everything visual lives here so colors and fonts can be changed in one place. Rounded glass shapes are
drawn with Pillow at 2x size and scaled down, which keeps the edges smooth. Only things that DO something
are drawn as buttons (see CrystalButton); labels and status lights are flat.
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, font as tkfont
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageTk

# ---- palette -------------------------------------------------------------------------------------
# Every color in the window comes from the active theme (see THEMES below and apply_palette()).
# The values here are placeholders; apply_palette() fills them in when this file is loaded.
BG = CARD = INSET = BORDER = RIM = RUBY = RUBY_LIGHT = RUBY_DARK = TEXT = MUTED = '#000000'
WINE = TEXT               # (old name, kept so older code still works)
GREEN = '#2EAD6B'
GREEN_LIGHT = '#6EDDA0'
GREEN_DARK = '#1B7F4E'
AMBER = '#F0A020'
LOG_BG = LOG_FG = '#000000'
SURFACE = SURFACE_HI = SCROLL = FIELD = DEEP = MENU_BG = '#000000'      # raised / sunken extras
TIP_BG = TIP_HOVER = TIP_FG = TIP_BODY = '#000000'
ON_ACCENT = '#FFFFFF'     # text on a selected / accent-colored item
BTN_LABEL = '#FFFFFF'     # text on the headings
TITLE_SHADOW = '#000000'
LOG_WARN = LOG_GOOD = LOG_INFO = LOG_DIM = '#FFFFFF'
HIGHLIGHT = '#E0584C'     # what hover highlights lean toward
GLINT = '#E2544A'         # the color the glass reflections lean toward
GLOW = '#8C0816'          # the soft glow under bright buttons
FRAME = '#000000'         # the border Windows draws around the window
RAINBOW_RIM = False       # themes with a 'neon' list give every panel its own color (rim and title bubble)
NEON = []                 # those colors
TITLE_REDS = [('#000000',) * 3 for _ in range(5)]      # title bubbles: (top, bottom, rim) per panel
FONT = 'Trebuchet MS'     # the one font for all text (Tk falls back to a default if it is missing)
MONO = FONT               # the activity log uses it too
WEIGHT = 'bold'           # weight of ordinary text ('normal' for thinner text)

S = 2                     # supersampling for the glass images

# title bubbles: each panel gets its own shade of the theme's accent
TITLE_BY_NAME = {'Minimap': 0, 'Setup': 1, 'Live': 2, 'Attack speed': 3, 'Activity log': 4,
                 'Controls': 0, 'Keybindings': 1, 'Pets': 3, 'Item Buffs': 2}


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HEADING_FONT_FILE = os.path.join(ROOT, 'assets', 'fonts', 'BubblegumSans-Regular.ttf')
_pil_fonts = {}


def _heading_font(px):
    if px not in _pil_fonts:
        try:
            _pil_fonts[px] = ImageFont.truetype(HEADING_FONT_FILE, px)
        except Exception:                       # font file missing: callers fall back to the normal font
            _pil_fonts[px] = None
    return _pil_fonts[px]


def heading_image(text, size, fill, shadow=None):
    """TEXT drawn in Bubblegum Sans as a Tk image (None if the font file is not there).

    The letters are drawn with PIL, not Tk, so the font needs no installing and looks the same everywhere."""
    key = ('h', text, size, fill, shadow)
    if key in _images:
        return _images[key]
    ss = 4
    font = _heading_font(size * ss)
    if font is None:
        return None
    left, top, right, bottom = font.getbbox(text)
    pad = 2 * ss
    w, h = right - left + 2 * pad, bottom - top + 2 * pad
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    if shadow:
        draw.text((pad - left + ss, pad - top + ss), text, font=font, fill=_rgb(shadow) + (255,))
    draw.text((pad - left, pad - top), text, font=font, fill=_rgb(fill) + (255,))
    photo = ImageTk.PhotoImage(img.resize((max(1, w // ss), max(1, h // ss)), Image.LANCZOS))
    _images[key] = photo
    return photo


def _rgb(hex_color):
    h = {'white': 'ffffff', 'black': '000000'}.get(hex_color, hex_color).lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _hex(rgb):
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(v))) for v in rgb)


def mix(a, b, t):
    """Blend color A towards color B by T (0..1)."""
    ra, rb = _rgb(a), _rgb(b)
    return _hex([ra[i] + (rb[i] - ra[i]) * t for i in range(3)])


def lighten(c, t=0.2):
    return mix(c, HIGHLIGHT, t)       # towards the theme's highlight color


def darken(c, t=0.2):
    return mix(c, '#000000', t)


# ---- glass images --------------------------------------------------------------------------------
_images = {}


def _edge(v, width):
    return np.clip(v / width, 0, 1)


def _ramp(n, lo=0.10, hi=0.90):
    x = np.linspace(0, 1, n)
    return np.clip(np.minimum((x - lo) / 0.18, (hi - x) / 0.18), 0, 1)


def crystal_array(w, h, r, top, bottom, rim, sheen=1.0, smoked=False, header=None):
    """RGBA array of a rounded glass shape (w, h in real pixels, already multiplied by S).

    A diagonal color depth, hard-edged reflection streaks, a thin bright rim and glints along the
    middle of the top and bottom edges. With HEADER (pixels) the reflection stays in the top strip, so
    ordinary widgets placed lower in a panel always sit on one flat color."""
    mask = Image.new('L', (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=255)
    m = np.asarray(mask, dtype=np.float32)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    t, b = np.array(_rgb(top), np.float32), np.array(_rgb(bottom), np.float32)
    if header is None:
        diag = np.clip((xx * w * 0.55 + yy * h * 1.15) / (w * 0.55 + h * 1.15), 0, 1)
        body = t[None, None, :] * (1 - diag[..., None]) + b[None, None, :] * diag[..., None]
        body = body * (1.0 - 0.22 * (yy ** 3))[..., None]
    else:                                         # panel: one flat body color, a lighter strip at the top
        fade = np.clip(1 - (yy * h) / header, 0, 1)
        body = b[None, None, :] * (1 - fade[..., None]) + t[None, None, :] * fade[..., None]
        body = np.broadcast_to(body, (h, w, 3)).copy()
    dist = xx * w * 0.62 + yy * h * 1.0
    k = 0.30 * w + 0.55 * h
    facet = _edge(k - dist, 1.4 * S) * 0.16
    k2 = 0.40 * w + 0.55 * h
    streak = _edge(dist - k2, 1.4 * S) * _edge(k2 + 0.07 * w + 3 * S - dist, 1.4 * S) * 0.20
    k3 = 0.50 * w + 0.55 * h
    streak2 = _edge(dist - k3, 1.4 * S) * _edge(k3 + 0.02 * w + 1.2 * S - dist, 1.4 * S) * 0.16
    sh = (facet + streak + streak2) * sheen * (1 - 0.5 * yy)
    if smoked:
        sh = sh * 0.55
    if header is not None:
        sh = sh * 0                               # panels are plain: no reflection stripes
    glint_c = np.array(_rgb(GLINT), np.float32)                 # leans toward the theme's own color
    body = body + (glint_c - body) * np.clip(sh, 0, 1)[..., None]
    rim_c = np.array(_rgb(lighten(rim, 0.2)), np.float32)
    rim_l = np.array(_rgb(lighten(rim, 0.8)), np.float32)
    ring_img = Image.new('L', (w, h), 0)
    ImageDraw.Draw(ring_img).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, outline=255,
                                               width=max(2, int(1.2 * S)))
    ring = np.asarray(ring_img, np.float32) / 255.0
    ramp = _ramp(w)[None, :]
    glint = np.clip(np.exp(-(yy * h / (1.8 * S)) ** 2) * ramp
                    + np.exp(-((1 - yy) * h / (1.8 * S)) ** 2) * ramp * 0.85, 0, 1)
    rimcol = rim_c[None, None, :] * (1 - glint[..., None]) + rim_l[None, None, :] * glint[..., None]
    out = body * (1 - ring[..., None]) + rimcol * ring[..., None]
    return np.dstack([np.clip(out, 0, 255), m]).astype(np.uint8)


def crystal_image(w, h, top, bottom, rim, radius=None, sheen=1.0, smoked=False, shadow=True, glow=None,
                  header=None):
    """A Tk image of a glass shape, W x H in screen pixels (with room for a soft shadow below it)."""
    key = ('c', w, h, top, bottom, rim, radius, sheen, smoked, shadow, glow, header)
    if key in _images:
        return _images[key]
    pad = 3 if shadow else 0                      # extra rows at the bottom for the shadow
    W, H = w * S, h * S
    r = int((h / 2 if radius is None else radius) * S)
    body = Image.fromarray(crystal_array(W, H - pad * S, r, top, bottom, rim, sheen, smoked,
                                         None if header is None else header * S), 'RGBA')
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if shadow:
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        col = glow if glow else (0, 0, 0, 120)
        ImageDraw.Draw(sh).rounded_rectangle((S, int(1.5 * S), W - S - 1, H - 1), radius=r, fill=col)
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(1.6 * S)))
    canvas.alpha_composite(body, (0, 0))
    photo = ImageTk.PhotoImage(canvas.resize((w, h), Image.LANCZOS))
    _images[key] = photo
    return photo


_PANEL_CACHE_MAX = 40


def panel_image(w, h, radius=20, header=46, tint=None):
    """The smoked-glass panel (flat body, darker header strip, rim). About 5x cheaper than crystal_array."""
    key = ('p', w, h, radius, header, tint, CARD if tint else None)
    if key in _images:
        return _images[key]
    if len([k for k in _images if k[0] == 'p']) >= _PANEL_CACHE_MAX:      # keep the cache bounded
        for k in [k for k in _images if k[0] == 'p'][:10]:
            del _images[k]
    W, H = w * S, h * S
    body = Image.new('RGBA', (W, H), _rgb(CARD) + (255,))
    top, bot = np.array(_rgb(mix(CARD, tint or RUBY, 0.14 if tint else 0.06)), np.float32), np.array(_rgb(CARD), np.float32)
    n = min(header * S, H)
    f = np.linspace(1, 0, n, dtype=np.float32)[:, None, None]
    column = np.ascontiguousarray((bot * (1 - f) + top * f).astype(np.uint8))        # one pixel wide ...
    body.paste(Image.fromarray(column, 'RGB').resize((W, n), Image.NEAREST), (0, 0))  # ... stretched across
    mask = Image.new('L', (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W - 1, H - 1), radius=radius * S, fill=255)
    ring = Image.new('L', (W, H), 0)
    ImageDraw.Draw(ring).rounded_rectangle((0, 0, W - 1, H - 1), radius=radius * S, outline=255,
                                           width=max(2, int(1.2 * S)))
    body.paste(_rgb(tint if tint else lighten(RIM, 0.2)) + (255,), (0, 0, W, H), ring)
    # a soft glint along the middle of the top and bottom edges, like the glass buttons. Only the two thin
    # bands that hold it are worked out (the rest of the panel is flat).
    band = min(8 * S, H)
    prof = np.exp(-(np.arange(band, dtype=np.float32) / (1.8 * S)) ** 2)[:, None] * _ramp(W)[None, :]
    from PIL import ImageChops
    glint_color = _rgb(lighten(tint or RIM, 0.7 if tint else 0.8)) + (255,)
    for strength, y0 in ((prof, 0), (prof[::-1] * 0.85, H - band)):
        glint = Image.fromarray((np.clip(strength, 0, 1) * 255).astype(np.uint8), 'L')
        body.paste(glint_color, (0, y0, W, y0 + band), ImageChops.multiply(glint, ring.crop((0, y0, W, y0 + band))))
    body.putalpha(mask)
    photo = ImageTk.PhotoImage(body.reduce(S))          # an exact S-fold shrink: a box filter is the right one
    _images[key] = photo
    return photo


def rounded_image(w, h, fill, outline=None, radius=None, width=1):
    """A flat rounded rectangle (sunken boxes)."""
    key = ('r', w, h, fill, outline, radius, width)
    if key in _images:
        return _images[key]
    r = int((h / 2 if radius is None else radius) * S)
    big = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    ImageDraw.Draw(big).rounded_rectangle((0, 0, w * S - 1, h * S - 1), radius=r, fill=_rgb(fill) + (255,),
                                          outline=None if outline is None else _rgb(outline) + (255,),
                                          width=int(width * S))
    photo = ImageTk.PhotoImage(big.resize((w, h), Image.LANCZOS))
    _images[key] = photo
    return photo


def bg_of(widget):
    """The background color of any widget (tk or ttk), falling back to the window color."""
    try:
        return widget.cget('background')
    except Exception:
        pass
    try:
        style = ttk.Style(widget)
        name = widget.cget('style') or widget.winfo_class()
        found = style.lookup(name, 'background')
        if found:
            return found
    except Exception:
        pass
    return BG


_fonts = {}


_MINOR = {'a', 'an', 'and', 'at', 'for', 'of', 'on', 'the', 'to', 'with'}


def title_case(text):
    """'Activity log' -> 'Activity Log'. Words that already have capitals, digits or symbols are left alone."""
    out = []
    for i, word in enumerate(str(text).split(' ')):
        if not word or not word[0].isalpha() or any(c.isupper() or c.isdigit() for c in word):
            out.append(word)
        elif i and word in _MINOR:
            out.append(word)
        else:
            out.append(word[0].upper() + word[1:])
    return ' '.join(out)


def friendly_name(filename):
    """'thunder_breaker.py' -> 'Thunder Breaker', 'Map_Nostalgic_Drive-in_Theater_1.png' -> 'Nostalgic Drive In Theater 1'."""
    import os, re
    stem = os.path.splitext(os.path.basename(str(filename)))[0]
    stem = re.sub(r'^Map_', '', stem)
    auto = stem.lower().endswith('_auto')           # generated class books that sit next to a community book
    if auto:
        stem = stem[:-5]
    name = title_case(re.sub(r'[\s_\-]+', ' ', stem).strip().lower() if stem.islower() else
                      re.sub(r'[\s_\-]+', ' ', stem).strip())
    return name + ' (Auto)' if auto else name


def bold_font(size=10):
    if size not in _fonts:
        _fonts[size] = tkfont.Font(family=FONT, size=size, weight='bold')
    return _fonts[size]


_icon_cache = {}


def speed_icon(kind, color, px):
    """A small silhouette (turtle, dog or rabbit, all facing right) for the attack speed buttons."""
    key = (kind, color, px)
    img = _icon_cache.get(key)
    if img is not None:
        return img
    N = 256                                   # drawn on a 64-unit grid at 4x, then scaled down smoothly
    k = N / 64
    im = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = _rgb(color) + (255,)
    clear = (0, 0, 0, 0)

    def E(x0, y0, x1, y1, fill=c):
        d.ellipse([x0 * k, y0 * k, x1 * k, y1 * k], fill=fill)

    def R(x0, y0, x1, y1, r=2, fill=c):
        d.rounded_rectangle([x0 * k, y0 * k, x1 * k, y1 * k], radius=r * k, fill=fill)

    def P(*pts, fill=c):
        d.polygon([(x * k, y * k) for x, y in pts], fill=fill)

    if kind == 'turtle':                      # slow: a domed shell on short legs
        d.pieslice([6 * k, 14 * k, 50 * k, 62 * k], 180, 360, fill=c)
        R(6, 37, 50, 43, 2)
        E(44, 28, 62, 44)                     # head
        R(41, 34, 50, 42, 2)                  # neck
        R(14, 42, 23, 54, 3)
        R(33, 42, 42, 54, 3)
        P((7, 40), (0, 43), (7, 46))          # tail
        E(53, 32, 57, 36, clear)              # eye
        d.arc([14 * k, 22 * k, 42 * k, 52 * k], 205, 335, fill=clear, width=int(2.4 * k))
    elif kind == 'dog':                       # medium: a trotting dog
        R(10, 24, 42, 40, 7)                  # body
        R(36, 16, 52, 32, 6)                  # head
        R(48, 22, 62, 31, 4)                  # snout
        P((38, 16), (44, 4), (49, 18))        # ear
        R(12, 36, 18, 54, 3)
        R(21, 36, 27, 54, 3)
        R(28, 36, 34, 54, 3)
        R(37, 36, 43, 54, 3)
        d.line([(12 * k, 28 * k), (4 * k, 14 * k)], fill=c, width=int(5 * k))   # tail
        E(46, 20, 50, 24, clear)              # eye
        E(59, 22, 63, 26)                     # nose
    else:                                     # rabbit, fast: long ears and a big hind leg
        E(8, 24, 42, 52)                      # body
        E(34, 22, 56, 42)                     # head
        E(38, 2, 46, 28)                      # ears
        E(46, 4, 54, 28)
        E(8, 36, 30, 58)                      # hind leg
        R(30, 44, 40, 58, 3)                  # front leg
        E(2, 30, 12, 40)                      # tail
        E(47, 28, 51, 32, clear)              # eye
        E(53, 31, 58, 36)                     # nose
    img = ImageTk.PhotoImage(im.resize((px, px), Image.LANCZOS))
    _icon_cache[key] = img
    return img


def attach_tip(widget, text):
    """A small hover tooltip in the theme's style (shows after a short pause)."""
    state = {'job': None, 'win': None}

    def hide(_=None):
        if state['job'] is not None:
            widget.after_cancel(state['job'])
            state['job'] = None
        if state['win'] is not None:
            try:
                state['win'].destroy()
            except tk.TclError:
                pass
            state['win'] = None

    def show():
        state['job'] = None
        if state['win'] is not None:
            return
        win = tk.Toplevel(widget)
        win.withdraw()
        win.overrideredirect(True)
        try:
            win.attributes('-topmost', True)
        except tk.TclError:
            pass
        edge = tk.Frame(win, bg=RUBY_LIGHT)
        edge.pack()
        body = tk.Frame(edge, bg=TIP_BODY)
        body.pack(padx=1, pady=1)
        tk.Label(body, text=text() if callable(text) else text, bg=TIP_BODY, fg=TEXT, font=bold_font(9),
                 padx=10, pady=6).pack()
        win.update_idletasks()
        x = widget.winfo_rootx() + widget.winfo_width() // 2 - win.winfo_reqwidth() // 2
        y = widget.winfo_rooty() + widget.winfo_height() + 6
        win.geometry(f'+{max(0, x)}+{y}')
        win.deiconify()
        state['win'] = win

    widget.bind('<Enter>', lambda e: state.__setitem__('job', widget.after(450, show)), add='+')
    widget.bind('<Leave>', hide, add='+')
    widget.bind('<ButtonPress-1>', hide, add='+')


# ---- widgets -------------------------------------------------------------------------------------
class CrystalButton(tk.Canvas):
    """A ruby-glass button. Only used for things that do something.

    kinds: primary (bright ruby), dark (deep ruby), soft (smoked glass), success (green)."""

    KINDS = {}                # filled in by apply_palette() from the active theme

    def __init__(self, parent, text='', command=None, kind='primary', width=None, height=34,
                 size=10, icon=None, tip='', **kwargs):
        self._icon = icon                     # draws a small picture (see speed_icon) instead of text
        self._icon_ref = None
        self._font = bold_font(size)
        self._text = text
        self._kind = kind
        self._command = command
        self._state = 'normal'
        self._hover = False
        self._down = False
        w = width or (self._font.measure(text) + 34)
        kwargs.setdefault('takefocus', False)
        super().__init__(parent, width=w, height=height + 3, bg=bg_of(parent), bd=0,
                         highlightthickness=0, cursor='hand2', **kwargs)
        self._bw, self._bh = w, height
        self.bind('<Enter>', lambda e: self._set_hover(True))
        self.bind('<Leave>', lambda e: self._set_hover(False))
        self.bind('<ButtonPress-1>', self._press)
        self.bind('<ButtonRelease-1>', self._release)
        if tip:
            attach_tip(self, tip)
        self._draw()

    def _colors(self):
        top, bottom, rim, fg, smoked = self.KINDS.get(self._kind, self.KINDS['primary'])
        if self._state == 'disabled':
            return '#2A2A2A', '#121212', '#3A3A3A', '#7A7A7A', True
        if self._down:
            return darken(top, 0.25), darken(bottom, 0.25), darken(rim, 0.15), fg, smoked
        if self._hover:
            return lighten(top, 0.14), lighten(bottom, 0.10), lighten(rim, 0.15), fg, smoked
        return top, bottom, rim, fg, smoked

    def _draw(self):
        top, bottom, rim, fg, smoked = self._colors()
        self.delete('all')
        glow = None if smoked or self._state == 'disabled' else _rgb(GLOW) + (110,)
        img = crystal_image(self._bw, self._bh + 3, top, bottom, rim, radius=self._bh / 2,
                            sheen=0.5 if smoked else 1.0, smoked=smoked, shadow=not self._down, glow=glow)
        self.create_image(0, 0, image=img, anchor='nw')
        y = self._bh / 2 + (1 if self._down else 0)
        if self._icon:
            px = max(10, int(self._bh * 0.8))
            self._icon_ref = speed_icon(self._icon, fg, px)
            self.create_image(self._bw / 2, y + 1, image=self._icon_ref)
            return
        self.create_text(self._bw / 2, y + 1, text=self._text, font=self._font, fill=darken(bottom, 0.5))
        self.create_text(self._bw / 2, y, text=self._text, font=self._font, fill=fg)

    def _set_hover(self, value):
        self._hover = value
        if not value:
            self._down = False
        self._draw()

    def _press(self, _):
        if self._state != 'disabled':
            self._down = True
            self._draw()

    def _release(self, e):
        was_down = self._down
        self._down = False
        self._draw()
        if was_down and self._state != 'disabled' and 0 <= e.x <= self._bw and 0 <= e.y <= self._bh:
            if self._command:
                self._command()

    def configure(self, cnf=None, **kwargs):
        cnf = dict(cnf or {}, **kwargs)
        redraw = False
        for key in ('text', 'kind', 'command', 'state'):
            if key in cnf:
                value = cnf.pop(key)
                setattr(self, {'text': '_text', 'kind': '_kind', 'command': '_command',
                               'state': '_state'}[key], value)
                redraw = True
        for key in ('width', 'height', 'font', 'relief', 'bd', 'padx', 'pady', 'fg', 'foreground', 'bg',
                    'background', 'activebackground', 'activeforeground', 'takefocus', 'borderwidth'):
            cnf.pop(key, None)                    # plain-button options that make no sense here
        if cnf:
            super().configure(**cnf)
        if redraw:
            self._draw()

    config = configure

    def invoke(self):
        if self._state != 'disabled' and self._command:
            self._command()

    def retheme(self):
        tk.Canvas.configure(self, bg=bg_of(self.master))
        self._draw()


BubbleButton = CrystalButton          # (old name)


class IconToggle(tk.Canvas):
    """A small round glass button with a drawn icon, for an on / off setting. Deep when on.

    ICON is 'compact': arrows pointing in (click to shrink); while on it shows arrows pointing out (click to
    grow back). TIP is the text shown when the mouse rests on it."""

    def __init__(self, parent, icon='compact', command=None, size=24, tip='', **kwargs):
        self._size = size
        self._icon, self._command, self._tip_text = icon, command, tip
        self._on = False
        self._hover = False
        self._down = False
        self._tip = None
        self._after = None
        super().__init__(parent, width=size, height=size + 3, bg=bg_of(parent), bd=0, highlightthickness=0,
                         cursor='hand2', takefocus=False, **kwargs)
        self.bind('<Enter>', self._enter)
        self.bind('<Leave>', self._leave)
        self.bind('<ButtonPress-1>', lambda e: self._set_down(True))
        self.bind('<ButtonRelease-1>', self._release)
        self._draw()

    def set_on(self, on):
        self._on = bool(on)
        self._draw()

    def retheme(self):
        tk.Canvas.configure(self, bg=bg_of(self.master))
        self._draw()

    def _draw(self):
        top, bottom, rim, fg, smoked = CrystalButton.KINDS['dark' if self._on else 'soft']
        if self._hover:
            top, bottom, rim = lighten(top, 0.14), lighten(bottom, 0.10), lighten(rim, 0.15)
        s = self._size
        self.delete('all')
        self.create_image(0, 0, image=crystal_image(s, s + 3, top, bottom, rim, radius=s / 2,
                                                    sheen=0.5 if smoked else 1.0, smoked=smoked,
                                                    shadow=not self._down), anchor='nw')
        c = s / 2 + (1 if self._down else 0)
        cx, cy = s / 2, c
        out = self._on                           # on: the arrows point outward (grow back)
        for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            near = (cx + sx * 2.6, cy + sy * 2.6)
            far = (cx + sx * 7.2, cy + sy * 7.2)
            tip, tail = (far, near) if out else (near, far)
            self.create_line(*tail, *tip, fill=fg, width=1.6, capstyle='round')
            self.create_line(tip[0], tip[1], tip[0] - sx * (3.4 if out else -3.4), tip[1], fill=fg, width=1.6,
                             capstyle='round')
            self.create_line(tip[0], tip[1], tip[0], tip[1] - sy * (3.4 if out else -3.4), fill=fg, width=1.6,
                             capstyle='round')

    def _set_down(self, value):
        self._down = value
        self._draw()

    def _release(self, e):
        was = self._down
        self._set_down(False)
        s = self._size
        if was and 0 <= e.x <= s and 0 <= e.y <= s and self._command:
            self._command()

    def _enter(self, _):
        self._hover = True
        self._draw()
        self._after = self.after(450, self._show)

    def _leave(self, _):
        self._hover = False
        self._down = False
        self._draw()
        if self._after is not None:
            self.after_cancel(self._after)
            self._after = None
        self._hide()

    def _show(self):
        self._after = None
        if self._tip is not None or not self._tip_text:
            return
        tip = tk.Toplevel(self)
        tip.withdraw()
        tip.overrideredirect(True)
        try:
            tip.attributes('-topmost', True)
        except tk.TclError:
            pass
        edge = tk.Frame(tip, bg=RUBY_LIGHT)
        edge.pack()
        body = tk.Frame(edge, bg=TIP_BODY)
        body.pack(padx=1, pady=1)
        text = self._tip_text if not self._on else 'Back to full size'
        tk.Label(body, text=text, bg=TIP_BODY, fg=TEXT, font=bold_font(9), padx=10, pady=6).pack()
        tip.update_idletasks()
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height() + 6
        tip.geometry(f'+{x}+{y}')
        tip.deiconify()
        self._tip = tip

    def _hide(self):
        if self._tip is not None:
            self._tip.destroy()
            self._tip = None

    def destroy(self):
        self._hide()
        super().destroy()


class PillLabel(tk.Canvas):
    """The glass title bubble of a panel. A label, not a button."""

    def __init__(self, parent, text, index=None, tint=None, **kwargs):
        if index is None:
            index = TITLE_BY_NAME.get(text, 0)
        self._text, self._index = text, index
        self._tint = tint                                     # a function giving this panel's own color, or None
        top, bottom, rim, fg = self._colors()
        label = heading_image(text, 16, fg, shadow=darken(bottom, 0.5))       # Bubblegum Sans
        font = bold_font(10)
        w, h = (label.width() if label else font.measure(text)) + 54, 28
        super().__init__(parent, width=w, height=h + 3, bg=bg_of(parent), bd=0, highlightthickness=0, **kwargs)
        self._draw()

    def _colors(self):
        color = self._tint() if self._tint else None
        if color:
            top, bottom = lighten(color, 0.04), darken(color, 0.52)
            return top, bottom, lighten(color, 0.4), _readable_on(top, bottom)
        top, bottom, rim = TITLE_REDS[self._index % len(TITLE_REDS)]
        return top, bottom, rim, BTN_LABEL

    def _draw(self):
        text = self._text
        top, bottom, rim, fg = self._colors()
        label = heading_image(text, 16, fg, shadow=darken(bottom, 0.5))
        font = bold_font(10)
        w, h = (label.width() if label else font.measure(text)) + 54, 28
        self.delete('all')
        self._label = label                                   # keep a reference so Tk does not drop it
        self.create_image(0, 0, image=crystal_image(w, h + 3, top, bottom, rim, radius=h / 2), anchor='nw')
        if label:
            self.create_image(w / 2, h / 2 + 1, image=label)
        else:
            self.create_text(w / 2, h / 2 + 1, text=text, font=font, fill=darken(bottom, 0.5))
            self.create_text(w / 2, h / 2, text=text, font=font, fill=fg)

    def retheme(self):
        tk.Canvas.configure(self, bg=bg_of(self.master))
        self._draw()


class StatusChip(tk.Canvas):
    """A small glass light with a label, e.g. RUNNING / STOPPED. A status, not a button."""

    KINDS = {}                # filled in by apply_palette() from the active theme

    def __init__(self, parent, text='', kind='off', width=130, **kwargs):
        self._bw, self._bh = width, 30
        self._font = bold_font(9)
        super().__init__(parent, width=width, height=33, bg=bg_of(parent), bd=0, highlightthickness=0, **kwargs)
        self.set(text, kind)

    def retheme(self):
        tk.Canvas.configure(self, bg=bg_of(self.master))
        self.set(*self._last)

    def set(self, text, kind):
        self._last = (text, kind)
        top, bottom, rim, fg, dot = self.KINDS[kind]
        self.delete('all')
        self.create_image(0, 0, image=crystal_image(self._bw, self._bh + 3, top, bottom, rim, sheen=0.7,
                                                    smoked=kind == 'off'), anchor='nw')
        self.create_oval(14, 11, 22, 19, fill=dot, outline='')
        self.create_text(30 + (self._bw - 30) / 2 - 6, 15, text=text, font=self._font, fill=fg)


class Slot(tk.Canvas):
    """A sunken rounded box that shows one value (bound to a StringVar).

    With COMMAND it is clickable: it lights up under the mouse, shows a hand, and calls COMMAND on click."""

    def __init__(self, parent, variable, width=214, height=24, command=None, **kwargs):
        super().__init__(parent, width=width, height=height, bg=bg_of(parent), bd=0, highlightthickness=0,
                         **kwargs)
        self._bw, self._bh = width, height
        self._var = variable
        self._command = command
        self._font = tkfont.Font(family=FONT, size=9, weight=WEIGHT)
        self._img = self.create_image(0, 0, image=rounded_image(width, height, INSET, BORDER), anchor='nw')
        self._text = self.create_text(12, height / 2, text='', font=self._font, fill=TEXT, anchor='w')
        if command is not None:
            cx, cy = width - 16, height / 2          # a small drawn triangle (no font symbol needed)
            self._arrow = self.create_polygon(cx - 4, cy - 2, cx + 4, cy - 2, cx, cy + 3, fill=MUTED, outline='')
            self.configure(cursor='hand2')
            self.bind('<Enter>', lambda e: self._hover(True))
            self.bind('<Leave>', lambda e: self._hover(False))
            self.bind('<ButtonRelease-1>', self._click)
        variable.trace_add('write', lambda *a: self._refresh())
        self._refresh()

    def retheme(self):
        tk.Canvas.configure(self, bg=bg_of(self.master))
        self.itemconfigure(self._img, image=rounded_image(self._bw, self._bh, INSET, BORDER))
        self.itemconfigure(self._text, fill=TEXT)
        if self._command is not None:
            self.itemconfigure(self._arrow, fill=MUTED)

    def _hover(self, on):
        self.itemconfigure(self._img, image=rounded_image(self._bw, self._bh, FIELD if on else INSET,
                                                          RUBY_LIGHT if on else BORDER))
        self.itemconfigure(self._arrow, fill=TEXT if on else MUTED)

    def _click(self, e):
        if 0 <= e.x <= self._bw and 0 <= e.y <= self._bh:
            self._command()

    def _refresh(self):
        text = self._var.get()
        room = self._bw - (40 if self._command is not None else 24)
        if self._font.measure(text) > room:                          # cut with ... instead of overflowing
            while len(text) > 1 and self._font.measure(text + '…') > room:
                text = text[:-1]
            text += '…'
        self.itemconfigure(self._text, text=text)


class PillTabs(tk.Canvas):
    """The small glass strip with the page buttons (View / Edit / Settings). Each one switches the page."""

    HEIGHT = 34

    def __init__(self, parent, notebook, extras=(), toggle=None, **kwargs):
        super().__init__(parent, bg=bg_of(parent), bd=0, highlightthickness=0, height=self.HEIGHT, **kwargs)
        self.notebook = notebook
        self.extras = list(extras)        # (label, callback) pairs shown before the pages, e.g. File / Update
        self.toggle = toggle              # (label, callback): an on / off button between the menus and the pages
        self.toggle_on = False
        self.toggle_button = None
        self.buttons = []
        self.extra_buttons = []
        notebook.bind('<<NotebookTabChanged>>', lambda e: self.refresh(), add='+')

    def build(self):
        for b in self.buttons + self.extra_buttons + ([self.toggle_button] if self.toggle_button else []):
            b.destroy()
        self.buttons = []
        self.extra_buttons = []
        self.toggle_button = None
        self.delete('all')
        names = [self.notebook.tab(t, 'text') for t in self.notebook.tabs()]
        font = bold_font(9)
        widths = [max(66, font.measure(n) + 28) for n in names]
        extra_widths = [max(66, font.measure(label) + 28) for label, _ in self.extras]
        gap = 30 if self.extras else 0                 # File / Update sit at the far left, the pages further right
        toggle_w = 24 if self.toggle else 0                  # a round icon button
        if self.toggle:
            gap = 14                                   # a modest space on each side of the toggle
        total = (6 + sum(w + 5 for w in extra_widths) + gap + sum(w + 5 for w in widths)
                 + ((toggle_w + 5 + gap) if self.toggle else 0))
        self.configure(width=total + 1)
        self.create_image(0, 0, image=rounded_image(total, self.HEIGHT, BG, RIM, radius=self.HEIGHT / 2,
                                                    width=1.2), anchor='nw')
        x = 6
        for (label, callback), w in zip(self.extras, extra_widths):
            b = CrystalButton(self, label, kind='soft', width=w, height=24, size=9)
            b.configure(command=lambda b=b, f=callback: f(b))
            self.create_window(x, 4, window=b, anchor='nw')
            x += w + 5
            self.extra_buttons.append(b)
        x += gap
        if self.toggle:
            b = IconToggle(self, 'compact', command=self.toggle[1], size=24, tip=self.toggle[0] + ' mode')
            b.set_on(self.toggle_on)
            self.create_window(x, 4, window=b, anchor='nw')
            self.toggle_button = b
            x += toggle_w + 5 + gap
        for i, (name, w) in enumerate(zip(names, widths)):
            b = CrystalButton(self, name, command=lambda i=i: self.notebook.select(i), kind='soft',
                              width=w, height=24, size=9)
            self.create_window(x, 4, window=b, anchor='nw')
            x += w + 5
            self.buttons.append(b)
        self.refresh()

    def retheme(self):
        tk.Canvas.configure(self, bg=bg_of(self.master))
        self.build()

    def set_toggle(self, on):
        """Lights the toggle button up (deep ruby) while it is on."""
        self.toggle_on = bool(on)
        if self.toggle_button is not None:
            self.toggle_button.set_on(on)

    def refresh(self):
        try:
            current = self.notebook.index(self.notebook.select())
        except Exception:
            current = 0
        for i, b in enumerate(self.buttons):
            b.configure(kind='primary' if i == current else 'soft')


class Card(ttk.Frame):
    """A smoked-glass panel with a ruby title bubble. Children are laid out inside it as usual."""

    _count = 0
    _uid_count = 0

    def __init__(self, parent, name, **kwargs):
        self._uid = Card._uid_count
        Card._uid_count += 1
        kwargs.setdefault('style', 'Card.TFrame')
        kwargs.setdefault('padding', (14, 46, 14, 16))
        self._pad = tuple(kwargs['padding'])
        super().__init__(parent, **kwargs)
        # ttk measures place() coordinates from inside the padding, so the glass and the bubble are
        # placed with explicit sizes and negative offsets that land them on the panel's real corner.
        self._bg = tk.Canvas(self, bd=0, highlightthickness=0, bg=bg_of(parent))
        self._bg.place(x=-self._pad[0], y=-self._pad[1], width=40, height=60)
        tk.Misc.lower(self._bg)
        self._size = (0, 0)
        self._img = None
        self._pending = None
        self._item = self._bg.create_image(0, 0, anchor='nw')
        self._index = TITLE_BY_NAME.get(name)
        if self._index is None:
            self._index = Card._count
            Card._count += 1
        self._title = None
        self.set_title(name)
        self.bind('<Configure>', self._resize, add='+')

    def add_info(self, text):
        """Puts a small (i) in the top right corner of the panel; hovering over it shows TEXT."""
        if getattr(self, '_info', None) is not None:
            self._info.destroy()
        self._info = InfoTip(self, text)
        self._info.place(relx=1.0, x=self._pad[2] - 12, y=-self._pad[1] + 12, anchor='ne')
        tk.Misc.lift(self._info)

    def set_title(self, name):
        if self._title is not None:
            self._title.destroy()
        self._title = PillLabel(self, name, index=self._index, tint=self._neon)
        self._place_title()

    def _neon(self):
        """This panel's own color in themes that have a neon list (every panel a different one)."""
        return NEON[self._uid % len(NEON)] if RAINBOW_RIM and NEON else None

    def _place_title(self):
        w = self._size[0] or 40
        self._title.place(x=-self._pad[0] + w / 2, y=-self._pad[1] + 9, anchor='n')

    def _resize(self, e):
        size = (max(e.width, 40), max(e.height, 60))
        if size == self._size:
            return
        self._size = size
        self._bg.place_configure(x=-self._pad[0], y=-self._pad[1], width=size[0], height=size[1])
        self._place_title()
        tk.Misc.lift(self._title)
        # Draw at once the first time (so the panel is never blank); while the size is still changing,
        # wait until it settles instead of building an image for every in-between size.
        if self._img is None:
            self._draw()
        else:
            if self._pending is not None:
                self.after_cancel(self._pending)
            self._pending = self.after(40, self._draw)

    def _draw(self):
        self._pending = None
        self._img = panel_image(self._size[0], self._size[1], tint=self._neon())
        self._bg.itemconfigure(self._item, image=self._img)

    def retheme(self):
        self._bg.configure(bg=bg_of(self.master))
        if self._size != (0, 0):
            self._draw()

    def flush(self):
        """Draws a size change that is still waiting for its short delay, right now."""
        if self._pending is not None:
            self.after_cancel(self._pending)
            self._draw()

    def configure(self, cnf=None, **kwargs):
        cnf = dict(cnf or {}, **kwargs)
        if 'text' in cnf:
            self.set_title(cnf.pop('text'))
        if cnf:
            super().configure(**cnf)

    config = configure


class InfoTip(tk.Canvas):
    """A small (i) circle. Hover over it and a note appears; move away and it goes."""

    def __init__(self, parent, text, size=20, **kwargs):
        super().__init__(parent, width=size, height=size, bg=bg_of(parent), bd=0, highlightthickness=0,
                         cursor='question_arrow', **kwargs)
        self._text = text
        self._tip = None
        self._after = None
        self._circle = self.create_oval(2, 2, size - 2, size - 2, fill=TIP_BG, outline=RUBY_LIGHT, width=1.4)
        self._glyph = self.create_text(size / 2, size / 2 + 0.5, text='i', fill=TIP_FG, font=bold_font(9))
        self.bind('<Enter>', self._enter)
        self.bind('<Leave>', self._leave)

    def retheme(self):
        tk.Canvas.configure(self, bg=bg_of(self.master))
        self.itemconfigure(self._circle, fill=TIP_BG, outline=RUBY_LIGHT)
        self.itemconfigure(self._glyph, fill=TIP_FG)

    def _enter(self, _):
        self.itemconfigure(self._circle, fill=TIP_HOVER)
        self._after = self.after(180, self._show)

    def _leave(self, _):
        self.itemconfigure(self._circle, fill=TIP_BG)
        if self._after is not None:
            self.after_cancel(self._after)
            self._after = None
        self._hide()

    def _show(self):
        self._after = None
        if self._tip is not None:
            return
        tip = tk.Toplevel(self)
        tip.withdraw()
        tip.overrideredirect(True)
        try:
            tip.attributes('-topmost', True)
        except tk.TclError:
            pass
        edge = tk.Frame(tip, bg=RUBY_LIGHT)
        edge.pack()
        body = tk.Frame(edge, bg=TIP_BODY)
        body.pack(padx=1, pady=1)
        tk.Label(body, text=self._text, justify='left', wraplength=300, bg=TIP_BODY, fg=TEXT,
                 font=bold_font(9), padx=12, pady=9).pack()
        tip.update_idletasks()
        w, h = tip.winfo_reqwidth(), tip.winfo_reqheight()
        x = self.winfo_rootx() + self.winfo_width() - w
        y = self.winfo_rooty() + self.winfo_height() + 6
        x = max(0, min(x, self.winfo_screenwidth() - w - 4))
        if y + h > self.winfo_screenheight() - 4:
            y = self.winfo_rooty() - h - 6
        tip.geometry(f'+{x}+{y}')
        tip.deiconify()
        self._tip = tip

    def _hide(self):
        if self._tip is not None:
            self._tip.destroy()
            self._tip = None

    def destroy(self):
        self._hide()
        super().destroy()


class Well(tk.Canvas):
    """A sunken rounded box. Put children into `.body`."""

    def __init__(self, parent, radius=14, pad=7, **kwargs):
        super().__init__(parent, bg=bg_of(parent), bd=0, highlightthickness=0, **kwargs)
        self._radius, self._pad = radius, pad
        self.body = tk.Frame(self, bg=INSET)
        self._img = self.create_image(0, 0, anchor='nw')
        self._win = self.create_window(pad, pad, window=self.body, anchor='nw')
        self.bind('<Configure>', self._resize)

    def retheme(self):
        tk.Canvas.configure(self, bg=bg_of(self.master))
        w, h = max(self.winfo_width(), 30), max(self.winfo_height(), 30)
        self.itemconfigure(self._img, image=rounded_image(w, h, INSET, BORDER, radius=self._radius))

    def _resize(self, e):
        w, h = max(e.width, 30), max(e.height, 30)
        self.itemconfigure(self._img, image=rounded_image(w, h, INSET, BORDER, radius=self._radius))
        self.itemconfigure(self._win, width=max(1, w - 2 * self._pad), height=max(1, h - 2 * self._pad))
        self.tag_lower(self._img)


# ---- plain tk buttons become glass buttons -------------------------------------------------------
def _glass_button(parent=None, **kwargs):
    """Used instead of tk.Button, so the Edit and Settings pages get the same look."""
    text = kwargs.get('text', '')
    chars = kwargs.get('width')
    width = None
    if isinstance(chars, int) and chars > 0:
        width = max(34, chars * 9 + 20)
    button = CrystalButton(parent, text=text, command=kwargs.get('command'), kind='soft',
                           width=width or max(40, bold_font(9).measure(text) + 26), height=28, size=9)
    if kwargs.get('state') == 'disabled':
        button.configure(state='disabled')
    return button


# ---- global styling ------------------------------------------------------------------------------
def _dark_title_bar(root):
    """Black title bar on Windows 10/11 (ignored elsewhere)."""
    if sys.platform != 'win32':
        return
    try:
        import ctypes
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id()) or root.winfo_id()
        dwm = ctypes.windll.dwmapi.DwmSetWindowAttribute
        # dark mode, caption, border and caption text, all in the theme's colors
        def bgr(c):                                              # colors are 0x00BBGGRR
            r, g, b = _rgb(c)
            return (b << 16) | (g << 8) | r
        for attr, value in ((20, 1), (19, 1), (35, bgr(BG)), (34, bgr(FRAME)), (36, bgr(TEXT))):
            dwm(hwnd, attr, ctypes.byref(ctypes.c_int(value)), 4)
    except Exception:
        pass


def apply_theme(root):
    """Colors and fonts for the whole window. Call once, right after creating the root window,
    before any widgets are built."""
    root.configure(bg=BG)
    for name in ('TkDefaultFont', 'TkTextFont', 'TkMenuFont', 'TkHeadingFont', 'TkCaptionFont'):
        try:
            tkfont.nametofont(name).configure(family=FONT, size=10, weight=WEIGHT)
        except Exception:
            pass
    try:
        tkfont.nametofont('TkFixedFont').configure(family=MONO, size=10, weight=WEIGHT)
    except Exception:
        pass

    tk.Button = _glass_button                  # every plain button elsewhere in the program turns to glass
    tk.Scrollbar = ttk.Scrollbar               # and the scroll bars follow the dark style below

    style = ttk.Style(root)
    try:
        style.theme_use('clam')
    except Exception:
        pass
    style.configure('.', background=BG, foreground=TEXT, bordercolor=BG, lightcolor=BG, darkcolor=BG,
                    troughcolor=INSET, focuscolor=BG)
    style.configure('TFrame', background=BG)
    style.configure('Card.TFrame', background=CARD)
    style.configure('TLabel', background=BG, foreground=TEXT)
    style.configure('TNotebook', background=BG, borderwidth=0, tabmargins=0, padding=0)
    style.layout('TNotebook.Tab', [])                         # the glass buttons replace the tab strip
    style.configure('TCheckbutton', background=CARD, foreground=TEXT, focuscolor=CARD,
                    indicatorbackground=INSET, indicatorforeground=ON_ACCENT, indicatorrelief='flat',
                    bordercolor=RIM, lightcolor=INSET, darkcolor=INSET)
    style.map('TCheckbutton', background=[('active', CARD)], foreground=[('active', RUBY_LIGHT)],
              indicatorbackground=[('selected', RUBY), ('active', SURFACE)])
    style.configure('TRadiobutton', background=CARD, foreground=TEXT, focuscolor=CARD,
                    indicatorbackground=INSET, indicatorforeground=ON_ACCENT)
    style.map('TRadiobutton', background=[('active', CARD)], foreground=[('active', RUBY_LIGHT)],
              indicatorbackground=[('selected', RUBY)])
    style.configure('TCombobox', fieldbackground=INSET, background=SURFACE, foreground=TEXT,
                    arrowcolor=RUBY_LIGHT, bordercolor=RIM, lightcolor=INSET, darkcolor=INSET)
    style.map('TCombobox', fieldbackground=[('readonly', INSET)], foreground=[('readonly', TEXT)],
              selectbackground=[('readonly', INSET)], selectforeground=[('readonly', TEXT)])
    style.configure('TMenubutton', background=SURFACE, foreground=TEXT, arrowcolor=RUBY_LIGHT,
                    bordercolor=RIM, lightcolor=SURFACE, darkcolor=SURFACE, padding=(8, 3))
    style.map('TMenubutton', background=[('active', SURFACE_HI)])
    style.configure('TScrollbar', background=SCROLL, troughcolor=INSET, bordercolor=INSET,
                    arrowcolor=RUBY_LIGHT, lightcolor=SCROLL, darkcolor=SCROLL, gripcount=0)
    style.map('TScrollbar', background=[('active', RUBY_DARK), ('pressed', RUBY)])

    add = root.option_add
    add('*Label.background', CARD)
    add('*Label.foreground', TEXT)
    add('*Frame.background', CARD)
    add('*Canvas.background', CARD)
    for kind in ('Entry', 'Spinbox'):
        add(f'*{kind}.background', INSET)
        add(f'*{kind}.foreground', TEXT)
        add(f'*{kind}.relief', 'flat')
        add(f'*{kind}.highlightThickness', 1)
        add(f'*{kind}.highlightBackground', BORDER)
        add(f'*{kind}.highlightColor', RUBY)
        add(f'*{kind}.insertBackground', RUBY_LIGHT)
        add(f'*{kind}.selectBackground', RUBY)
        add(f'*{kind}.selectForeground', ON_ACCENT)
        add(f'*{kind}.disabledBackground', DEEP)
        add(f'*{kind}.disabledForeground', MUTED)
        add(f'*{kind}.readonlyBackground', DEEP)
    for kind in ('Listbox', 'Text'):
        add(f'*{kind}.background', INSET)
        add(f'*{kind}.foreground', TEXT)
        add(f'*{kind}.relief', 'flat')
        add(f'*{kind}.highlightThickness', 1)
        add(f'*{kind}.highlightBackground', BORDER)
        add(f'*{kind}.highlightColor', RUBY)
        add(f'*{kind}.selectBackground', RUBY)
        add(f'*{kind}.selectForeground', ON_ACCENT)
        add(f'*{kind}.borderWidth', 0)
    for kind in ('Checkbutton', 'Radiobutton'):
        add(f'*{kind}.background', CARD)
        add(f'*{kind}.foreground', TEXT)
        add(f'*{kind}.activeBackground', CARD)
        add(f'*{kind}.activeForeground', RUBY_LIGHT)
        add(f'*{kind}.selectColor', INSET)
        add(f'*{kind}.highlightThickness', 0)
        add(f'*{kind}.borderWidth', 0)
    add('*Menu.background', MENU_BG)
    add('*Menu.foreground', TEXT)
    add('*Menu.activeBackground', RUBY)
    add('*Menu.activeForeground', ON_ACCENT)
    add('*Menu.relief', 'flat')
    add('*Menu.borderWidth', 1)

    _dark_title_bar(root)


# ---- themes --------------------------------------------------------------------------------------
# Each theme is just a handful of colors; everything else (buttons, panel headers, tips, scrollbars...)
# is worked out from them in apply_palette(). To add your own theme, copy one entry and change the colors.
#   bg      the window behind everything          card    panel bodies
#   inset   sunken boxes (values, log, lists)     border  thin outline of sunken boxes
#   rim     glass rim of panels                   accent  button color (mid tone, text sits on it)
#   accent_light  bright accent used for text accents and hover outlines
#   text / muted  normal and dimmed text
THEMES = {
    'Ruby': dict(
        bg='#000000', card='#0C0506', inset='#050203', border='#2B1014', rim='#6B1822',
        accent='#A5111F', accent_light='#D12B39', text='#F2E6E4', muted='#A8918F',
        # the original look, kept exactly
        surface='#240F12', surface_hi='#3A1218', scroll='#3A0D13', field='#1A080B', deep='#0B0405',
        menu_bg='#0E0507', tip_bg='#1D0A10', tip_hover='#3A0F1A', tip_fg='#FFB0BF', tip_body='#17080D',
        btn_label='#FFF1EE', title_shadow='#2A0509', highlight='#E0584C', on_accent='#FFFFFF',
        glint='#E2544A', glow='#8C0816', frame='#000000',
        log_fg='#F3D4D0', log_warn='#FFC857', log_good='#7BE0A4', log_info='#F28B82', log_dim='#A68A88',
        kinds=dict(primary=('#B3162A', '#580811', '#B43B48', 'white', False),
                   dark=('#7C0F1B', '#2C0409', '#8A2230', 'white', False),
                   soft=('#240F12', '#0F0607', '#5A1F27', '#F0D6D2', True)),
        off_fg='#E9CDCA',
        titles=[('#B3182A', '#5E0A14', '#2A0509'), ('#A01323', '#500811', '#240408'),
                ('#C21F30', '#6B0B17', '#300509'), ('#8F1020', '#430710', '#1D0306'),
                ('#7A0D1A', '#380509', '#170205')]),
    'Neon Yellow': dict(
        bg='#000000', card='#0b0b00', inset='#050500', border='#6b6b00', rim='#ffee00',
        accent='#e6d800', accent_light='#ffff33', text='#ffff00', muted='#c2c200',
        surface='#1a1a00', surface_hi='#333300', scroll='#707000', field='#171700', deep='#030300',
        menu_bg='#060600', tip_bg='#1f1f00', tip_hover='#3d3d00', tip_fg='#ffff80', tip_body='#0e0e00',
        btn_label='#020202', title_shadow='#3a3600', highlight='#ffff66', on_accent='#010101',
        glint='#FFFFAA', glow='#8a8000', frame='#000000',
        log_fg='#ffff66', log_warn='#ff9f1c', log_good='#00ff7f', log_info='#00e5ff', log_dim='#b0b000',
        off_fg='#ffff4d',
        kinds=dict(primary=('#fff44f', '#d4c400', '#ffffaa', '#000000', False),
                   dark=('#8a8000', '#3a3500', '#fff200', '#ffff66', False),
                   soft=('#1a1a00', '#050500', '#8a8a00', '#ffff33', True)),
        titles=[('#fff44f', '#d4c400', '#7a7000'), ('#ffe600', '#c9b800', '#6e6600'),
                ('#fffa66', '#dccf00', '#857a00'), ('#ffd400', '#c29f00', '#665300'),
                ('#fff700', '#cfc200', '#757000')]),
    'Neon Green': dict(
        bg='#000000', card='#010d04', inset='#000803', border='#0f6b24', rim='#39ff14',
        accent='#16c93c', accent_light='#39ff14', text='#39ff14', muted='#34b84c',
        surface='#04200b', surface_hi='#0a3a16', scroll='#14702a', field='#031a08', deep='#000502',
        menu_bg='#000a02', tip_bg='#05280e', tip_hover='#0b4a1c', tip_fg='#b6ffbf', tip_body='#02140a',
        btn_label='#020202', title_shadow='#06340f', highlight='#7dff66', on_accent='#010101',
        glint='#B6FFBF', glow='#0b7a1f', frame='#000000',
        log_fg='#7dff66', log_warn='#ffd23f', log_good='#39ff14', log_info='#00f0ff', log_dim='#2e9d44',
        off_fg='#5dff6e',
        kinds=dict(primary=('#5dff6e', '#13b832', '#b6ffbf', '#000000', False),
                   dark=('#0f7a23', '#04300c', '#39ff14', '#c9ffd0', False),
                   soft=('#04200b', '#000803', '#0f6b24', '#39ff14', True)),
        titles=[('#5dff6e', '#16b834', '#0a6b1c'), ('#39ff14', '#12b30b', '#086b10'),
                ('#7dff66', '#2fc84a', '#10781f'), ('#2eea5a', '#0fa83c', '#07631f'),
                ('#4dff88', '#16b85a', '#0a6b32')]),
    'High Contrast': dict(
        bg='#000000', card='#080808', inset='#030303', border='#bfbfbf', rim='#ffffff',
        accent='#ffffff', accent_light='#ffffff', text='#ffffff', muted='#d4d4d4',
        surface='#1c1c1c', surface_hi='#383838', scroll='#8a8a8a', field='#181818', deep='#010101',
        menu_bg='#050505', tip_bg='#202020', tip_hover='#454545', tip_fg='#ffffff', tip_body='#0c0c0c',
        btn_label='#020202', title_shadow='#555555', highlight='#ffffff', on_accent='#010101',
        glint='#FFFFFF', glow='#6a6a6a', frame='#000000',
        log_fg='#ffffff', log_warn='#ffd23f', log_good='#4dff88', log_info='#4dd2ff', log_dim='#c0c0c0',
        off_fg='#ffffff',
        kinds=dict(primary=('#ffffff', '#c4c4c4', '#ffffff', '#000000', False),
                   dark=('#5a5a5a', '#1c1c1c', '#ffffff', '#ffffff', False),
                   soft=('#181818', '#050505', '#9a9a9a', '#ffffff', True)),
        titles=[('#ffffff', '#c4c4c4', '#7a7a7a'), ('#f2f2f2', '#b8b8b8', '#707070'),
                ('#ffffff', '#cfcfcf', '#808080'), ('#ececec', '#b0b0b0', '#686868'),
                ('#fafafa', '#bcbcbc', '#757575')]),
    'Neon Red': dict(
        bg='#000000', card='#0d0103', inset='#080002', border='#7a0a1e', rim='#ff1a3c',
        accent='#f01a3a', accent_light='#ff5c78', text='#ff6078', muted='#e8607a',
        surface='#220309', surface_hi='#400a14', scroll='#7a1426', field='#1a0207', deep='#050001',
        menu_bg='#0a0002', tip_bg='#2a050c', tip_hover='#4d0d1b', tip_fg='#ffb0bd', tip_body='#140005',
        btn_label='#020202', title_shadow='#3a0610', highlight='#ff6680', on_accent='#010101',
        glint='#FFB3BF', glow='#8a0a1e', frame='#000000',
        log_fg='#ff6680', log_warn='#ffb020', log_good='#39ff14', log_info='#00e5ff', log_dim='#b02a3e',
        off_fg='#ff5c75',
        kinds=dict(primary=('#ff4d6a', '#e0183a', '#ffb3bf', '#000000', False),
                   dark=('#8a0a1e', '#38050f', '#ff1a3c', '#ffc2cb', False),
                   soft=('#220309', '#080002', '#7a0a1e', '#ff6078', True)),
        titles=[('#ff4d6a', '#e0183a', '#7a0818'), ('#ff3355', '#e01c3c', '#6b0615'),
                ('#ff6680', '#e8304c', '#85091b'), ('#ff4466', '#e0203f', '#750717'),
                ('#ff3a5a', '#e41c3c', '#660513')]),
    'Neon Blue': dict(
        bg='#000000', card='#01040d', inset='#000208', border='#0a3a8a', rim='#1e90ff',
        accent='#1a7cf0', accent_light='#4db8ff', text='#2fa8ff', muted='#2a7fd0',
        surface='#03102a', surface_hi='#0a2250', scroll='#143f8a', field='#020b1f', deep='#000105',
        menu_bg='#00030a', tip_bg='#051433', tip_hover='#0b2a5c', tip_fg='#b0d8ff', tip_body='#020a1c',
        btn_label='#020202', title_shadow='#061a3a', highlight='#66c2ff', on_accent='#010101',
        glint='#B3DCFF', glow='#0a46c8', frame='#000000',
        log_fg='#66c2ff', log_warn='#ffc857', log_good='#39ff14', log_info='#00f0ff', log_dim='#2a6fc0',
        off_fg='#5cb8ff',
        kinds=dict(primary=('#4db8ff', '#1068c4', '#b3dcff', '#000000', False),
                   dark=('#0a46c8', '#031a4d', '#1e90ff', '#c2e0ff', False),
                   soft=('#03102a', '#000208', '#0a3a8a', '#2fa8ff', True)),
        titles=[('#4db8ff', '#1068c4', '#0a3f7a'), ('#1e90ff', '#0a5ac4', '#063a7a'),
                ('#66c2ff', '#1c82d8', '#0e4d8a'), ('#2fa8ff', '#0e6ccc', '#08407f'),
                ('#2a96ff', '#1a70d8', '#043572')]),
    'Neon Blue Red': dict(
        bg='#04050c', card='#0a0c1a', inset='#06070f', border='#26305a', rim='#1e90ff',
        accent='#ff2447', accent_light='#4db8ff', text='#eaf4ff', muted='#9fb3d8',
        glint='#ff7a90', glow='#0a46c8', neon=['#ff2447', '#1e90ff', '#ff2447', '#1e90ff'],
        kinds=dict(primary=('#ff2e50', '#7d0720', '#ff8da0', 'white', False),
                   dark=('#1a7cf0', '#06236b', '#8fd0ff', 'white', False),
                   soft=('#10142b', '#070913', '#2f6fe0', '#eaf4ff', True))),
    'Gruvbox': dict(
        bg='#1d1a17', card='#2e2a25', inset='#231f1b', border='#4a423a', rim='#d79921',
        accent='#c25a14', accent_light='#fabd2f', text='#f2e5bc', muted='#b3a58a',
        hues=['#c25a14', '#b88a12', '#7d8a1f', '#4f8a70', '#b3472f']),
    'Synthwave': dict(
        bg='#180a2e', card='#2a1250', inset='#200e3c', border='#52288a', rim='#00e5ff',
        accent='#e0218a', accent_light='#ff71ce', text='#fbe9ff', muted='#c4a6ea',
        hues=['#e0218a', '#00a9c4', '#7a3cff', '#e0218a', '#00a9c4']),
    'Ocean': dict(
        bg='#031a2c', card='#0a3250', inset='#052640', border='#14527a', rim='#2ec4e8',
        accent='#0e86b0', accent_light='#5ad7f7', text='#e6f6fd', muted='#9cc4d8',
        hues=['#0e86b0', '#16a39a', '#2a6fc4', '#0b7a8f', '#3a8fd0']),
    'Emerald': dict(
        bg='#06150e', card='#0e2a1c', inset='#0a2015', border='#1f5239', rim='#3ddc97',
        accent='#168a55', accent_light='#6df0b3', text='#e4f8ee', muted='#98c4ac',
        hues=['#1f9d63', '#2f8f9a', '#7fa82a', '#1b8a74', '#4aa84a']),
    'Graphite': dict(
        bg='#101113', card='#202226', inset='#17181b', border='#3a3d44', rim='#8b94a3',
        accent='#59657a', accent_light='#b9c6d8', text='#eceff3', muted='#a0a8b4',
        hues=['#59657a', '#6a6f78', '#4f7080', '#7a6a78', '#5f7a66']),
    'Rainbow': dict(
        bg='#05050a', card='#10101c', inset='#08080f', border='#2c2c4a', rim='#ff2bd6',
        accent='#b43cff', accent_light='#00e5ff', text='#ffffff', muted='#c4c4ea',
        glint='#ff9bf0', glow='#7a1fff',
        neon=['#ff2d55', '#00e5ff', '#ffe600', '#b24bff', '#39ff14', '#ff2bd6', '#ff8a00', '#2979ff',
              '#00ffa6', '#ff5ec8'],
        kinds=dict(primary=('#e01ec0', '#7a0fb8', '#ffe600', 'white', False),
                   dark=('#1f6bff', '#0b2a9a', '#7dffea', 'white', False),
                   soft=('#1c1c34', '#0b0b16', '#8a5cff', '#ffffff', True)),
        hues=['#ff2d55', '#00e5ff', '#ffe600', '#b24bff', '#39ff14']),
}
DEFAULT_THEME = 'Ruby'
current_theme = DEFAULT_THEME


def _lum(c):
    def f(v):
        v /= 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = _rgb(c)
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(a, b):
    """WCAG contrast ratio between two colors (1 = identical, 21 = black on white)."""
    la, lb = _lum(a), _lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def _readable_on(*backgrounds):
    """White or near-black, whichever reads better on the average of these colors."""
    avg = backgrounds[0]
    for i, c in enumerate(backgrounds[1:], 2):
        avg = mix(avg, c, 1.0 / i)
    return '#FFFFFF' if contrast('#FFFFFF', avg) >= contrast('#0B0B10', avg) else '#0B0B10'


def _scaled(c, ratio):
    r, g, b = _rgb(c)
    return _hex([min(255, v * ratio) for v in (r, g, b)])


def build_palette(name):
    """The full set of colors for a theme: the chosen ones plus everything worked out from them."""
    p = THEMES.get(name) or THEMES[DEFAULT_THEME]
    bg, card, inset, border, rim = p['bg'], p['card'], p['inset'], p['border'], p['rim']
    acc, accl, text, muted = p['accent'], p['accent_light'], p['text'], p['muted']
    out = dict(bg=bg, card=card, inset=inset, border=border, rim=rim, accent=acc, accent_light=accl,
               accent_dark=darken(acc, 0.55), text=text, muted=muted)
    d = lambda key, default: p.get(key) or default
    out['surface'] = d('surface', mix(card, acc, 0.18))
    out['surface_hi'] = d('surface_hi', mix(card, acc, 0.30))
    out['scroll'] = d('scroll', mix(card, acc, 0.26))
    out['field'] = d('field', mix(inset, acc, 0.12))
    out['deep'] = d('deep', mix(inset, card, 0.5))
    out['menu_bg'] = d('menu_bg', mix(card, bg, 0.35))
    out['tip_bg'] = d('tip_bg', mix(card, acc, 0.22))
    out['tip_hover'] = d('tip_hover', mix(card, acc, 0.42))
    out['tip_fg'] = d('tip_fg', mix(accl, '#FFFFFF', 0.35))
    out['tip_body'] = d('tip_body', mix(card, bg, 0.3))
    out['highlight'] = d('highlight', mix(accl, '#FFFFFF', 0.3))
    out['glint'] = d('glint', mix(accl, '#FFFFFF', 0.05))
    out['glow'] = d('glow', darken(acc, 0.35))
    out['frame'] = d('frame', '#000000')
    out['neon'] = list(p.get('neon') or [])
    out['rainbow_rim'] = bool(out['neon'])
    out['title_shadow'] = d('title_shadow', darken(acc, 0.85))
    out['log_fg'] = d('log_fg', mix(text, accl, 0.1))
    out['log_warn'] = d('log_warn', '#FFC857')
    out['log_good'] = d('log_good', '#7BE0A4')
    out['log_info'] = d('log_info', mix(accl, '#FFFFFF', 0.2))
    out['log_dim'] = d('log_dim', muted)
    # text on a selected item / on the accent color
    out['on_accent'] = d('on_accent', _readable_on(acc))

    kinds = p.get('kinds', {})
    ptop, pbot = mix(acc, '#FFFFFF', 0.07), mix(acc, '#000000', 0.62)
    out['primary'] = kinds.get('primary') or (ptop, pbot, mix(acc, '#FFFFFF', 0.30), _readable_on(ptop, pbot), False)
    dtop, dbot = mix(acc, '#000000', 0.22), mix(acc, '#000000', 0.80)
    out['dark'] = kinds.get('dark') or (dtop, dbot, mix(acc, '#FFFFFF', 0.12), _readable_on(dtop, dbot), False)
    stop, sbot = out['surface'], mix(inset, card, 0.5)
    out['soft'] = kinds.get('soft') or (stop, sbot, mix(border, acc, 0.45), mix(text, accl, 0.1), True)
    out['off_fg'] = d('off_fg', mix(text, muted, 0.25))

    ratios = [1.09, 0.97, 1.18, 0.87, 0.74]
    hues = p.get('hues')                      # a few different colors for the panel title bubbles
    titles = p.get('titles') or ([(darken(c, 0.16), darken(c, 0.6), darken(c, 0.82)) for c in hues] if hues else
                                 [(_scaled(acc, r), darken(_scaled(acc, r), 0.54), darken(_scaled(acc, r), 0.8))
                                  for r in ratios])
    out['titles'] = titles
    out['btn_label'] = d('btn_label', _readable_on(*[t[0] for t in titles], *[t[1] for t in titles]))
    return out


def apply_palette(name):
    """Makes `name` the active theme. Must run before any widget is created."""
    global BG, CARD, INSET, BORDER, RIM, RUBY, RUBY_LIGHT, RUBY_DARK, TEXT, WINE, MUTED, LOG_BG, LOG_FG
    global SURFACE, SURFACE_HI, SCROLL, FIELD, DEEP, MENU_BG, TIP_BG, TIP_HOVER, TIP_FG, TIP_BODY
    global ON_ACCENT, BTN_LABEL, TITLE_SHADOW, LOG_WARN, LOG_GOOD, LOG_INFO, LOG_DIM, HIGHLIGHT
    global GLINT, GLOW, FRAME, RAINBOW_RIM, NEON
    global current_theme
    if name not in THEMES:
        name = DEFAULT_THEME
    current_theme = name
    p = build_palette(name)
    BG, CARD, INSET, BORDER, RIM = p['bg'], p['card'], p['inset'], p['border'], p['rim']
    RUBY, RUBY_LIGHT, RUBY_DARK = p['accent'], p['accent_light'], p['accent_dark']
    TEXT = WINE = p['text']
    MUTED = p['muted']
    LOG_BG, LOG_FG = INSET, p['log_fg']
    SURFACE, SURFACE_HI, SCROLL, FIELD, DEEP = p['surface'], p['surface_hi'], p['scroll'], p['field'], p['deep']
    MENU_BG = p['menu_bg']
    TIP_BG, TIP_HOVER, TIP_FG, TIP_BODY = p['tip_bg'], p['tip_hover'], p['tip_fg'], p['tip_body']
    ON_ACCENT, BTN_LABEL, TITLE_SHADOW = p['on_accent'], p['btn_label'], p['title_shadow']
    LOG_WARN, LOG_GOOD, LOG_INFO, LOG_DIM = p['log_warn'], p['log_good'], p['log_info'], p['log_dim']
    HIGHLIGHT = p['highlight']
    GLINT, GLOW, FRAME, RAINBOW_RIM = p['glint'], p['glow'], p['frame'], p['rainbow_rim']
    NEON[:] = p['neon']
    TITLE_REDS[:] = p['titles']
    _make_roles_distinct()
    CrystalButton.KINDS.clear()
    CrystalButton.KINDS.update(
        primary=p['primary'], dark=p['dark'], soft=p['soft'],
        success=('#6EDDA0', '#2EAD6B', '#1B7F4E', 'white', False))
    StatusChip.KINDS.clear()
    StatusChip.KINDS.update(
        on=('#6EDDA0', '#2EAD6B', '#1B7F4E', 'white', 'white'),
        off=(p['soft'][0], p['soft'][1], p['soft'][2], p['off_fg'], RUBY_LIGHT),
        warn=('#FFD27A', '#F0A020', '#B87500', 'white', 'white'))
    _images.clear()
    return name


def _saved_theme():
    try:
        from src.common import prefs
        return prefs.get('theme', DEFAULT_THEME)
    except Exception:
        return DEFAULT_THEME




# ---- switching the theme while the window is open --------------------------------------------------
_PALETTE_NAMES = ('BG', 'CARD', 'INSET', 'BORDER', 'RIM', 'RUBY', 'RUBY_LIGHT', 'RUBY_DARK', 'TEXT', 'MUTED',
                  'LOG_BG', 'LOG_FG', 'SURFACE', 'SURFACE_HI', 'SCROLL', 'FIELD', 'DEEP', 'MENU_BG', 'TIP_BG',
                  'TIP_HOVER', 'TIP_FG', 'TIP_BODY', 'ON_ACCENT', 'BTN_LABEL', 'TITLE_SHADOW', 'LOG_WARN',
                  'LOG_GOOD', 'LOG_INFO', 'LOG_DIM', 'HIGHLIGHT', 'GLINT', 'GLOW', 'FRAME')

def _make_roles_distinct():
    """Two roles that ended up with the very same color (white text and a white rim in the high contrast
    themes, say) are told apart by one invisible step in the blue channel, so a theme switch on the open
    window always knows which role a widget's color belongs to."""
    g = globals()
    seen = set()
    for name in _PALETTE_NAMES:
        if name == 'LOG_BG':
            continue                                  # the log shares the sunken-box color on purpose
        value = str(g[name]).lower()
        if len(value) != 7 or not value.startswith('#'):
            continue
        r, gr, b = _rgb(value)
        step = 0
        while value in seen:                          # try b+1, b-1, b+2, b-2 ... until one is free
            step += 1
            nb = b + (step + 1) // 2 * (1 if step % 2 else -1)
            value = _hex((r, gr, min(255, max(0, nb))))
            if step > 600:
                break
        seen.add(value)
        g[name] = value
    g['LOG_BG'] = g['INSET']


# the color options of plain Tk widgets (and of menu entries)
_COLOR_OPTIONS = ('bg', 'background', 'fg', 'foreground', 'activebackground', 'activeforeground',
                  'highlightbackground', 'highlightcolor', 'insertbackground', 'selectbackground',
                  'selectforeground', 'disabledforeground', 'disabledbackground', 'readonlybackground',
                  'troughcolor', 'selectcolor')


def _recolor(widget, mapping):
    """Gives a plain Tk widget the new color for every color option that still has an old palette color."""
    if isinstance(widget, ttk.Widget):
        return                                  # ttk widgets follow their styles
    before = {}
    for option in _COLOR_OPTIONS:                 # read every old color first: 'fg' and 'foreground' are the same
        try:                                      # option, and a color must never be changed twice
            before[option] = str(widget.cget(option)).lower()
        except Exception:
            continue
    for option, current in before.items():
        new = mapping.get(current)
        if new:
            try:
                tk.Misc.configure(widget, **{option: new})
            except Exception:
                pass
    if isinstance(widget, tk.Menu):
        try:
            last = widget.index('end')
        except Exception:
            last = None
        for i in range(0 if last is not None else 1, (last or -1) + 1):
            for option in ('background', 'foreground', 'activebackground', 'activeforeground', 'selectcolor'):
                try:
                    new = mapping.get(str(widget.entrycget(i, option)).lower())
                except Exception:
                    continue
                if new:
                    try:
                        widget.entryconfigure(i, **{option: new})
                    except Exception:
                        pass


def _walk(widget, mapping):
    _recolor(widget, mapping)
    redraw = getattr(widget, 'retheme', None)
    if callable(redraw):
        try:
            redraw()
        except Exception as e:
            print(f'[!] Theme: could not redraw {widget.winfo_class()}: {e}')
    for child in list(widget.winfo_children()):    # after the redraw: it may have made new children
        _walk(child, mapping)


def retheme(root, name):
    """Switches the open window to theme NAME: every color is changed in place, nothing is rebuilt, so the
    lists, the log and the running numbers stay as they are."""
    if name not in THEMES:
        return False
    snapshot = lambda: {n: globals()[n] for n in _PALETTE_NAMES}
    old = snapshot()
    apply_palette(name)
    new = snapshot()
    mapping = {}
    for key, value in old.items():
        if str(value).lower() != str(new[key]).lower():
            mapping.setdefault(str(value).lower(), new[key])
    apply_theme(root)
    _walk(root, mapping)
    root.update_idletasks()
    return True


apply_palette(_saved_theme())          # the saved theme is active from the moment this module is imported
