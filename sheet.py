"""Noorjahan.png: the skin's own sprite sheet (buttons, bars, sliders, swatches) and
the layout text that uses it. Every button = 4 states side by side:
normal | hover | pressed/on | disabled, each `w` pixels apart (PotPlayer's convention)."""
import io, re
from pathlib import Path

import resvg_py
from PIL import Image, ImageDraw

FLUENT = Path(__file__).parent / "fluent"

PAL = {
    "Dark": dict(canvas="#111110", card="#191918", field="#201F1E", line="#2B2A28", line2="#3B3937",
                 text="#F3F1ED", text2="#C3BEB6", text3="#938D85", accent="#52C3AF", on_accent="#04201B",
                 hover=(255, 255, 255, 18), press=(82, 195, 175, 38), track=(255, 255, 255, 36), buffer=(255, 255, 255, 72),
                 blue="#7AA5DA", green="#76C98E", amber="#E2B653", violet="#A796F0", copper="#EB9560", red="#F0705A", teal="#52C3AF"),
    "Light": dict(canvas="#ECEAE7", card="#FBFAF9", field="#F4F2EF", line="#DEDAD5", line2="#C9C4BD",
                  text="#1B1A18", text2="#55514C", text3="#8A857E", accent="#1D786B", on_accent="#FFFFFF",
                  hover=(27, 26, 24, 14), press=(29, 120, 107, 34), track=(27, 26, 24, 30), buffer=(27, 26, 24, 60),
                  blue="#3B6EA5", green="#3B8956", amber="#B0821A", violet="#6956AC", copper="#C0652A", red="#BF412E", teal="#1D786B"),
}

# CmdID key -> (fluent icon, colour role)
ICONS = {
    "open": ("folder_open", "amber"), "stop": ("stop", "red"), "prev": ("previous", "blue"), "next": ("next", "blue"),
    "repeat": ("arrow_repeat_all", "green"), "cc": ("closed_caption", "violet"), "audio": ("music_note_2", "copper"),
    "capture": ("camera", "amber"), "playlist": ("text_bullet_list_ltr", "teal"), "mute": ("speaker_2", "green"),
    "settings": ("settings", "violet"), "full": ("full_screen_maximize", "teal"),
    "pip": ("picture_in_picture", "blue"),
    # title bar (neutral chrome)
    "t_pin": ("pin", "text2"), "t_min": ("subtract", "text2"), "t_max": ("maximize", "text2"),
    "t_restore": ("square_multiple", "text2"), "t_full": ("full_screen_maximize", "text2"), "t_close": ("dismiss", "text2"),
}


def rgba(c, a=255):
    if isinstance(c, tuple):
        return c
    return (int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16), a)


