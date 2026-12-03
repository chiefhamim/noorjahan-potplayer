"""Noorjahan skin for PotPlayer — generator.

Starts from PotPlayer's own Default.dsf (layout XML + sprite sheets) and rebuilds it:
  1. every sprite sheet is repainted: Default's greys -> Noorjahan warm stone ramp,
     Default's blue/yellow highlights -> copper-patina teal;
  2. (later stages) toolbar buttons redrawn with Fluent icons in per-icon colours,
     the bottom bar re-laid out with centred transport.

Usage:  python build.py              -> dist/Noorjahan Dark.dsf, dist/Noorjahan Light.dsf
"""
import colorsys, os, re, shutil, zipfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).parent
import sys; sys.path.insert(0, str(HERE))
SRC = HERE / "src" / "default"          # unpacked Default.dsf (read-only reference)
# PotPlayer's Default skin is not redistributed here: the build unpacks it from your own PotPlayer install.
DEFAULT_DSF = [Path(os.environ["POTPLAYER_DEFAULT_DSF"])] if os.environ.get("POTPLAYER_DEFAULT_DSF") else [
    Path(os.environ.get(v, d)) / "DAUM" / "PotPlayer" / "Skins" / "Default.dsf"
    for v, d in (("ProgramFiles", "C:/Program Files"), ("ProgramFiles(x86)", "C:/Program Files (x86)"))]


def ensure_default():
    if (SRC / "Main.png").exists():
        return
    for dsf in DEFAULT_DSF:
        if dsf.is_file():
            SRC.mkdir(parents=True, exist_ok=True)
            zipfile.ZipFile(dsf).extractall(SRC)
            print("unpacked", dsf, "->", SRC)
            return
    raise SystemExit("PotPlayer's Default.dsf not found. Install PotPlayer, or set POTPLAYER_DEFAULT_DSF to its path.")
DIST = HERE / "dist"
BUILD = HERE / "build"

KEY = (255, 0, 255)                       # Default uses magenta as a colour key in BMPs


