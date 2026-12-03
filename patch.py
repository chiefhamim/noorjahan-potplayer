"""Stage 3: redraw specific regions of Default's sheets (after the v0 repaint) and
rewrite the include files that point at them: title bar, right-click menu, playlist."""
import re
from PIL import Image, ImageDraw, ImageFont

from sheet import PAL, rgba, svg_icon, fade, shape

from pathlib import Path
FONTS = Path(__file__).parent / "fonts"          # bundled Inter (OFL): the build runs on any PC
INTER_SB = str(FONTS / "Inter_18pt-SemiBold.ttf")
INTER_MD = str(FONTS / "Inter_18pt-Medium.ttf")
INTER_RG = str(FONTS / "Inter_18pt-Regular.ttf")


def mix(a, b, t):
    a, b = rgba(a), rgba(b)
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)


def clear(im, box):
    ImageDraw.Draw(im).rectangle(box, fill=(0, 0, 0, 0))


def over(im, box, fill, r=0):
    if r:
        return shape(im, "rect", box, fill=fill, r=r)
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if r:
        d.rounded_rectangle(box, r, fill=fill)
    else:
        d.rectangle(box, fill=fill)
    im.alpha_composite(layer)


def icon_at(im, name, colour, size, cx, cy, kind="regular"):
    g = svg_icon(name, colour, size, kind)
    im.alpha_composite(g, (cx - size // 2, cy - size // 2))
    return g


def free_spot(im, w, h):
    """Find a fully transparent w*h block, scanning from the bottom-right."""
    a = im.getchannel("A").load()
    W, H = im.size
    for y in range(H - h - 1, 0, -h):
        for x in range(W - w - 1, 0, -w):
            if all(a[x + i, y + j] == 0 for i in range(w) for j in range(h)):
                return x, y
    raise RuntimeError("no free spot")


# ------------------------------------------------------------------ Main.png
def patch_main(path, mode):
    p = PAL[mode]
    im = Image.open(path).convert("RGBA")
    # popup menus use the Dark palette in BOTH skins: PotPlayer draws the submenu arrow, tick and radio dot itself
    # in the Windows theme colour (white on this dark-mode PC) and ignores the Check/Radio sprites, so on a white
    # Light menu they vanished. (Assumes Windows dark mode; in Windows light mode the glyphs are dark and a light menu would suit.)
    mp = PAL["Dark"]
    menu_bg = mp["card"]
    sel = mix(menu_bg, mp["accent"], .16)
    for fy, cy in ((307, 313), (341, 347)):          # CustomPopupMenuDef / Alt
        clear(im, (689, fy, 689 + 55, fy + 23))
        d = ImageDraw.Draw(im)
        d.rectangle((689, fy, 689 + 55, fy + 23), fill=rgba(menu_bg), outline=rgba(mp["line2"]))
        # check box 14x14 and radio 12x12
        clear(im, (644, cy, 644 + 13, cy + 13))
        over(im, (644, cy, 644 + 13, cy + 13), rgba(p["accent"]), r=3)
        icon_at(im, "checkmark", p["on_accent"], 12, 644 + 7, cy + 7, "filled")
        clear(im, (667, cy, 667 + 11, cy + 11))
        shape(im, "ellipse", (667, cy, 667 + 11, cy + 11), outline=p["accent"], width=2)
        shape(im, "ellipse", (667 + 3, cy + 3, 667 + 8, cy + 8), fill=p["accent"])
    # attached-panel header (RightAttach.txt): strip 519,1176 314x31; dock tab 105x31 x4 at 0,1176 -> pills
    d = ImageDraw.Draw(im)
    d.rectangle((519, 1176, 519 + 313, 1176 + 30), fill=rgba(p["card"]))
    for i in range(4):
        x = i * 105
        d.rectangle((x, 1176, x + 104, 1206), fill=rgba(p["card"]))
        box = (x + 12, 1180, x + 92, 1203)
        if i == 1:
            shape(im, "rect", box, fill=mix(p["card"], p["text"], .07), r=11)
        if i in (2, 3):
            shape(im, "rect", box, fill=mix(p["card"], p["accent"], .18 if mode == "Dark" else .12), r=11)
    # detach corner (6x5 x4 at 399,20): quiet line2 tick, accent on hover/press
    for i in range(4):
        x = 399 + i * 6
        clear(im, (x, 20, x + 5, 24))
        if i in (0, 3):          # invisible at rest: shows only on hover / press
            continue
        c = rgba(p["accent"])
        for k in range(5):
            d.line((x + k + 1, 20 + k, x + 5, 20 + k), fill=c)
    # audio info band (BottomAudio.txt, 369x81 at 3,932): flat card with the panel hairline on top, no dot grid
    d.rectangle((3, 932, 3 + 368, 932 + 80), fill=rgba(p["card"]))
    d.line((3, 932, 3 + 368, 932), fill=rgba(p["line"]))
    # audio band buttons (A · B · repeat · shuffle + reset, 13px tall at y 1124): Default draws each state on a
    # tile (a faint box at rest, a solid teal block on hover). Keep only the glyph, on the band's card colour.
    band = rgba(p["card"])
    inks = [rgba(p["text3"]), rgba(p["text"]), rgba(p["accent"]), rgba(p["text3"], 90)]
    lum = lambda q: sum(q[:3])
    for x0, cw in ((0, 17), (76, 17), (144, 17), (212, 17), (280, 7)):
        # glyph mask from the rest state only (its tile edges are clean); the same shape is drawn in all 4 states
        cell = im.crop((x0, 1124, x0 + cw, 1137))
        px = list(cell.getdata())
        inner = lambda j: 0 < j % cw < cw - 1 and 0 < j // cw < 12      # glyphs never touch the tile's 1px rim
        solid = [q for j, q in enumerate(px) if q[3] > 200 and inner(j)]
        if not solid:
            continue
        tile = max(set(solid), key=solid.count)
        span = max(1, max(abs(lum(q) - lum(tile)) for q in solid))
        mask = [min(1, abs(lum(q) - lum(tile)) / span) if q[3] > 200 and inner(j) else 0 for j, q in enumerate(px)]
        if cw == 7:   # the reset arrows have no tile: glyph on transparency
            mask = [q[3] / 255 for q in px]
        for i in range(4):
            ink = inks[i]
            cell.putdata([tuple(round(band[k] + (ink[k] - band[k]) * a * ink[3] / 255) for k in range(3)) + (255,) for a in mask])
            im.paste(cell, (x0 + i * cw, 1124))
    # own swatches for the menu colours
    sx, sy = free_spot(im, 4 * 6, 4)
    sw = {}
    for i, (k, c) in enumerate((("text", mp["text"]), ("sel_text", mp["text"]), ("sel", sel),
                                ("dim", mp["text3"]), ("line", mp["line"]), ("accent", mp["accent"]))):
        x = sx + i * 4
        ImageDraw.Draw(im).rectangle((x, sy, x + 3, sy + 3), fill=rgba(c))
        sw[k] = (x + 1, sy + 1)
    im.save(path)
    return sw


def popup_text(t, sw):
    def fix(m):
        tag = m.group(0)
        for attr, key in (("SelTextColor", "sel_text"), ("TextColor", "text"), ("SelColor", "sel"),
                          ("DimTextColor", "dim"), ("LineColor", "line")):
            x, y = sw[key]
            tag = re.sub(rf"(?<![A-Za-z]){attr}X='\d+'", f"{attr}X='{x}'", tag)
            tag = re.sub(rf"(?<![A-Za-z]){attr}Y='\d+'", f"{attr}Y='{y}'", tag)
        return tag
    return re.sub(r"<CustomPopupMenu(Def|Alt)[^>]*/>", fix, t, flags=re.S)


# ------------------------------------------------------------------ title bar (Noorjahan.png)
TITLE = {  # CmdID -> icon, size
    "ID_APP_EXIT": ("dismiss", 16), "CMD_MAX_WINDOW": ("maximize", 16), "CMD_RESTORE_WINDOW": ("square_multiple", 16),
    "CMD_MIN_WINDOW": ("subtract", 16), "CMD_LOAD_SKIN_XML": ("subtract", 16), "MORE": ("more_horizontal", 16),
}
TB_W = 44            # Figma C: 44px pitch for the caption buttons


def title_sheet(s):
    from sheet import TITLE_H
    p = s.p
    cw, ch = TB_W, TITLE_H - 1          # bottom hairline row belongs to the bar
    for cmd, (name, size) in TITLE.items():
        x0, y0 = s.alloc("tb_" + cmd, cw * 4, ch)
        g = svg_icon(name, p["text2"], size)
        for i in range(4):
            cx = x0 + i * cw
            s.im.paste(Image.new("RGBA", (cw, ch), rgba(p["card"])), (cx, y0))
            box = (cx + 6, y0 + 3, cx + cw - 7, y0 + ch - 4)
            if i in (1, 2):
                if cmd == "ID_APP_EXIT":
                    s.wash(box, rgba(p["red"], 230 if i == 1 else 255), r=6)
                    gi = svg_icon(name, "#FFFFFF", size)
                else:
                    s.wash(box, p["hover"] if i == 1 else p["press"], r=6)
                    gi = svg_icon(name, p["text"], size)
            else:
                gi = fade(g, .4) if i == 3 else g
            s.im.alpha_composite(gi, (cx + (cw - size) // 2, y0 + (ch - size) // 2))
    # always-on-top: 4 AutoVisible variants (1 off, 2 always, 3 while playing, 4 fullscreen-only)
    for av in (1, 2, 3, 4):
        x0, y0 = s.alloc(f"tb_top{av}", cw * 4, ch)
        on = av != 1
        g = svg_icon("pin", p["accent"] if on else p["text2"], 16, "filled" if on else "regular")
        for i in range(4):
            cx = x0 + i * cw
            s.im.paste(Image.new("RGBA", (cw, ch), rgba(p["card"])), (cx, y0))
            if i in (1, 2):
                s.wash((cx + 6, y0 + 3, cx + cw - 7, y0 + ch - 4), p["hover"] if i == 1 else p["press"], r=6)
            s.im.alpha_composite(fade(g, .4) if i == 3 else g, (cx + (cw - 16) // 2, y0 + (ch - 16) // 2))
            if av in (3, 4):   # tiny dot marks the conditional modes
                over(s.im, (cx + cw // 2 + 7, y0 + 21, cx + cw // 2 + 9, y0 + 23), rgba(p["accent"]))
    # main menu button: teal capsule logo + "PotPlayer" (quiet) + " · " separator before the file name
    font = ImageFont.truetype(INTER_MD, 12)
    tw = int(round(font.getlength("PotPlayer")))
    lx, gap = 8, 8
    IC = 18   # PotPlayer's real app icon (assets/potplayer-icon-256.png, taken from PotPlayerMini64.exe)
    icon = Image.open(Path(__file__).parent / "assets" / "potplayer-icon-256.png").convert("RGBA").resize((IC, IC), Image.LANCZOS)
    mw = lx + IC + gap + tw + 10 + 3 + 8
    x0, y0 = s.alloc("tb_menu", mw * 4, ch)
    for i in range(4):
        cx = x0 + i * mw
        s.im.paste(Image.new("RGBA", (mw, ch), rgba(p["card"])), (cx, y0))
        if i in (1, 2):
            s.wash((cx + lx - 6, y0 + 4, cx + lx + IC + gap + tw + 6, y0 + ch - 5), p["hover"] if i == 1 else p["press"], r=6)
        d = ImageDraw.Draw(s.im)
        cy = y0 + ch // 2
        s.im.alpha_composite(icon, (cx + lx, cy - IC // 2))   # PotPlayer's own app icon
        col = rgba(p["text"]) if i in (1, 2) else rgba(p["text2"]) if i == 0 else rgba(p["text3"])
        d.text((cx + lx + IC + gap, cy), "PotPlayer", font=font, fill=col, anchor="lm")
        dx = cx + lx + IC + gap + tw + 10
        shape(s.im, "ellipse", (dx, cy - 1, dx + 2, cy + 1), fill=p["text3"])
    return mw


def title_text(t, s, mw, sw):
    """TopCommon.txt rewritten for Figma C: [logo PotPlayer · file name ........ pin  …  –  □  ×]"""
    from sheet import TITLE_H
    ch = TITLE_H - 1

    def btn(key, cmd, tip, extra="", w=TB_W):
        x, y = s.at[key]
        return (f"<Button Image='Noorjahan.png' Align='{'Left' if key == 'tb_menu' else 'Right'}' Width='{w}' Height='{ch}' ImageLeft='{x}' ImageTop='{y}' "
                f"ImageWidth='{w}' ImageHeight='{ch}' Tooltip='{tip}' CmdID='{cmd}' Alignment='5' {extra}/>")
    bx, by = s.at["title_bg"]
    tx, ty = sw["text"]
    L = [f"<Static Align='Top' Height='{TITLE_H}' Image='Noorjahan.png' ImageLeft='{bx}' ImageTop='{by}' ImageWidth='64' ImageHeight='{TITLE_H}' "
         f"LeftMargin='8' RightMargin='8' AltImageLeft='{bx}' AltImageTop='{by}' IsTitleBar='1' >",
         btn("tb_menu", "CMD_MAIN_MENU", "$CMD_MAIN_MENU", w=mw),
         "<Layout Align='Right' Width='2' />",
         btn("tb_ID_APP_EXIT", "ID_APP_EXIT", "$ID_APP_EXIT"),
         "#if<SkinName==AudioSkin>",
         btn("tb_CMD_LOAD_SKIN_XML", "CMD_LOAD_SKIN_XML", "$CMD_LOAD_SKIN_XML_MIN", "String='AudioMini.xml' "),
         "#else",
         btn("tb_CMD_MAX_WINDOW", "CMD_MAX_WINDOW", "$CMD_MAX_WINDOW"),
         btn("tb_CMD_RESTORE_WINDOW", "CMD_RESTORE_WINDOW", "$CMD_RESTORE_WINDOW"),
         "#endif",
         btn("tb_CMD_MIN_WINDOW", "CMD_MIN_WINDOW", "$CMD_MIN_WINDOW"),
         btn("tb_MORE", "CMD_MAIN_MENU", "$CMD_MAIN_MENU"),
         btn("tb_top1", "ID_ETC_NEXTONTOP", "$ALWAYS_ON_TOP_CYCLE", "AutoVisible='1' "),
         btn("tb_top2", "ID_ETC_NEXTONTOP", "$ALWAYS_ON_TOP", "AutoVisible='2' "),
         btn("tb_top3", "ID_ETC_NEXTONTOP", "$ALWAYS_ON_TOP_PLAY", "AutoVisible='3' "),
         btn("tb_top4", "ID_ETC_NEXTONTOP", "$ALWAYS_ON_TOP_FULL", "AutoVisible='4' "),
         "<Layout Align='Right' Width='12' />",
         f"<Label Align='Client' CmdID='CMD_TITLE_MESSAGE' Image='Noorjahan.png' ColorX='{tx}' ColorY='{ty}' OffsetTop='-1' Ellipsis='1' "   # static + … : the marquee showed half-scrolled names in narrow windows
         "FontName='#DEFAULT_UI_FONT' FontSize='12' VertAlignment='1' />",
         "</Static>"]
    return "\n".join("\t\t\t" + l for l in L) + "\n"


def frame_text(name, s):
    """Window frame (Top/BottomLeft/Right.txt): 3px strips from our sheet, 9-sliced to follow the layout."""
    from sheet import TITLE_H, SEEK_H, ROW_H, FOOT_H
    bot = SEEK_H + ROW_H + FOOT_H + 1
    def st(align, key, w, h, extra):
        x, y = s.at[key]
        dim = f"Height='{h}'" if align in ("Top", "Bottom") else f"Width='{w}'"
        return (f"<Static Align='{align}' {dim} Image='Noorjahan.png' ImageLeft='{x}' ImageTop='{y}' ImageWidth='{w}' ImageHeight='{h}' "
                f"AltImageLeft='{x}' AltImageTop='{y}' {extra}/>")
    if name == "Top.txt":
        L = [st("Top", "frame_t", 8, 3, "LeftMargin='3' RightMargin='3' IsTitleBar='1' ")]
    elif name == "BottomLeft.txt":
        L = [st("Bottom", "frame_b", 8, 3, "LeftMargin='3' RightMargin='3' "),
             st("Left", "frame_l", 3, 160, f"TopMargin='{TITLE_H}' BottomMargin='{bot}' ")]
    else:
        L = [st("Right", "frame_r", 3, 160, f"TopMargin='{TITLE_H}' BottomMargin='{bot}' ")]
    return "\n".join("\t\t\t" + l for l in L) + "\n"


# ------------------------------------------------------------------ PlayList.png
def patch_playlist(path, mode):
    p = PAL[mode]
    im = Image.open(path).convert("RGBA")
    d = ImageDraw.Draw(im)
    sel_bg = mix(p["card"], p["accent"], .16 if mode == "Dark" else .10)
    # colour swatches column at x=518
    for y, c in ((14, sel_bg), (48, p["card"]), (64, p["text"]), (81, p["accent"]), (98, p["text2"]),
                 (114, p["text3"]), (130, p["text"]), (146, p["text3"]), (164, p["text2"]),
                 (180, p["text"]), (198, p["text"])):
        d.rectangle((514, y - 4, 522, y + 4), fill=rgba(c))
    # panel chrome (header, sides, bottom bar) -> flat card, alt copies too
    for ox in (0, 342):
        d.rectangle((ox, 217, ox + 319, 250), fill=rgba(p["card"]))
        d.line((ox, 250, ox + 319, 250), fill=rgba(p["line"]))
        d.rectangle((ox, 251, ox + 319, 472), fill=rgba(p["card"]))
        d.rectangle((ox, 473, ox + 319, 475), fill=rgba(p["card"]))
    d.rectangle((3, 432, 316, 466), fill=rgba(p["card"]))
    d.line((3, 432, 316, 432), fill=rgba(p["line"]))
    # album tabs: 4 cells of 85x31 -> rest, hover, selected, selected-hover; strip = canvas,
    # selected tab = card with rounded top, joined to the (card) list below
    for i in range(4):
        x = i * 85
        clear(im, (x, 141, x + 84, 171))
        d.rectangle((x, 141, x + 84, 171), fill=rgba(p["card"]))
        if i in (1, 3):
            shape(im, "rect", (x + 6, 145, x + 78, 167), fill=mix(p["card"], p["text"], .06), r=6)
        if i in (2, 3):
            shape(im, "rect", (x + 30, 168, x + 54, 169), fill=p["accent"], r=1)
    d.line((0, 171, 339, 171), fill=rgba(p["line"]))
    # reorder buttons 21x18, 4 states, at x=160 + i*21 (rows: top, up, down, bottom)
    for row, name in ((55, "chevron_double_up"), (74, "chevron_up"), (93, "chevron_down"), (112, "chevron_double_down")):
        small(im, p, 160, row, 21, 18, name)
    # tab scroll arrows + popup 19x18 at x=253
    for row, name in ((55, "chevron_left"), (74, "chevron_right"), (93, "chevron_down")):
        small(im, p, 253, row, 19, 18, name)
    # ADD / DEL pill 35x18, 4 states at (0,58)
    for i in range(4):
        x = i * 35
        clear(im, (x, 58, x + 34, 75))
        fill = {0: rgba(p["field"]), 1: mix(p["field"], p["text"], .08), 2: mix(p["field"], p["accent"], .25), 3: rgba(p["field"], 120)}[i]
        over(im, (x, 58, x + 34, 75), fill, r=5)
    # search field + icons
    clear(im, (33, 87, 142, 115))
    shape(im, "rect", (33, 87, 142, 115), fill=p["field"], outline=p["line"], width=1, r=7)
    for x, c in ((0, p["text3"]), (16, p["accent"])):
        clear(im, (x, 93, x + 14, 108))
        icon_at(im, "search", c, 14, x + 7, 100)
    im.save(path)


def small(im, p, x0, y0, cw, ch, name):
    for i in range(4):
        x = x0 + i * cw
        clear(im, (x, y0, x + cw - 1, y0 + ch - 1))
        if i in (1, 2):
            over(im, (x, y0, x + cw - 1, y0 + ch - 1), p["hover"] if i == 1 else p["press"], r=4)
        col = p["text2"] if i != 3 else p["text3"]
        if i in (1, 2):
            col = p["text"]
        icon_at(im, name, col, 14, x + cw // 2, y0 + ch // 2)


def playlist_text(t):
    """Desktop playlist (PlayList.png area): search field moves above the album tabs (Figma E/C)."""
    t = t.replace("AlbumTabFontSize='9'", "AlbumTabFontSize='10'").replace("SearchIconRight='1'", "SearchIconRight='0'")
    start = t.index("<PlaylistSkinArea Image='PlayList.png'")
    end = t.index("</PlaylistSkinArea>", start)
    area = t[start:end]
    m = re.search(r"<Image Align='Client' ImageLeft='33' ImageTop='87'.*?</Image>", area, re.S)
    area = area.replace(m.group(0), "")
    search = ("<Static Align='Top' Height='38' ImageLeft='2' ImageTop='260' ImageWidth='316' ImageHeight='38' LeftMargin='4' RightMargin='4' >"   # stretch: the dock can be widened
              "<Layout Align='Left' Width='8' /><Layout Align='Right' Width='8' />"
              "<Image Align='Client' ImageLeft='33' ImageTop='87' ImageWidth='110' ImageHeight='29' "
              "LeftMargin='8' TopMargin='8' RightMargin='8' BottomMargin='8' OffsetTop='4' OffsetHeight='-10' >"
              "<Layout Contain='CMD_PLAY_LIST_SEARCH' Align='Client' LeftOffset='6' TopOffset='3' WidthOffset='-12' HeightOffset='-6' />"
              "</Image></Static>\n\t\t\t\t")
    tab = "<Static Align='Client' Contain='CMD_PLAY_LIST_ALBUM_TAB' />"
    area = area.replace(tab, search + tab)
    return t[:start] + area + t[end:]


DOCK_H = 40                    # dock header (Figma C: pill tabs + quiet links + teal "+")
DOCK_CELLS = {"dock_tab": 72, "dock_chap": 74, "dock_book": 86}


def dock_sheet(s):
    """Sprites for the attached-panel header, drawn on Noorjahan.png."""
    p = s.p
    ch = DOCK_H
    for key, cw in DOCK_CELLS.items():
        x0, y0 = s.alloc(key, cw * 4, ch)
        for i in range(4):
            cx = x0 + i * cw
            s.im.paste(Image.new("RGBA", (cw, ch), rgba(p["card"])), (cx, y0))
            box = (cx + 4, y0 + 8, cx + cw - 5, y0 + 31)
            if key == "dock_tab":
                if i == 1:
                    shape(s.im, "rect", box, fill=mix(p["card"], p["text"], .07), r=12)
                if i in (2, 3):
                    shape(s.im, "rect", box, fill=mix(p["card"], p["accent"], .18 if s.mode == "Dark" else .12), r=12)
            elif i in (1, 2):
                shape(s.im, "rect", box, fill=mix(p["card"], p["text"], .07 if i == 1 else .12), r=12)
    x0, y0 = s.alloc("dock_plus", 32 * 4, ch)
    for i in range(4):
        cx = x0 + i * 32
        s.im.paste(Image.new("RGBA", (32, ch), rgba(p["card"])), (cx, y0))
        if i in (1, 2):
            shape(s.im, "rect", (cx + 3, y0 + 7, cx + 28, y0 + 32), fill=mix(p["card"], p["accent"], .14 if i == 1 else .24), r=7)
        g = svg_icon("add", p["accent"], 16)
        s.im.alpha_composite(fade(g, .4) if i == 3 else g, (cx + 8, y0 + (ch - 16) // 2))


def attach_text(t, s, sw):
    """Dock header: Playlist / Chat / Program tabs become pills; Chapters and Bookmarks open PotPlayer's
    chapter and bookmark menus; '+' adds files to the playlist. Labels read colours from our sheet."""
    tx, ty = sw["text3"]; hx_, hy = sw["text"]; ax, ay = sw["accent"]; t2x, t2y = sw["text2"]
    # splitter between video and dock: Default's dark 3px groove showed as a stripe -> plain canvas (still draggable)
    cx_, cy_ = s.at["canvas"]
    t, n = re.subn(r"TopMargin='20' BottomMargin='20' ImageLeft='309' ImageTop='521' ImageWidth='3' AltImageLeft='677' AltImageTop='521' ImageHeight='209'",
                   f"Image='Noorjahan.png' TopMargin='4' BottomMargin='4' ImageLeft='{cx_}' ImageTop='{cy_}' ImageWidth='3' "
                   f"AltImageLeft='{cx_}' AltImageTop='{cy_}' ImageHeight='16'", t)
    assert n == 1, n
    t = t.replace("ColorX='864' ColorY='84' OverColorX='864' OverColorY='342' PushColorX='864' PushColorY='342'",
                  f"Image='Noorjahan.png' ColorX='{t2x}' ColorY='{t2y}' OverColorX='{hx_}' OverColorY='{hy}' PushColorX='{ax}' PushColorY='{ay}'")
    t = t.replace("ImageWidth='314' ImageHeight='31' Height='31' >", f"ImageWidth='314' ImageHeight='31' Height='{DOCK_H}' >", 1)
    w = DOCK_CELLS["dock_tab"]
    x, y = s.at["dock_tab"]
    t = t.replace("UsingAlpha='1' Width='105' >", f"UsingAlpha='1' Width='{w}' >")
    t = t.replace("Left='0' Top='0' Width='105' Height='31' ImageLeft='0' ImageTop='1176'>",
                  f"Left='0' Top='0' Width='{w}' Height='{DOCK_H}' Image='Noorjahan.png' ImageLeft='{x}' ImageTop='{y}' ImageWidth='{w}' ImageHeight='{DOCK_H}'>")
    t = t.replace("Left='98' Top='0' Width='6' Height='5'", f"Left='{w - 9}' Top='8' Width='6' Height='5'")
    t = re.sub(r"(<Label (?:CmdID='CMD_CHAT_TAB_SELECT' )?)FontName='(?:Inter|Tahoma)' FontSize='12'", r"\1FontName='Inter' FontSize='11'", t)
    # Figma B/E dock = Playlist · Chapters · Bookmarks · +. Drop PotPlayer's Program (broadcast) and Chat/Browser
    # tabs: when docked they add 72px each and push the + off the header.
    t, n = re.subn(r"\t*<Static Align='Left' State='CMD_(?:BROADCAST|CHAT)_ATTACH'.*?</Static>\s*\n", "", t, flags=re.S)
    assert n == 2, n

    def link(key, cmd, text):
        lx, ly = s.at[key]
        cw = DOCK_CELLS[key]
        return (f"<Button Align='Left' CmdID='{cmd}' Tooltip='{text}' Width='{cw}' Height='{DOCK_H}' Image='Noorjahan.png' ImageLeft='{lx}' ImageTop='{ly}' "
                f"ImageWidth='{cw}' ImageHeight='{DOCK_H}' >"
                f"<Label FontName='Inter' FontSize='11' Text='{text}' HoriAlignment='1' VertAlignment='1' Image='Noorjahan.png' "
                f"ColorX='{t2x}' ColorY='{t2y}' OverColorX='{hx_}' OverColorY='{hy}' PushColorX='{hx_}' PushColorY='{hy}' /></Button>")
    px, py = s.at["dock_plus"]
    extra = ("\n\t\t\t\t\t<Static Align='Left' Width='%d' >" % (DOCK_CELLS["dock_chap"] + DOCK_CELLS["dock_book"])   # own container: loose controls after the State tabs get hidden
             + "\n\t\t\t\t\t" + link("dock_chap", "ID_CHAPTER_SEL_MENU", "Chapters")
             + "\n\t\t\t\t\t" + link("dock_book", "CMD_POPUPMENU_PLAY_BOOKMARK", "Bookmarks") + "</Static>"
             + "\n\t\t\t\t\t<Layout Align='Right' Width='6' />"
             + f"\n\t\t\t\t\t<Button Align='Right' CmdID='CMD_PLAYLIST_ADD' Tooltip='$PLAYLIST_ADD' Width='32' Height='{DOCK_H}' Image='Noorjahan.png' "
             f"ImageLeft='{px}' ImageTop='{py}' ImageWidth='32' ImageHeight='{DOCK_H}' />")
    t, n = re.subn(r"(CmdID='CMD_ATTACH_PLAYLIST'[^\n]*\n\s*</Static>)", lambda m: m.group(1) + extra, t, count=1)
    assert n == 1
    return t


# ------------------------------------------------------------------ Control.png (control panel)
CTRL_BUTTONS = [  # (x, y, w, h) of one state; 4 states side by side
    (0, 297, 41, 18), (0, 433, 69, 22), (289, 433, 69, 22), (578, 433, 69, 22),
    (0, 230, 97, 22), (407, 230, 41, 22), (274, 521, 41, 22), (137, 521, 31, 22), (0, 521, 31, 22),
    (0, 341, 160, 22), (189, 297, 41, 22),
    (0, 477, 51, 22), (217, 477, 51, 22), (434, 477, 51, 22), (651, 477, 51, 22),
    (0, 389, 51, 22), (217, 389, 51, 22), (434, 389, 51, 22), (651, 389, 51, 22),
]


def _glyph(src, box):
    """Alpha mask of the glyph inside one button cell (pixels far from the cell's own fill)."""
    cell = src.crop(box)
    px = list(cell.getdata())
    solid = [q[:3] for q in px if q[3] > 200]
    if not solid:
        return None
    bg = max(set(solid), key=solid.count)
    bl = 0.2126 * bg[0] + 0.7152 * bg[1] + 0.0722 * bg[2]
    m = Image.new("L", cell.size, 0)
    m.putdata([min(255, int(max(0, abs(0.2126 * r + 0.7152 * g + 0.0722 * b - bl) - 25) * 4)) if a > 0 else 0
               for r, g, b, a in px])
    return m if m.getbbox() else None


def _pill(im, src, x0, y0, w, h, p, blue=False):
    for i in range(4):
        x = x0 + i * w
        box = (x, y0, x + w - 1, y0 + h - 1)
        mask = _glyph(src, (x, y0, x + w, y0 + h))
        clear(im, box)
        if blue:
            fill = [rgba(p["accent"]), mix(p["accent"], "#FFFFFF", .12), mix(p["accent"], "#000000", .15), rgba(p["accent"], 110)][i]
            ink = p["on_accent"]
        else:
            base = p["line"] if p is PAL["Dark"] else p["canvas"]
            fill = [rgba(base), mix(base, p["text"], .08), mix(base, p["accent"], .28), rgba(base, 140)][i]
            ink = [p["text2"], p["text"], p["text"], p["text3"]][i]
        over(im, (box[0] + 1, box[1], box[2] - 1, box[3]), fill, r=min(6, h // 2 - 1))
        if mask:
            layer = Image.new("RGBA", (w, h), rgba(ink))
            layer.putalpha(mask)
            im.alpha_composite(layer, (x, y0))


def patch_control(path, src_path, mode):
    p = PAL[mode]
    src = Image.open(src_path).convert("RGBA")
    im = Image.open(path).convert("RGBA")
    d = ImageDraw.Draw(im)
    # frame + page backgrounds: dominant colour -> card (keeps baked lines/labels)
    card = rgba(p["card"])
    for (x, y, w, h) in ((0, 563, 301, 227), (949, 140, 301, 227), (326, 624, 295, 159), (643, 624, 295, 159),
                         (960, 624, 295, 159), (960, 413, 295, 159)):
        reg = im.crop((x, y, x + w, y + h))
        cols = [q for q in reg.getdata() if q[3] > 200]
        if not cols:
            continue
        dom = max(set(cols), key=cols.count)
        near = lambda q: q[3] > 0 and all(abs(q[k] - dom[k]) <= 10 for k in range(3))
        reg.putdata([card if near(q) else q for q in reg.getdata()])
        im.paste(reg, (x, y))
    # Video page: Soften/Sharpen/Deblock dots are baked into the page background at Default's x 25/89/153.
    # control_text moves those toggles (CP_TOGGLES), so wipe the baked copies or they show as ghost dots.
    for bx in (25, 89, 153):
        d.rectangle((643 + bx - 1, 624 + 133, 643 + bx + 11, 624 + 145), fill=card)
    # value fields baked into the page backgrounds (A-B times, sync values): flat boxes -> rounded fields
    target = im.getpixel((960 + 75, 413 + 124))
    for (x, y, w, h) in ((326, 624, 295, 159), (643, 624, 295, 159), (960, 624, 295, 159), (960, 413, 295, 159)):
        px = im.load()
        seen = set()
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                if (xx, yy) in seen or px[xx, yy] != target:
                    continue
                stack, comp = [(xx, yy)], []
                seen.add((xx, yy))
                while stack:
                    cx_, cy_ = stack.pop()
                    comp.append((cx_, cy_))
                    for nx, ny in ((cx_ + 1, cy_), (cx_ - 1, cy_), (cx_, cy_ + 1), (cx_, cy_ - 1)):
                        if x <= nx < x + w and y <= ny < y + h and (nx, ny) not in seen and px[nx, ny] == target:
                            seen.add((nx, ny)); stack.append((nx, ny))
                xs = [c[0] for c in comp]; ys = [c[1] for c in comp]
                bx0, by0, bx1, by1 = min(xs), min(ys), max(xs), max(ys)
                if bx1 - bx0 < 16 or by1 - by0 < 12 or len(comp) < 0.8 * (bx1 - bx0 + 1) * (by1 - by0 + 1):
                    continue
                ImageDraw.Draw(im).rectangle((bx0, by0, bx1, by1), fill=card)
                shape(im, "rect", (bx0, by0, bx1, by1), fill=p["field"], outline=p["line"], width=1, r=5)
    # the black tab strip inside the frame -> card with a hairline
    for (x, y) in ((3, 597), (952, 173)):
        d.rectangle((x, y, x + 294, y + 30), fill=card)
        d.line((x, y + 30, x + 294, y + 30), fill=rgba(p["line"]))
    # page tabs 74x31: normal, hover, selected, selected-hover
    for i in range(4):
        x = i * 74
        clear(im, (x, 56, x + 73, 86))
        d.rectangle((x, 56, x + 73, 86), fill=card)
        if i in (1, 3):
            over(im, (x + 3, 59, x + 70, 83), p["hover"], r=6)
        if i in (2, 3):
            over(im, (x + 17, 83, x + 56, 85), rgba(p["accent"]), r=1)
    for (x, y, w, h) in CTRL_BUTTONS:
        _pill(im, src, x, y, w, h, p, blue=(x, y) == (189, 297))
    # checkbox strip 82x14 (box at cell start)
    for i in range(4):
        x = 326 + i * 82
        clear(im, (x, 565, x + 13, 578))
        if i == 2:
            over(im, (x, 565, x + 13, 578), rgba(p["accent"]), r=3)
            icon_at(im, "checkmark", p["on_accent"], 12, x + 7, 572, "filled")
        else:
            c = {0: p["line2"], 1: p["text3"], 3: p["line"]}[i]
            shape(im, "rect", (x, 565, x + 13, 578), fill=p["field"], outline=c, width=1, r=3)
    # sliders: vertical back/fill 14x70, horizontal back/fill 154x12, thumb 14x12
    for (x, y, w, h, c) in ((69, 141, 12, 70, p["track"]), (81, 141, 14, 70, p["accent"])):
        clear(im, (x, y, x + w - 1, y + h - 1))
        over(im, (x + w // 2 - 2, y + 1, x + w // 2 + 1, y + h - 2), rgba(c), r=2)
    for (y, c) in ((137, p["track"]), (149, p["accent"])):
        clear(im, (111, y, 111 + 153, y + 11))
        over(im, (112, y + 4, 111 + 152, y + 7), rgba(c), r=2)
    # panel frame strips (bottom / left / right, normal + inactive copies): 1px edge outside, card inside
    edge = rgba(p["line2"])
    for (x, y) in ((0, 787), (949, 364)):                       # bottom 307x3
        d.rectangle((x, y, x + 306, y + 2), fill=card)
        d.line((x, y + 2, x + 306, y + 2), fill=edge)
        d.line((x, y, x, y + 2), fill=edge); d.line((x + 306, y, x + 306, y + 2), fill=edge)
    for (x, y, outer) in ((0, 596, 0), (949, 173, 0), (298, 596, 2), (1247, 173, 2)):   # sides 3x186
        d.rectangle((x, y, x + 2, y + 185), fill=card)
        d.line((x + outer, y, x + outer, y + 185), fill=edge)
    # slider thumb 14x12: all 4 states (normal | hover | drag | disabled), 14px apart, same ring
    acc = rgba(p["accent"])
    for i, fill in enumerate((acc, mix(acc, "#FFFFFF", .18), mix(acc, "#000000", .12), (*acc[:3], 110))):
        x = i * 14
        clear(im, (x, 141, x + 13, 152))
        shape(im, "ellipse", (x + 1, 141, x + 12, 152), fill=p["card"] if i != 3 else (*rgba(p["card"])[:3], 110))
        shape(im, "ellipse", (x + 3, 143, x + 10, 150), fill=fill)
    # Audio page EQ band labels: Default bakes 5px pixel-font text (blurry next to Inter). Redraw them in Inter,
    # centred on each slider track (tracks measured at x = 343.5 + 23n, MST 579.5, WAV 597.5; glyph rows 680-684)
    eq_bg = im.getpixel((612, 720))
    ImageDraw.Draw(im).rectangle((334, 676, 615, 689), fill=eq_bg)
    f9 = ImageFont.truetype(INTER_MD, 9)
    labels = ["60", "170", "310", "600", "1K", "3K", "6K", "12K", "14K", "16K"]
    pos = [(343.5 + 23 * n, s) for n, s in enumerate(labels)] + [(577, "MST"), (601, "WAV")]   # their tracks are 18px apart: spread 3px each way so the words do not touch
    for cx, s in pos:
        ImageDraw.Draw(im).text((cx + .5, 682.5), s, font=f9, fill=rgba(p["text3"]), anchor="mm")
    im.save(path)


# ------------------------------------------------------------------ Window.png (dialogs: Preferences, About, messages)
WIN_FRAMES = [(0, 139, 307, 158), (316, 139, 307, 158), (0, 306, 307, 158), (316, 306, 307, 158),
              (0, 473, 307, 147), (316, 473, 307, 147)]


def patch_window(path, src_path, mode):
    """Default's dialog sheet is LIGHT (white body, dark title) - map each band to its role from the
    original pixels instead of trusting the global luminance repaint."""
    # Native controls inside dialogs (labels, tree, group boxes) always draw Windows' black text and
    # white 3D edges, so the dialog CONTENT must be light in both modes; only the title bar follows the mode.
    t = PAL[mode]
    p = PAL["Light"]
    src = Image.open(src_path).convert("RGBA")
    im = Image.open(path).convert("RGBA")
    title = rgba(t["canvas"])
    body = rgba(p["card"])
    footer = rgba(p["canvas"])
    line = rgba(p["line"])
    edge = rgba(t["line2"])
    band = rgba(p["field"])
    for (fx, fy, fw, fh) in WIN_FRAMES:
        sp = src.load()
        dp = im.load()
        for y in range(fy, fy + fh):
            for x in range(fx, fx + fw):
                r, g, b, a = sp[x, y]
                if a == 0 or (r, g, b) == (255, 0, 255):
                    continue
                lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
                border = x < fx + 3 or x >= fx + fw - 3 or y < fy + 3 or y >= fy + fh - 3
                if border:
                    outer = x == fx or x == fx + fw - 1 or y == fy or y == fy + fh - 1
                    c = edge if outer else (title if y < fy + 34 else (footer if y >= fy + fh - 34 else body))
                elif lum < 15:
                    c = line                      # separators
                elif lum < 70:
                    c = title                     # title band
                elif b - r > 12:
                    c = band                      # Type1's bluish tab strip
                elif lum < 241:
                    c = line                      # hairlines
                elif lum < 253:
                    c = footer                    # button footer
                else:
                    c = body
                dp[x, y] = c
    # push buttons 39x21 x4 (normal, hover, pressed, disabled) at 0,52
    for i in range(4):
        x = i * 39
        clear(im, (x, 52, x + 38, 72))
        ImageDraw.Draw(im).rectangle((x, 52, x + 38, 72), fill=footer)   # no alpha in dialogs: corners = footer
        fill = [rgba("#FFFFFF"), mix(p["field"], p["text"], .08),
                mix(p["field"], p["accent"], .28), rgba(p["field"], 140)][i]
        shape(im, "rect", (x, 52, x + 38, 72), fill=fill, outline=p["line2"] if i != 2 else p["accent"], width=1, r=5)
    # dialog tabs 70x26 x4 (normal, hover, selected, selected-hover) at 0,93
    for i in range(4):
        x = i * 70
        clear(im, (x, 93, x + 69, 118))
        ImageDraw.Draw(im).rectangle((x, 93, x + 69, 118), fill=body)
        if i in (1, 3):
            over(im, (x + 3, 96, x + 66, 115), p["hover"], r=6)
        if i in (2, 3):
            over(im, (x + 15, 115, x + 54, 117), rgba(p["accent"]), r=1)
    # AltTabPosition 65x22 x4 at 277,672 = the selected dialog tab
    for i in range(4):
        x = 277 + i * 65
        clear(im, (x, 672, x + 64, 693))
        ImageDraw.Draw(im).rectangle((x, 672, x + 64, 693), fill=body)
        over(im, (x + 14, 690, x + 50, 692), rgba(p["accent"]), r=1)
    d = ImageDraw.Draw(im)
    for (x, y, c) in ((180, 57, p["text"]), (305, 98, p["text2"]), (322, 966, t["text"]), (322, 983, t["text3"])):
        d.rectangle((x - 3, y - 3, x + 3, y + 3), fill=rgba(c))
    im.save(path)


def videoskin_text(t, s):
    """Figma C balance: bottom bar spans the full window width (laid out before the playlist dock),
    and the video + playlist sit inset on the canvas with even 8px gutters."""
    x, y = s.at["canvas"]
    def gut(align, size, extra=""):
        dim = "Height" if align in ("Top", "Bottom") else "Width"
        return (f"<Static Align='{align}' {extra}{dim}='{size}' Image='Noorjahan.png' ImageLeft='{x}' ImageTop='{y}' "
                f"ImageWidth='16' ImageHeight='16' LeftMargin='4' RightMargin='4' TopMargin='4' BottomMargin='4' />\n\t\t\t\t")
    pat = re.compile(r"(#include<TopCommon\.txt>\s*)(#include<RightAttach\.txt>\s*)(#include<TopCast\.txt>\s*)(#include<BottomVideo\.txt>)")
    t2, n = pat.subn(lambda m: m.group(1) + m.group(4) + "\n\t\t\t\t"
                     + gut("Top", 8) + gut("Bottom", 8) + gut("Right", 5)
                     + m.group(2) + gut("Right", 5, "Contain='CMD_CHAT_PLAYLIST_BROADCAST_TOGGLE' ")   # seam gutter hides with the dock
                     + gut("Left", 5) + m.group(3).rstrip(), t)   # 5 + 3px splitter = 8px seam; dock hidden -> 5 | 5
    assert n == 1, n
    return t2


# ------------------------------------------------------------------ control panel tabs (Figma E)
CP_TABS = [  # page index, string, icon, colour role, English label (to centre icon + text)
    (1, "$CONTROL_VIDEO", "video", "blue", "Video"),
    (0, "$CONTROL_AUDIO", "music_note_2", "copper", "Audio"),
    (2, "$CONTROL_SUBTITLE", "closed_caption", "violet", "Subtitle"),
    (3, "$CONTROL_PLAYBACK", "play", "green", "Playback"),
]
CP_W, CP_H, CP_FONT = 74, 31, 12
CAP_W, CAP_H = 56, 22
# audio band buttons: (sheet key, kind, text or fluent icon); laid out right-aligned, 22px pitch, 6px gap before repeat
AB_W, AB_H = 22, 20
AB_BUTTONS = [("ab_a", "text", "A"), ("ab_clear", "icon", "dismiss"), ("ab_b", "text", "B"),
              ("ab_repeat", "icon", "arrow_repeat_all"), ("ab_shuffle", "icon", "arrow_shuffle")]
AB_CMDS = {"ab_a": "ID_PLAY_REPEAT_START_SET", "ab_clear": "ID_PLAY_REPEAT_RESET", "ab_b": "ID_PLAY_REPEAT_STOP_SET",
           "ab_repeat": "ID_PLAYBACK_REPEAT", "ab_shuffle": "ID_PLAYBACK_SHUFFLE"}
AB_LEFT = {"ab_shuffle": -30, "ab_repeat": -52, "ab_b": -80, "ab_clear": -102, "ab_a": -124}   # right edge 8px in


def audio_text(t, s):
    """BottomAudio.txt: swap Default's 16x13 pixel buttons for our 22x20 cells (Noorjahan.png)."""
    for key, cmd in AB_CMDS.items():
        x, y = s.at[key]
        t, n = re.subn(r"<Button Tooltip='\$%s' CmdID='%s' Left='-?\d+' Top='53' Width='\d+' Height='13' ImageLeft='\d+' ImageTop='1124' />" % (cmd, cmd),
                       f"<Button Tooltip='${cmd}' CmdID='{cmd}' Left='{AB_LEFT[key]}' Top='{81 - AB_H - 6}' Width='{AB_W}' Height='{AB_H}' "
                       f"Image='Noorjahan.png' ImageLeft='{x}' ImageTop='{y}' ImageWidth='{AB_W}' ImageHeight='{AB_H}' />", t)
        assert n == 1, (cmd, n)
    # song title: static + "…" (the marquee was caught mid-scroll, cut mid-letter), 10px clear of the visualizer
    t, n = re.subn(r"(<Label CmdID='CMD_CAPTION_WITH_MESSAGE' [^>]*?)UsingScroll='1' ScrollDistance='1' ScrollInterval='50' (Left='115' Top='23' )Width='150'",
                   lambda m: m.group(1) + "Ellipsis='1' " + m.group(2) + "Width='150'", t)
    assert n == 1, n
    t, n = re.subn(r"<Visual VisMinWidth='50' Left='270'", "<Visual VisMinWidth='50' Left='275'", t)
    assert n == 1, n
    return t
# Video-page toggles re-spaced so the row (Soften, Sharpen, Deblock, Capture) has even ~12px gaps, 14..276
CP_TOGGLES = {"ID_VIDEO_BLUR": (14, 51), "ID_VIDEO_SHARPEN": (77, 51), "ID_VIDEO_POSTPROC": (149, 51)}   # width stays 51: the dot sprite repeats if wider; labels draw past it


def cp_tab_sheet(s):
    """Per-tab pill sprites with the tab's own coloured icon, drawn left of where PotPlayer centres the label."""
    p = s.p
    font = ImageFont.truetype(INTER_RG, CP_FONT)
    offs = {}
    tws = {page: font.getlength(label) for page, *_, label in CP_TABS}
    pad = (294 - sum(tw + 19 for tw in tws.values())) / 8      # equal side padding, tabs fill the 295px strip
    widths = {page: int(round(tws[page] + 19 + 2 * pad)) for page in tws}
    for page, _, icon, role, label in CP_TABS:
        w = widths[page]
        ix = int(round(pad))
        offs[page] = (w, int(round((14 + 5) / 2)))
        x0, y0 = s.alloc(f"cp_tab{page}", w * 4, CP_H)
        g = svg_icon(icon, p[role], 14)
        for i in range(4):
            cx = x0 + i * w
            s.im.paste(Image.new("RGBA", (w, CP_H), rgba(p["card"])), (cx, y0))
            box = (cx + 1, y0 + 4, cx + w - 2, y0 + CP_H - 5)
            if i == 1:
                shape(s.im, "rect", box, fill=mix(p["card"], p["text"], .07), r=11)
            if i in (2, 3):
                shape(s.im, "rect", box, fill=mix(p["card"], p["accent"], .18 if s.mode == "Dark" else .12), r=11)
            s.im.alpha_composite(g, (cx + ix, y0 + (CP_H - 14) // 2))
    # audio band buttons (A · clear · B · repeat · shuffle): Default's 7px pixel glyphs -> crisp 22x20 cells,
    # grey at rest, bright on hover, teal when pressed/on, faded when disabled; no tile (sits on the band card)
    font = ImageFont.truetype(INTER_SB, 12)
    inks = [p["text3"], p["text"], p["accent"], (*rgba(p["text3"])[:3], 90)]
    for key, kind, src in AB_BUTTONS:
        x0, y0 = s.alloc(key, AB_W * 4, AB_H)
        for i in range(4):
            cx = x0 + i * AB_W
            s.im.paste(Image.new("RGBA", (AB_W, AB_H), rgba(p["card"])), (cx, y0))
            if kind == "text":
                ImageDraw.Draw(s.im).text((cx + AB_W / 2, y0 + AB_H / 2), src, font=font, fill=rgba(inks[i]), anchor="mm")
            else:
                size = 12 if src == "dismiss" else 16
                g = svg_icon(src, "#%02X%02X%02X" % rgba(inks[i])[:3], size)
                if i == 3:
                    g = fade(g, 90 / 255)
                s.im.alpha_composite(g, (cx + (AB_W - size) // 2, y0 + (AB_H - size) // 2))
    # Video page "Capture": Default's 41px button is narrower than the Inter label -> own 62px teal pill
    x0, y0 = s.alloc("cp_capture", CAP_W * 4, CAP_H)
    for i in range(4):
        cx = x0 + i * CAP_W
        s.im.paste(Image.new("RGBA", (CAP_W, CAP_H), rgba(p["card"])), (cx, y0))
        fill = [rgba(p["accent"]), mix(p["accent"], "#FFFFFF", .12), mix(p["accent"], "#000000", .15), rgba(p["accent"], 110)][i]
        shape(s.im, "rect", (cx, y0, cx + CAP_W - 1, y0 + CAP_H - 1), fill=fill, r=6)
    return offs


def control_text(t, s, sw, offs):
    """Desktop control panel (Control.png area): tab buttons -> Figma E pills, Video first."""
    start = t.index("<ControlBoxSkinArea Image='Control.png'")
    a = t.index("<Button Align='Left' CmdID='CMD_SELECT_PAGE' PageIndex='0'", start)
    b = t.index("</Static>", a)
    tx, ty = sw["text2"]; hx_, hy = sw["text"]; ax, ay = sw["accent"]
    rows = []
    for page, text, *_ in CP_TABS:
        x, y = s.at[f"cp_tab{page}"]
        w, off = offs[page]
        rows.append(f"<Button Align='Left' CmdID='CMD_SELECT_PAGE' PageIndex='{page}' Width='{w}' Image='Noorjahan.png' ImageLeft='{x}' ImageTop='{y}' "
                    f"ImageWidth='{w}' ImageHeight='{CP_H}' >"
                    f"<Label FontName='Inter' FontSize='{CP_FONT}' Text='{text}' HoriAlignment='1' VertAlignment='1' OffsetLeft='{off}' Image='Noorjahan.png' "
                    f"ColorX='{tx}' ColorY='{ty}' OverColorX='{hx_}' OverColorY='{hy}' PushColorX='{ax}' PushColorY='{ay}' /></Button>")
    t = t[:a] + "\n\t\t\t\t\t".join(rows) + "\n\t\t\t\t" + t[b:]
    # Capture: wider teal pill, right edge kept at 276, dark-on-teal label
    cx, cy = s.at["cp_capture"]; ox, oy = sw["on_accent"]
    t, n = re.subn(r"<Button CmdID='ID_VIDEO_IMAGE_CAPTURE_PROMPT' Left='235' Top='129' Width='41' Height='22' ImageLeft='189' ImageTop='297' >\s*"
                   r"<Label ([^>]*?)ColorX='482' ColorY='74' />",
                   lambda m: (f"<Button CmdID='ID_VIDEO_IMAGE_CAPTURE_PROMPT' Left='{276 - CAP_W}' Top='129' Width='{CAP_W}' Height='{CAP_H}' Image='Noorjahan.png' "
                              f"ImageLeft='{cx}' ImageTop='{cy}' ImageWidth='{CAP_W}' ImageHeight='{CAP_H}' >\n\t\t\t\t\t\t"
                              f"<Label {m.group(1)}Image='Noorjahan.png' ColorX='{ox}' ColorY='{oy}' />"), t)
    assert n == 1, n
    for cmd, (left, w) in CP_TOGGLES.items():
        t, n = re.subn(r"(<Button CmdID='%s' DownFlag='1' )Left='\d+' Top='133' Width='51'" % cmd,
                       lambda m: m.group(1) + f"Left='{left}' Top='133' Width='{w}'", t)
        assert n == 1, (cmd, n)
    return t


# ---------------- mini player (AudioMini.xml) ----------------
# Default's mini rows use 13px pixel glyphs and Tahoma; these are our icons at a compact size.
MT_H, MB_H, MB_W, MP_W, MV_W = 25, 34, 28, 32, 56   # title row, button row, button cell, play cell, volume


def mini_sheet(s):
    from sheet import ICONS
    p = s.p
    s.bar("mini_title", 64, MT_H, p["card"])
    s.bar("mini_bar", 64, MB_H, p["card"])
    for k in ("open", "stop", "prev", "next"):
        s.button("m_" + k, cw=MB_W, ch=MB_H, icon=ICONS[k], size=16)
    s.button("m_mute", cw=MB_W, ch=MB_H, icon=ICONS["mute"], size=16, on_icon=("speaker_mute", "red"))
    s.track("m_vol_back", MV_W, 16, p["track"], th=4, top=4)
    s.track("m_vol_fill", MV_W, 16, p["text2"], th=4, top=4)
    acc = rgba(p["accent"])
    for key, icon in (("m_play", "play"), ("m_pause", "pause")):
        x0, y0 = s.alloc(key, MP_W * 4, MB_H)
        d = 26
        for i in range(4):
            cx = x0 + i * MP_W
            s.im.paste(Image.new("RGBA", (MP_W, MB_H), rgba(p["card"])), (cx, y0))
            box = (cx + (MP_W - d) // 2, y0 + (MB_H - d) // 2, cx + (MP_W + d) // 2 - 1, y0 + (MB_H + d) // 2 - 1)
            c = acc
            if i == 1:
                shape(s.im, "ellipse", (box[0] - 2, box[1] - 2, box[2] + 2, box[3] + 2), fill=(*acc[:3], 55))
            if i == 2:
                c = tuple(int(v * .85) for v in acc[:3]) + (255,)
            if i == 3:
                c = (*acc[:3], 90)
            shape(s.im, "ellipse", box, fill=c)
            g = svg_icon(icon, p["on_accent"], 14, "regular" if icon == "pause" else "filled")
            s.im.alpha_composite(g, (cx + (MP_W - 14) // 2 + (1 if icon == "play" else 0), y0 + (MB_H - 14) // 2))
    # title buttons: card tile, hover wash, red close (as the main title bar)
    cw, ch = 26, MT_H
    for key, name in (("mt_min", "subtract"), ("mt_big", "maximize"), ("mt_close", "dismiss")):
        x0, y0 = s.alloc(key, cw * 4, ch)
        g = svg_icon(name, p["text2"], 12)
        for i in range(4):
            cx = x0 + i * cw
            s.im.paste(Image.new("RGBA", (cw, ch), rgba(p["card"])), (cx, y0))
            box = (cx + 3, y0 + 3, cx + cw - 4, y0 + ch - 4)
            gi = fade(g, .4) if i == 3 else g
            if i in (1, 2):
                if key == "mt_close":
                    s.wash(box, rgba(p["red"], 230 if i == 1 else 255), r=6)
                    gi = svg_icon(name, "#FFFFFF", 12)
                else:
                    s.wash(box, p["hover"] if i == 1 else p["press"], r=6)
                    gi = svg_icon(name, p["text"], 12)
            s.im.alpha_composite(gi, (cx + (cw - 12) // 2, y0 + (ch - 12) // 2))


def mini_rows(s, sw):
    from sheet import SEEK_H
    at = s.at
    IMG = "Image='Noorjahan.png'"

    def btn(key, cmd, tip, attrs="", w=MB_W, h=MB_H):
        x, y = at[key]
        return (f"<Button {attrs} Tooltip='${tip}' CmdID='{cmd}' {IMG} Width='{w}' Height='{h}' "
                f"ImageLeft='{x}' ImageTop='{y}' ImageWidth='{w}' ImageHeight='{h}' />")

    L = []; a = L.append
    tx, ty = sw["text"]; t2x, t2y = sw["text2"]; mx, my = sw["text3"]
    # title row
    x, y = at["mini_title"]
    a(f"<Static Align='Top' Height='{MT_H}' {IMG} ImageLeft='{x}' ImageTop='{y}' ImageWidth='64' ImageHeight='{MT_H}' LeftMargin='4' RightMargin='4' IsTitleBar='1' >")
    a("\t<Layout Align='Left' Width='10' />")
    a("\t<Layout Align='Right' Width='3' />")
    a("\t" + btn("mt_close", "ID_APP_EXIT", "ID_APP_EXIT", "Align='Right'", 26, MT_H))
    a("\t" + btn("mt_big", "CMD_LOAD_SKIN_XML", "CMD_LOAD_SKIN_XML_DEF", "Align='Right' String='AudioSkin.xml'", 26, MT_H))
    a("\t" + btn("mt_min", "CMD_MIN_WINDOW", "CMD_MIN_WINDOW", "Align='Right'", 26, MT_H))
    a("\t<Layout Align='Right' Width='6' />")
    a(f"\t<Label Align='Client' CmdID='CMD_TITLE_WITH_MESSAGE' {IMG} ColorX='{t2x}' ColorY='{t2y}' Ellipsis='1' FontName='#DEFAULT_UI_FONT' FontSize='11' VertAlignment='1' />")
    a("</Static>")
    # button row (bottom-most)
    x, y = at["mini_bar"]
    a(f"<Static Align='Bottom' Height='{MB_H}' {IMG} ImageLeft='{x}' ImageTop='{y}' ImageWidth='64' ImageHeight='{MB_H}' LeftMargin='4' RightMargin='4' >")
    a("\t<Layout Align='Left' Width='6' />")
    a("\t" + btn("m_open", "ID_BASE_OPEN", "ID_OPEN_FILE", "Align='Left'"))
    a("\t" + btn("m_stop", "CMD_MEDIA_CLOSE", "CMD_MEDIA_CLOSE", "Align='Left' VisParentMinWidth='280'"))
    a("\t<Layout Align='Right' Width='8' />")
    vb, vf, vt = at["m_vol_back"], at["m_vol_fill"], at["vol_thumb"]
    a(f"\t<Slider Align='Right' CmdID='CMD_VOLUME_CTRL' {IMG} Alignment='1' Width='{MV_W}' Height='16' ImageWidth='{MV_W}' ImageHeight='16' ThumbWidth='12' ThumbHeight='12' "
      f"ImageLeft='{vf[0]}' ImageTop='{vf[1]}' BackImageLeft='{vb[0]}' BackImageTop='{vb[1]}' ThumbImageLeft='{vt[0]}' ThumbImageTop='{vt[1]}' />")
    a("\t<Layout Align='Right' Width='2' />")
    a("\t" + btn("m_mute", "ID_AUDIO_MUTE", "ID_AUDIO_MUTE", "Align='Right'"))
    # prev · PLAY · next on the window centre from 290px (below that they follow open/stop)
    import layout
    a("\t" + layout.centre_transport(s, 290, MB_H, keys=("m_prev", "m_play", "m_pause", "m_next"), pw=MP_W, bw=MB_W, gap=0,
                                    mk=lambda k, c, tip, at_, w: btn(k, c, tip, at_, w)).replace("\n\t\t\t", "\n\t"))
    a("</Static>")
    # seek row: same as the main bar's (hairline on top, Inter times)
    sx, sy = at["bar_seek"]
    a(f"<Static Align='Bottom' Height='{SEEK_H}' {IMG} ImageLeft='{sx}' ImageTop='{sy}' ImageWidth='64' ImageHeight='{SEEK_H}' LeftMargin='4' RightMargin='4' >")
    a("\t<Layout Align='Top' Height='3' />")
    a("\t<Layout Align='Left' Width='10' />")
    a(f"\t<Label Align='Left' CmdID='CMD_CURRENTTIME_MESSAGE' {IMG} ColorX='{tx}' ColorY='{ty}' Width='48' AutoSize='1' FontName='Inter' FontSize='11' VertAlignment='1' />")
    a("\t<Layout Align='Right' Width='10' />")
    a(f"\t<Label Align='Right' CmdID='CMD_TOTALTIME_MESSAGE' {IMG} ColorX='{mx}' ColorY='{my}' Width='48' AutoSize='1' FontName='Inter' FontSize='11' VertAlignment='1' HoriAlignment='2' />")
    a("	<Layout Align='Left' Width='6' />")
    a("	<Layout Align='Right' Width='6' />")
    b, f, al, t = at["seek_back"], at["seek_fill"], at["seek_alt"], at["seek_thumb"]
    ra, rb = at["rep_a"], at["rep_b"]
    a(f"\t<Slider Align='Client' CmdID='CMD_TIMEBAR_CTRL' {IMG} Alignment='1' ImageWidth='100' ImageHeight='16' ThumbWidth='14' ThumbHeight='14' "
      f"ImageLeft='{f[0]}' ImageTop='{f[1]}' BackImageLeft='{b[0]}' BackImageTop='{b[1]}' AltImageLeft='{al[0]}' AltImageTop='{al[1]}' ThumbImageLeft='{t[0]}' ThumbImageTop='{t[1]}' "
      f"LeftMargin='12' RightMargin='12' RepeatAImageLeft='{ra[0]}' RepeatAImageTop='{ra[1]}' RepeatBImageLeft='{rb[0]}' RepeatBImageTop='{rb[1]}' RepeatImageWidth='6' RepeatImageHeight='16' />")
    a("</Static>")
    return L


def mini_text(t, s, sw):
    """AudioMini.xml: replace Default's three rows in both areas (normal + on-screen) with ours."""
    head = "<Static Align='Top' LeftMargin='177' RightMargin='2' Height='22'"
    rows = mini_rows(s, sw)
    for area, end in (("<MainSkinAreaOscInside", "</Control>"), ("<MainSkinArea ", "<Static Align='Client' Contain='CMD_VIDEO_WINDOW'")):
        a0 = t.index(area)
        i = t.index(head, a0)
        j = t.index(end, i)
        t = t[:i] + "\n\t\t\t".join(rows) + "\n\t\t\t" + t[j:]
    return t