def shape(im, kind, box, fill=None, outline=None, width=1, r=0, S=4):
    """Anti-aliased rounded rect / ellipse: draw at S x, box-downsample, composite."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0 + 1, y1 - y0 + 1
    base = rgba(fill if fill is not None else outline)
    big = Image.new("RGBA", (w * S, h * S), (*base[:3], 0))
    d = ImageDraw.Draw(big)
    b = (0, 0, w * S - 1, h * S - 1)
    kw = dict(fill=rgba(fill) if fill is not None else None, outline=rgba(outline) if outline is not None else None, width=width * S)
    if kind == "ellipse":
        d.ellipse(b, **kw)
    else:
        d.rounded_rectangle(b, r * S, **kw)
    im.alpha_composite(big.resize((w, h), Image.BOX), (x0, y0))


def svg_icon(name, colour, size, kind="regular"):
    for s in ((16, 20, 24) if size <= 16 else (24, 20)):
        p = FLUENT / f"{name}_{s}_{kind}.svg"
        if p.exists():
            svg = p.read_text(encoding="utf-8").replace('fill="#212121"', f'fill="{colour}"')
            svg = re.sub(r'<svg ', f'<svg fill="{colour}" ', svg, count=1)
            png = resvg_py.svg_to_bytes(svg_string=svg, width=size, height=size)
            return Image.open(io.BytesIO(bytes(png))).convert("RGBA")
    raise FileNotFoundError(name)


def fade(img, k):
    r, g, b, a = img.split()
    return Image.merge("RGBA", (r, g, b, a.point(lambda v: int(v * k))))


class Sheet:
    def __init__(self, mode, w=1024, h=768):
        self.mode, self.p = mode, PAL[mode]
        self.im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.x = self.y = 0
        self.rowh = 0
        self.at = {}

    def alloc(self, key, w, h):
        if self.x + w > self.im.width:
            self.x, self.y, self.rowh = 0, self.y + self.rowh + 2, 0
        pos = (self.x, self.y)
        self.x += w + 2
        self.rowh = max(self.rowh, h)
        self.at[key] = pos
        return pos

    def wash(self, box, fill, r=8):
        shape(self.im, "rect", box, fill=fill, r=r)

    def button(self, key, cw=36, ch=40, icon=None, size=20, pad=2, on_icon=None):
        """4-state cell strip for a normal icon button. on_icon: (name, role) drawn in the 3rd (on/pressed)
        cell instead, e.g. the crossed speaker PotPlayer shows while muted."""
        name, role = ICONS[key] if icon is None else icon
        col = self.p[role]
        x0, y0 = self.alloc(key, cw * 4, ch)
        g = svg_icon(name, col, size)
        g_on = svg_icon(on_icon[0], self.p[on_icon[1]], size) if on_icon else g
        bw = min(cw - pad * 2, 32)
        for i in range(4):
            cx = x0 + i * cw
            box = (cx + (cw - bw) // 2, y0 + (ch - bw) // 2, cx + (cw + bw) // 2 - 1, y0 + (ch + bw) // 2 - 1)
            if i == 1:
                self.wash(box, self.p["hover"])
            if i == 2 and not on_icon:   # a state glyph (muted) needs no tile behind it
                self.wash(box, self.p["press"])
            gi = fade(g, .38) if i == 3 else g_on if i == 2 else g
            self.im.alpha_composite(gi, (cx + (cw - size) // 2, y0 + (ch - size) // 2))
        return x0, y0

    def play(self, key, icon, cw=44, ch=40, d=34):   # cw = layout.PLAY_W
        x0, y0 = self.alloc(key, cw * 4, ch)
        acc = rgba(self.p["accent"])
        for i in range(4):
            cx = x0 + i * cw
            box = (cx + (cw - d) // 2, y0 + (ch - d) // 2, cx + (cw + d) // 2 - 1, y0 + (ch + d) // 2 - 1)
            c = acc
            if i == 1:   # hover: soft halo
                shape(self.im, "ellipse", (box[0] - 3, box[1] - 3, box[2] + 3, box[3] + 3), fill=(*acc[:3], 55))
            if i == 2:
                c = tuple(int(v * .85) for v in acc[:3]) + (255,)
            if i == 3:
                c = (*acc[:3], 90)
            shape(self.im, "ellipse", box, fill=c)
            g = svg_icon(icon, self.p["on_accent"], 20, "regular" if icon == "pause" else "filled")
            self.im.alpha_composite(g, (cx + (cw - 20) // 2 + (1 if icon == "play" else 0), y0 + (ch - 20) // 2))
        return x0, y0

    def bar(self, key, w, h, fill, top_line=None):
        x0, y0 = self.alloc(key, w, h)
        d = ImageDraw.Draw(self.im)
        d.rectangle((x0, y0, x0 + w - 1, y0 + h - 1), fill=rgba(fill))
        if top_line:
            d.line((x0, y0, x0 + w - 1, y0), fill=rgba(top_line))
        return x0, y0

    def track(self, key, w, h, colour, th=4, top=None):
        """top: rows above the bar. PotPlayer draws the thumb from the slider's top edge (not centred),
        so a bar under a thumb shorter than the slider must sit at (thumb_h - th) / 2."""
        x0, y0 = self.alloc(key, w, h)
        ty = y0 + ((h - th) // 2 if top is None else top)
        shape(self.im, "rect", (x0, ty, x0 + w - 1, ty + th - 1), fill=colour, r=th // 2)
        return x0, y0

    def thumb(self, key, s, colour, ring):
        """Slider thumb: PotPlayer reads 4 states side by side, `s` apart (normal | hover | pressed/drag | disabled).
        A single cell made hover/drag show the neighbouring sprite."""
        x0, y0 = self.alloc(key, s * 4, s)
        c = rgba(colour)
        lift = lambda k: tuple(round(v + (255 - v) * k) for v in c[:3]) + (255,)
        sink = lambda k: tuple(round(v * (1 - k)) for v in c[:3]) + (255,)
        for i, fill in enumerate((c, lift(.18), sink(.12), (*c[:3], 110))):
            cx = x0 + i * s
            solid = rgba(ring) == c          # solid thumb (volume): the whole disc takes the state colour
            shape(self.im, "ellipse", (cx, y0, cx + s - 1, y0 + s - 1), fill=fill if solid else ring if i != 3 else (*rgba(ring)[:3], 110))
            shape(self.im, "ellipse", (cx + 3, y0 + 3, cx + s - 4, y0 + s - 4), fill=fill)
        return x0, y0

    def marker(self, key, w, h, colour):
        x0, y0 = self.alloc(key, w, h)
        ImageDraw.Draw(self.im).rectangle((x0 + w // 2 - 1, y0 + 2, x0 + w // 2, y0 + h - 3), fill=rgba(colour))
        return x0, y0

    def swatch(self, key, colour):
        x0, y0 = self.alloc(key, 4, 4)
        ImageDraw.Draw(self.im).rectangle((x0, y0, x0 + 3, y0 + 3), fill=rgba(colour))
        return x0 + 1, y0 + 1


# vertical rhythm shared by sheet + layout (Figma C, 1280x760 frame)
TITLE_H = 33          # + 3px frame = 36
SEEK_H, ROW_H, FOOT_H = 22, 40, 0   # = Default's bottom bar (seek 22 + buttons 40)
VOL_W = 96
PLAY_W = 44


def make(mode):
    s = Sheet(mode)
    p = s.p
    for k in ("open", "stop", "prev", "next", "repeat", "cc", "audio", "capture", "pip", "playlist", "settings", "full"):
        s.button(k)
    s.button("mute", on_icon=("speaker_mute", "red"))   # PotPlayer draws the 3rd cell while muted
    s.button("mute_off", icon=("speaker_mute", "text3"))
    s.play("play", "play")
    s.play("pause", "pause")
    s.bar("bar_buttons", 64, ROW_H, p["card"])
    s.bar("canvas", 16, 16, p["canvas"])
    s.bar("bar_seek", 64, SEEK_H, p["card"], top_line=p["line"])
    s.track("seek_back", 100, 16, p["track"], th=3)
    s.track("seek_fill", 100, 16, p["accent"], th=3)
    s.track("seek_alt", 100, 16, p["buffer"], th=3)
    s.thumb("seek_thumb", 14, p["accent"], p["card"])
    # stream chip: outlined pill, 4 identical states (button is Enabled='0' -> disabled state)
    x0, y0 = s.alloc("chip", 40 * 4, 20)
    for i in range(4):
        shape(s.im, "rect", (x0 + i * 40, y0, x0 + i * 40 + 39, y0 + 19), fill=p["card"], outline=p["line2"], width=1, r=5)
    # volume (Figma B): 96px track, 4px tall; solid 12px thumb, no ring
    s.track("vol_back", VOL_W, 16, p["track"], th=4, top=4)   # centred on the 12px thumb
    s.track("vol_fill", VOL_W, 16, p["text2"], th=4, top=4)
    s.thumb("vol_thumb", 12, p["text"], p["text"])
    for k, c in (("rep_a", p["amber"]), ("rep_b", p["amber"]), ("seamless", p["blue"]), ("advert", p["red"])):
        s.marker(k, 6, 16, c)
    # chapter / bookmark marks: a 2px break in the track (Figma C), not a coloured tick
    x0, y0 = s.alloc("bookmark", 6, 16)
    ImageDraw.Draw(s.im).rectangle((x0 + 2, y0 + 5, x0 + 3, y0 + 10), fill=rgba(p["card"]))
    # title bar background (card, hairline at the bottom)
    s.bar("title_bg", 64, TITLE_H, p["card"])
    ImageDraw.Draw(s.im).line((s.at["title_bg"][0], s.at["title_bg"][1] + TITLE_H - 1, s.at["title_bg"][0] + 63, s.at["title_bg"][1] + TITLE_H - 1), fill=rgba(p["line"]))
    # window frame, 3px: outer 1px edge, inner rows follow what they border (title/canvas/bottom panel)
    d = ImageDraw.Draw(s.im)
    edge = rgba(p["line"])
    H = 160
    for side in ("frame_l", "frame_r"):
        x0, y0 = s.alloc(side, 3, H)
        for y in range(H):
            if y < TITLE_H - 1:
                c = rgba(p["card"])
            elif y == TITLE_H - 1 or y == H - (SEEK_H + ROW_H + FOOT_H):
                c = rgba(p["line"])
            elif y < H - (SEEK_H + ROW_H + FOOT_H):
                c = rgba(p["canvas"])
            else:
                c = rgba(p["card"])
            d.line((x0, y0 + y, x0 + 2, y0 + y), fill=c)
        ex = x0 if side == "frame_l" else x0 + 2
        d.line((ex, y0, ex, y0 + H - 1), fill=edge)
    for side in ("frame_t", "frame_b"):
        x0, y0 = s.alloc(side, 8, 3)
        d.rectangle((x0, y0, x0 + 7, y0 + 2), fill=rgba(p["card"]))
        ey = y0 if side == "frame_t" else y0 + 2
        d.line((x0, ey, x0 + 7, ey), fill=edge)
        d.line((x0, y0, x0, y0 + 2), fill=edge)
        d.line((x0 + 7, y0, x0 + 7, y0 + 2), fill=edge)
    sw = {k: s.swatch("c_" + k, p[k]) for k in ("text", "text2", "text3", "accent", "on_accent")}
    return s, sw