def hx(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


# Luminance ramps: Default's grey level (0..1) -> Noorjahan colour.
RAMPS = {
    "Dark": [(0.00, "#0B0B0A"), (0.07, "#111110"), (0.11, "#191918"), (0.16, "#201F1E"),
             (0.24, "#2B2A28"), (0.34, "#3B3937"), (0.52, "#938D85"), (0.75, "#C3BEB6"),
             (1.00, "#F3F1ED")],
    # Light inverts the level first, so Default's dark surfaces become light ones
    "Light": [(0.00, "#1B1A18"), (0.25, "#55514C"), (0.48, "#8A857E"), (0.66, "#C9C4BD"),
              (0.76, "#DEDAD5"), (0.84, "#ECEAE7"), (0.90, "#F4F2EF"), (0.95, "#FBFAF9"),
              (1.00, "#FFFFFF")],
}
ACCENT = {"Dark": ("#1D786B", "#52C3AF", "#9BE3D6"), "Light": ("#0F4F46", "#1D786B", "#52C3AF")}


def ramp(stops, x):
    x = min(max(x, 0.0), 1.0)
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if x <= b:
            t = 0 if b == a else (x - a) / (b - a)
            ca, cb = hx(ca), hx(cb)
            return tuple(round(ca[i] + (cb[i] - ca[i]) * t) for i in range(3))
    return hx(stops[-1][1])


def build_lut(mode, invert):
    """Precompute grey and accent lookups for 256 levels. `invert` flips lightness: needed when the
    source sheet was drawn for the opposite mode (dark sheet -> Light, light sheet -> Dark)."""
    stops = RAMPS[mode]
    grey = [ramp(stops, (1 - l / 255) if invert else (l / 255)) for l in range(256)]
    lo, mid, hi = (hx(c) for c in ACCENT[mode])
    acc = []
    for l in range(256):
        t = l / 255
        a, b, u = (lo, mid, t / 0.5) if t < 0.5 else (mid, hi, (t - 0.5) / 0.5)
        acc.append(tuple(round(a[i] + (b[i] - a[i]) * u) for i in range(3)))
    return grey, acc


# overrides where mean luminance misleads (light icons drawn for dark panels)
SHEET_IS_LIGHT = {"Slider.png": False}
DIALOG_SHEETS = {"ScrollBar.bmp"}


def sheet_is_light(img):
    """Was this sheet drawn for a light UI? Mean luminance of its opaque, non-key pixels."""
    px = img.convert("RGBA").getdata()
    tot = n = 0
    for i, (r, g, b, a) in enumerate(px):
        if i % 7 or a < 200 or (r, g, b) == KEY:
            continue
        tot += 0.2126 * r + 0.7152 * g + 0.0722 * b
        n += 1
    return n and tot / n > 140


def repaint(img, mode, lut):
    grey, acc = lut
    img = img.convert("RGBA")
    px = img.load()
    w, h = img.size
    cache = {}
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0 or (r, g, b) == KEY:
                continue
            k = (r, g, b)
            out = cache.get(k)
            if out is None:
                hh, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
                lum = round(0.2126 * r + 0.7152 * g + 0.0722 * b)
                deg = hh * 360
                if s < 0.22 or v < 0.12:
                    out = grey[lum]
                elif 185 <= deg <= 260 or 35 <= deg <= 75:   # Default's blue + yellow highlights
                    out = acc[max(lum, 90) if mode == "Dark" else min(lum, 200)]
                else:                                          # reds, greens etc. keep their role, warmed
                    out = (r, g, b)
                cache[k] = out
            px[x, y] = (*out, a)
    return img


BOM = bytes([0xEF, 0xBB, 0xBF])


def build(mode):
    out = BUILD / mode
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(SRC, out)
    luts = {inv: build_lut(mode, inv) for inv in (False, True)}
    for f in sorted(out.iterdir()):
        if f.suffix.lower() not in (".png", ".bmp"):
            continue
        src = Image.open(f)
        light = SHEET_IS_LIGHT.get(f.name, None)
        light = sheet_is_light(src) if light is None else light
        lut = luts[(mode == "Light") != light]
        if f.name in DIALOG_SHEETS:      # dialog content is light in both modes (see patch_window)
            lut = build_lut("Light", not light)
        fmt = "PNG" if f.suffix.lower() == ".png" else "BMP"
        res = repaint(src, mode, lut)
        if fmt == "BMP":
            res = res.convert("RGB")
        res.save(f, format=fmt)
    # stage 2: our own sheet + re-laid-out bottom bar, Inter instead of Tahoma
    import sheet, layout
    import patch
    s, sw = sheet.make(mode)
    mw = patch.title_sheet(s)
    patch.dock_sheet(s)
    cpo = patch.cp_tab_sheet(s)
    patch.mini_sheet(s)
    s.im.save(out / "Noorjahan.png")
    psw = patch.patch_main(out / "Main.png", mode)
    patch.patch_playlist(out / "PlayList.png", mode)
    patch.patch_control(out / "Control.png", SRC / "Control.png", mode)
    patch.patch_window(out / "Window.png", SRC / "Window.png", mode)
    for name, fn in (("Logo.txt", lambda t: patch.popup_text(t, psw)),
                     ("TopCommon.txt", lambda t: patch.title_text(t, s, mw, sw)),
                     ("Top.txt", lambda t: patch.frame_text("Top.txt", s)),
                     ("BottomLeft.txt", lambda t: patch.frame_text("BottomLeft.txt", s)),
                     ("Right.txt", lambda t: patch.frame_text("Right.txt", s)),
                     ("SubCommon.txt", lambda t: patch.control_text(patch.playlist_text(t), s, sw, cpo)),
                     ("RightAttach.txt", lambda t: patch.attach_text(t, s, sw)),
                     ("VideoSkin.xml", lambda t: patch.videoskin_text(t, s)),
                     ("BottomAudio.txt", lambda t: patch.audio_text(t, s)),
                     ("AudioMini.xml", lambda t: patch.mini_text(t, s, sw))):
        f = out / name
        raw = f.read_bytes()
        bom = raw.startswith(BOM)
        t = raw.decode("utf-8-sig", errors="surrogateescape")
        f.write_bytes((BOM if bom else b"") + fn(t).encode("utf-8", errors="surrogateescape"))
    (out / "BottomVideo.txt").write_text(layout.bottom_video(s, sw), encoding="utf-8-sig")
    for f in out.glob("*.txt"):
        t = f.read_text(encoding="utf-8", errors="surrogateescape")
        t = t.replace("FontName='Tahoma'", "FontName='Inter'").replace("FontName='Arial'", "FontName='Inter'")
        if f.name == "BottomAudio.txt":    # Inter sets taller than Arial: keep the audio clock inside its band
            t = t.replace("FontName='Inter' FontSize='33'", "FontName='Inter' FontSize='27'").replace("FontName='Inter' FontSize='15'", "FontName='Inter' FontSize='13'")
        # fixed UI words -> Inter; labels that show file names/titles keep the system font (Bangla etc.)
        t = re.sub(r"<Label[^>]*Text='\$[^>]*>", lambda m: m.group(0).replace("FontName='#DEFAULT_UI_FONT'", "FontName='Inter'"), t)
        f.write_text(t, encoding="utf-8", errors="surrogateescape")
    DIST.mkdir(exist_ok=True)
    dsf = DIST / f"Noorjahan {mode}.dsf"
    with zipfile.ZipFile(dsf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(out.iterdir()):
            z.write(f, f.name)
    return dsf


if __name__ == "__main__":
    ensure_default()
    for m in ("Dark", "Light"):
        print("built", build(m))
