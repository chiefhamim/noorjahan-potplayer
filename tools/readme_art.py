"""README artwork: banner, coloured section headings (SVG, light + dark) and the gallery shots.
Inputs are raw window captures in _media/gal (not in the repo). Run: python tools/readme_art.py"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

ROOT = Path(__file__).resolve().parent.parent
GAL = ROOT / "_media" / "gal"
OUT = ROOT / ".github" / "assets"
INTER_SB = ROOT / "fonts" / "Inter_18pt-SemiBold.ttf"
INTER_MD = ROOT / "fonts" / "Inter_18pt-Medium.ttf"
INTER_RG = ROOT / "fonts" / "Inter_18pt-Regular.ttf"
SCRIPT = Path(r"C:\Windows\Fonts\georgiaz.ttf")      # bold italic for the byline, as on the qBittorrent banner

# ---- headings: text drawn as SVG paths so GitHub shows Inter without a web font -----------------------------
HEADINGS = {   # name: (text, light colour, dark colour)
    "what-it-changes": ("What it changes", "#17695E", "#6FC9B8"),
    "gallery":         ("Gallery",         "#2F5E92", "#8DB4E4"),
    "install":         ("Install",         "#2E7046", "#86C79A"),
    "known-limits":    ("Known limits",    "#9A5B12", "#E5B76A"),
    "build":           ("Build from source", "#6B4FA0", "#B9A3E8"),
    "credits":         ("Credits",         "#C0652A", "#E8A06A"),
    "license":         ("License",         "#55514C", "#B8B2AA"),
}
def heading_svg(text, colour, size=26, h=31):
    f = TTFont(INTER_SB); gs = f.getGlyphSet(); cmap = f.getBestCmap(); hmtx = f["hmtx"]
    s = size / f["head"].unitsPerEm; base = h * 0.80; x = 1.0; paths = []
    for ch in text:
        g = cmap[ord(ch)]
        pen = SVGPathPen(gs); gs[g].draw(TransformPen(pen, (s, 0, 0, -s, x, base)))
        if pen.getCommands(): paths.append(pen.getCommands())
        x += hmtx[g][0] * s
    w = int(x + 2)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
            f'aria-label="{text}"><path fill="{colour}" d="{" ".join(paths)}"/></svg>\n')

# ---- shots: rounded corners + soft shadow on transparency, so they sit on GitHub's light or dark page -----------
def shot(src, dst, pad=36, r=14):
    im = Image.open(src).convert("RGBA")
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), r, fill=255)
    c = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("L", c.size, 0); ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 8, pad + im.width, pad + im.height + 8), r, fill=90)
    c.putalpha(sh.filter(ImageFilter.GaussianBlur(14)))
    c.paste(im, (pad, pad), m); c.save(dst, optimize=True)

# ---- banner ------------------------------------------------------------------------------------------------
def banner(dst, W=2400, H=840):
    b = Image.new("RGB", (W, H)); d = ImageDraw.Draw(b)
    for y in range(H):                                     # near-black with a faint teal glow, like the qBt banner
        t = y / H; d.line([(0, y), (W, y)], fill=(int(20 - 6 * t), int(22 - 4 * t), int(22 - 5 * t)))
    glow = Image.new("RGB", (W, H), (0, 0, 0)); ImageDraw.Draw(glow).ellipse((1300, -300, 2700, 1100), fill=(18, 70, 62))
    b = Image.blend(b, Image.composite(glow, b, glow.convert("L").point(lambda v: 255 if v else 0)).filter(ImageFilter.GaussianBlur(220)), 0.55)
    b = b.convert("RGBA")
    def window(p, w, xy):
        nonlocal b
        im = Image.open(p).convert("RGBA"); im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), 16, fill=255)
        sh = Image.new("RGBA", b.size, (0, 0, 0, 0)); x, y = xy
        ImageDraw.Draw(sh).rounded_rectangle((x - 10, y + 6, x + im.width + 10, y + im.height + 40), 24, fill=(0, 0, 0, 170))
        b = Image.alpha_composite(b, sh.filter(ImageFilter.GaussianBlur(30))); b.paste(im, (x, y), m)
    window(GAL / "Light-cp-0.png", 1060, (1340, 70))     # Light peeks out behind
    window(GAL / "Dark-cp-0.png", 1060, (1200, 250))      # Dark in front, whole window incl. the coloured bar
    d = ImageDraw.Draw(b)
    d.text((140, 330), "Noorjahan", font=ImageFont.truetype(str(INTER_SB), 176), fill=(242, 240, 236), anchor="ls")
    f2 = ImageFont.truetype(str(INTER_RG), 44); x = 146
    d.text((x, 420), "for PotPlayer by ", font=f2, fill=(160, 156, 150), anchor="ls")
    x += d.textlength("for PotPlayer by ", font=f2)
    d.text((x, 420), "chiefhamim", font=ImageFont.truetype(str(SCRIPT), 50), fill=(245, 184, 46), anchor="ls")
    d.text((146, 520), "A calm, colourful skin in Dark and Light.", font=ImageFont.truetype(str(INTER_RG), 52), fill=(226, 222, 216), anchor="ls")
    fp = ImageFont.truetype(str(INTER_MD), 44); label = "Download v1.0.0  \u2192"
    tw = d.textlength(label, font=fp)
    d.rounded_rectangle((146, 600, 146 + tw + 80, 700), 18, fill=(245, 184, 46))
    d.text((186, 652), label, font=fp, fill=(24, 22, 20), anchor="lm")
    b.convert("RGB").save(dst, optimize=True)

if __name__ == "__main__":
    (OUT / "headings").mkdir(parents=True, exist_ok=True); (OUT / "gallery").mkdir(exist_ok=True)
    for k, (t, cl, cd) in HEADINGS.items():
        (OUT / "headings" / f"{k}-light.svg").write_text(heading_svg(t, cl), encoding="utf-8")
        (OUT / "headings" / f"{k}-dark.svg").write_text(heading_svg(t, cd), encoding="utf-8")
    banner(OUT / "banner.png")
    for src, dst in [("../idle-Dark-c.png", "01-main-dark"), ("../idle-Light-c.png", "02-main-light"),
                     ("Dark-cp-0.png", "03-playlist-dark"), ("Light-cp-0.png", "04-playlist-light"),
                     ("Dark-cp-1.png", "05-panel-dark"), ("Light-cp-1.png", "06-panel-light"),
                     ("../idle-menu.png", "07-menu")]:
        shot(GAL / src, OUT / "gallery" / f"{dst}.png")
    print("ok")
