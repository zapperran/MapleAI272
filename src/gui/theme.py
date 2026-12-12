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
    glint_c = np.array((226, 84, 74), np.float32)               # a red-orange glint, so the reds stay deep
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


def panel_image(w, h, radius=20, header=46):
    """The smoked-glass panel (flat body, darker header strip, rim). About 5x cheaper than crystal_array."""
    key = ('p', w, h, radius, header)
    if key in _images:
        return _images[key]
    if len([k for k in _images if k[0] == 'p']) >= _PANEL_CACHE_MAX:      # keep the cache bounded
        for k in [k for k in _images if k[0] == 'p'][:10]:
            del _images[k]
    W, H = w * S, h * S
    body = Image.new('RGBA', (W, H), _rgb(CARD) + (255,))
    top, bot = np.array(_rgb(mix(CARD, RUBY, 0.06)), np.float32), np.array(_rgb(CARD), np.float32)
    n = min(header * S, H)
    f = np.linspace(1, 0, n, dtype=np.float32)[:, None, None]
    strip = np.broadcast_to((bot * (1 - f) + top * f).astype(np.uint8), (n, W, 3))
    body.paste(Image.fromarray(np.ascontiguousarray(strip), 'RGB'), (0, 0))
    mask = Image.new('L', (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W - 1, H - 1), radius=radius * S, fill=255)
    ring = Image.new('L', (W, H), 0)
    ImageDraw.Draw(ring).rounded_rectangle((0, 0, W - 1, H - 1), radius=radius * S, outline=255,
                                           width=max(2, int(1.2 * S)))
    rim = Image.new('RGBA', (W, H), _rgb(lighten(RIM, 0.2)) + (255,))
    body.paste(rim, (0, 0), ring)
    # a soft glint along the middle of the top and bottom edges, like the glass buttons
    gl = Image.new('RGBA', (W, H), _rgb(lighten(RIM, 0.8)) + (255,))
    gm = np.zeros((H, W), np.float32)
    yy = np.arange(min(8 * S, H), dtype=np.float32)
    prof = np.exp(-(yy / (1.8 * S)) ** 2)[:, None] * _ramp(W)[None, :]
    gm[:len(yy)] += prof
    gm[H - len(yy):] += prof[::-1] * 0.85
    glint = Image.fromarray((np.clip(gm, 0, 1) * 255).astype(np.uint8), 'L')
    from PIL import ImageChops
    body.paste(gl, (0, 0), ImageChops.multiply(glint, ring))
    body.putalpha(mask)
    photo = ImageTk.PhotoImage(body.resize((w, h), Image.LANCZOS))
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


# ---- widgets -------------------------------------------------------------------------------------
class CrystalButton(tk.Canvas):
    """A ruby-glass button. Only used for things that do something.

    kinds: primary (bright ruby), dark (deep ruby), soft (smoked glass), success (green)."""

    KINDS = {}                # filled in by apply_palette() from the active theme

    def __init__(self, parent, text='', command=None, kind='primary', width=None, height=34,
                 size=10, **kwargs):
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
        glow = None if smoked or self._state == 'disabled' else (140, 8, 22, 110)
        img = crystal_image(self._bw, self._bh + 3, top, bottom, rim, radius=self._bh / 2,
                            sheen=0.5 if smoked else 1.0, smoked=smoked, shadow=not self._down, glow=glow)
        self.create_image(0, 0, image=img, anchor='nw')
        y = self._bh / 2 + (1 if self._down else 0)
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


BubbleButton = CrystalButton          # (old name)


class PillLabel(tk.Canvas):
    """The glass title bubble of a panel. A label, not a button."""

    def __init__(self, parent, text, index=None, **kwargs):
        if index is None:
            index = TITLE_BY_NAME.get(text, 0)
        top, bottom, rim = TITLE_REDS[index % len(TITLE_REDS)]
        label = heading_image(text, 16, BTN_LABEL, shadow=darken(bottom, 0.5))       # Bubblegum Sans
        font = bold_font(10)
        w, h = (label.width() if label else font.measure(text)) + 54, 28
        super().__init__(parent, width=w, height=h + 3, bg=bg_of(parent), bd=0, highlightthickness=0, **kwargs)
        self._label = label                                   # keep a reference so Tk does not drop it
        self.create_image(0, 0, image=crystal_image(w, h + 3, top, bottom, rim, radius=h / 2), anchor='nw')
        if label:
            self.create_image(w / 2, h / 2 + 1, image=label)
        else:
            self.create_text(w / 2, h / 2 + 1, text=text, font=font, fill=darken(bottom, 0.5))
            self.create_text(w / 2, h / 2, text=text, font=font, fill=BTN_LABEL)


class StatusChip(tk.Canvas):
    """A small glass light with a label, e.g. RUNNING / STOPPED. A status, not a button."""

    KINDS = {}                # filled in by apply_palette() from the active theme

    def __init__(self, parent, text='', kind='off', width=130, **kwargs):
        self._bw, self._bh = width, 30
        self._font = bold_font(9)
        super().__init__(parent, width=width, height=33, bg=bg_of(parent), bd=0, highlightthickness=0, **kwargs)
        self.set(text, kind)

    def set(self, text, kind):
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
        toggle_w = max(66, font.measure(self.toggle[0]) + 28) if self.toggle else 0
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
            b = CrystalButton(self, self.toggle[0], kind='dark' if self.toggle_on else 'soft',
                              width=toggle_w, height=24, size=9)
            b.configure(command=self.toggle[1])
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

    def set_toggle(self, on):
        """Lights the toggle button up (deep ruby) while it is on."""
        self.toggle_on = bool(on)
        if self.toggle_button is not None:
            self.toggle_button.configure(kind='dark' if on else 'soft')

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

    def __init__(self, parent, name, **kwargs):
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
        self._title = PillLabel(self, name, index=self._index)
        self._place_title()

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
        self._img = panel_image(self._size[0], self._size[1])
        self._bg.itemconfigure(self._item, image=self._img)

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
        self.create_text(size / 2, size / 2 + 0.5, text='i', fill=TIP_FG, font=bold_font(9))
        self.bind('<Enter>', self._enter)
        self.bind('<Leave>', self._leave)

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
        # dark mode, caption (black), border (deep red) and caption text; colors are 0x00BBGGRR
        for attr, value in ((20, 1), (19, 1), (35, 0x000000), (34, 0x2B18D3), (36, 0xE4E6F2)):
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
        log_fg='#F3D4D0', log_warn='#FFC857', log_good='#7BE0A4', log_info='#F28B82', log_dim='#A68A88',
        kinds=dict(primary=('#B3162A', '#580811', '#B43B48', 'white', False),
                   dark=('#7C0F1B', '#2C0409', '#8A2230', 'white', False),
                   soft=('#240F12', '#0F0607', '#5A1F27', '#F0D6D2', True)),
        off_fg='#E9CDCA',
        titles=[('#B3182A', '#5E0A14', '#2A0509'), ('#A01323', '#500811', '#240408'),
                ('#C21F30', '#6B0B17', '#300509'), ('#8F1020', '#430710', '#1D0306'),
                ('#7A0D1A', '#380509', '#170205')]),
    'Tokyo Night': dict(
        bg='#0f1017', card='#1a1b26', inset='#12131c', border='#292e42', rim='#3d59a1',
        accent='#3d59a1', accent_light='#7aa2f7', text='#c0caf5', muted='#8089b3'),
    'Catppuccin': dict(
        bg='#0b0b12', card='#181825', inset='#11111b', border='#313244', rim='#6c5aa8',
        accent='#7b5fc4', accent_light='#cba6f7', text='#cdd6f4', muted='#9399b2'),
    'Dracula': dict(
        bg='#16171e', card='#282a36', inset='#1d1e27', border='#44475a', rim='#6272a4',
        accent='#7e57c9', accent_light='#bd93f9', text='#f8f8f2', muted='#a6aed0'),
    'Nord': dict(
        bg='#1c2028', card='#2e3440', inset='#232831', border='#3b4252', rim='#5e81ac',
        accent='#4c6f99', accent_light='#88c0d0', text='#eceff4', muted='#a9b4c6'),
    'Gruvbox': dict(
        bg='#141617', card='#282828', inset='#1d2021', border='#3c3836', rim='#7c6f64',
        accent='#b4531a', accent_light='#fe8019', text='#ebdbb2', muted='#a89984'),
    'Rose Pine': dict(
        bg='#0f0d17', card='#191724', inset='#13111c', border='#26233a', rim='#6e6a86',
        accent='#a8496a', accent_light='#ebbcba', text='#e0def4', muted='#a09cb8'),
    'Synthwave': dict(
        bg='#120d1a', card='#241b2f', inset='#1a1324', border='#3a2c52', rim='#8a3fa8',
        accent='#c42d92', accent_light='#ff7edb', text='#f6e7ff', muted='#bba6d8'),
    'Ocean': dict(
        bg='#02060b', card='#08111a', inset='#040a10', border='#12283a', rim='#1f6a8c',
        accent='#0d7aa3', accent_light='#4cc9f0', text='#e2f1f8', muted='#90b3c6'),
    'Amethyst': dict(
        bg='#050308', card='#0d0813', inset='#07040b', border='#261640', rim='#6a35ad',
        accent='#7a2fd0', accent_light='#b987ff', text='#efe7fa', muted='#ad9dc8'),
    'Graphite': dict(
        bg='#0a0b0d', card='#16181c', inset='#101215', border='#2a2e35', rim='#5b6471',
        accent='#4f5b6b', accent_light='#9fb3c8', text='#e6e9ee', muted='#98a1ad'),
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
    titles = p.get('titles') or [(_scaled(acc, r), darken(_scaled(acc, r), 0.54), darken(_scaled(acc, r), 0.8))
                                 for r in ratios]
    out['titles'] = titles
    out['btn_label'] = d('btn_label', _readable_on(*[t[0] for t in titles], *[t[1] for t in titles]))
    return out


def apply_palette(name):
    """Makes `name` the active theme. Must run before any widget is created."""
    global BG, CARD, INSET, BORDER, RIM, RUBY, RUBY_LIGHT, RUBY_DARK, TEXT, WINE, MUTED, LOG_BG, LOG_FG
    global SURFACE, SURFACE_HI, SCROLL, FIELD, DEEP, MENU_BG, TIP_BG, TIP_HOVER, TIP_FG, TIP_BODY
    global ON_ACCENT, BTN_LABEL, TITLE_SHADOW, LOG_WARN, LOG_GOOD, LOG_INFO, LOG_DIM, HIGHLIGHT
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
    TITLE_REDS[:] = p['titles']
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


apply_palette(_saved_theme())
