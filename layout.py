"""Layout text that replaces Default's include files. Uses coordinates from sheet.Sheet.

Geometry follows Figma layout B "Coloured icons" (node 5:181), not C's centred transport:
  bottom panel = hairline + seek row (30) + button row (44) + foot (7) + 3px frame
  seek track centre 17px under the hairline, button centres 52px under it
  left group on a 40px pitch: open, stop, prev, PLAY/PAUSE, next | 12px | stream chips
  right group on a 40px pitch: CC, audio, repeat, capture, window-size (PiP), playlist, speaker, volume | settings, full
"""
from sheet import SEEK_H, ROW_H, FOOT_H, VOL_W, PLAY_W

IMG = "Image='Noorjahan.png'"
FONT = "FontName='Inter'"
CW = 36            # icon button cell width


def _btn(s, key, cmd, tip, attrs="", w=CW, h=ROW_H):
    x, y = s.at[key]
    tip = tip if tip.startswith("$") or " " in tip else "$" + tip
    return (f"<Button {attrs} Tooltip='{tip}' CmdID='{cmd}' {IMG} Width='{w}' Height='{h}' "
            f"ImageLeft='{x}' ImageTop='{y}' ImageWidth='{w}' ImageHeight='{h}' />")


def _chip(s, sw, cmd, vis, text=None, auto="1", prefix=""):
    cx, cy = s.at["chip"]
    tx, ty = sw["text2"]
    label = f"Text='{text}' " if text else f"CmdID='{cmd}' "
    return (f"<Button Align='Left' CmdID='{cmd}' Enabled='0' Width='60' AutoVisible='{auto}' AutoSize='1' {IMG} ImageLeft='{cx}' ImageTop='{cy}' "
            f"ImageWidth='40' ImageHeight='20' VisParentMinWidth='{vis}' Alignment='5' LeftMargin='6' RightMargin='6' >"
            f"<Layout Width='8' />" + (f"<Label Text='{prefix}' {IMG} ColorX='{tx}' ColorY='{ty}' Width='8' {FONT} FontSize='11' AutoSize='1' VertAlignment='1' />" if prefix else "") + f"<Label {label}{IMG} ColorX='{tx}' ColorY='{ty}' Width='44' {FONT} FontSize='11' AutoSize='1' AutoVisible='1' VertAlignment='1' />"
            f"<Layout Width='8' /></Button>\n\t\t\t<Layout Align='Left' Width='6' VisParentMinWidth='{vis}' />")


CENTRE_MIN = 660   # from here prev · PLAY · next sit at the window centre (= under the middle of the seek bar)


def centre_transport(s, wmin, h, keys=("prev", "play", "pause", "next"), pw=PLAY_W, bw=CW, gap=4, mk=None):
    """prev · PLAY/PAUSE · next, centred.
    >= wmin: on the window centre (absolute, HoriCenter).
    <  wmin: there is no room for the true centre beside the right group, so the same buttons follow the
    left group instead (layout B). Only one copy is ever visible."""
    mk = mk or (lambda key, cmd, tip, attrs, w: _btn(s, key, cmd, tip, attrs, w=w, h=h))
    kp, kpl, kpa, kn = keys
    off = pw // 2 + gap + bw // 2
    def row(extra):
        return [mk(kp, "ID_PLAYBACK_5SEC_BACK", "ID_PLAYBACK_5SEC_BACK_PREV", f"HoriCenter='1' Top='0' OffsetLeft='-{off}' AltCmdID='ID_PROCESS_PREV' {extra}", bw),
                mk(kpl, "CMD_MEDIA_PLAY", "CMD_MEDIA_PLAY", f"HoriCenter='1' Top='0' {extra}", pw),   # play/pause share the slot
                mk(kpa, "CMD_MEDIA_PAUSE", "CMD_MEDIA_PAUSE", f"HoriCenter='1' Top='0' {extra}", pw),
                mk(kn, "ID_PLAYBACK_5SEC_FORW", "ID_PLAYBACK_5SEC_FORW_NEXT", f"HoriCenter='1' Top='0' OffsetLeft='{off}' AltCmdID='ID_PROCESS_NEXT' {extra}", bw)]
    L = row(f"VisParentMinWidth='{wmin}'")
    # narrow fallback: the same buttons flowing left after the left group. A nested Align='Client' Static
    # blacked out the whole row (tested), so the fallback is plain Align='Left' buttons; the wide Layout
    # (only >= wmin) pushes them past the row's right edge, where PotPlayer does not draw them.
    L.append(f"<Layout Align='Left' Width='4000' VisParentMinWidth='{wmin}' />")
    L.append(mk(kp, "ID_PLAYBACK_5SEC_BACK", "ID_PLAYBACK_5SEC_BACK_PREV", f"Align='Left' AltCmdID='ID_PROCESS_PREV'", bw))
    L.append(mk(kpl, "CMD_MEDIA_PLAY", "CMD_MEDIA_PLAY", "Align='Left'", pw))
    L.append(mk(kpa, "CMD_MEDIA_PAUSE", "CMD_MEDIA_PAUSE", "Align='Left'", pw))
    L.append(mk(kn, "ID_PLAYBACK_5SEC_FORW", "ID_PLAYBACK_5SEC_FORW_NEXT", f"Align='Left' AltCmdID='ID_PROCESS_NEXT'", bw))
    return "\n\t\t\t".join(L)


def bottom_video(s, sw):
    at = s.at
    L = []
    a = L.append
    bx, by = at["bar_buttons"]
    # foot: card strip under the button row (declared first = bottom-most)
    if FOOT_H:
        a(f"<Static Align='Bottom' Height='{FOOT_H}' {IMG} ImageLeft='{bx}' ImageTop='{by}' ImageWidth='64' ImageHeight='8' LeftMargin='4' RightMargin='4' />")
    a(f"<Static Align='Bottom' Height='{ROW_H}' LeftMargin='4' RightMargin='4' {IMG} ImageLeft='{bx}' ImageTop='{by}' ImageWidth='64' ImageHeight='{ROW_H}' >")
    # ---- left group (Figma B): open · stop · prev · PLAY/PAUSE · next, then stream chips ----
    G = "<Layout Align='Left' Width='4' />"
    a("<Layout Align='Left' Width='10' />")
    a(_btn(s, "open", "ID_BASE_OPEN", "ID_OPEN_FILE", "Align='Left'")); a(G)
    # stop hides first in narrow windows so the volume slider can stay (the slider must remain)
    a(_btn(s, "stop", "CMD_MEDIA_CLOSE", "CMD_MEDIA_CLOSE", "Align='Left' VisParentMinWidth='480'"))
    a("<Layout Align='Left' Width='4' VisParentMinWidth='480' />")
    a("<Layout Align='Left' Width='12' />")
    a(_chip(s, sw, "CMD_VIDEO_CODEC_FOURCC_MESSAGE", 640))
    a(_chip(s, sw, "CMD_AUDIO_OUT_NUM_CHANNEL_MESSAGE", 800))
    a(_chip(s, sw, "CMD_PLAY_SPEED_MESSAGE", 960, prefix="×"))
    # HDR last: it hides on SDR video but its trailing spacer stays, which left a double gap mid-row
    a(_chip(s, sw, "ID_VIDEO_PS_SMPTE_2084", 960, text="HDR", auto="10"))
    # ---- right group (declared right-to-left), 40px pitch ----
    # narrow windows drop items before the groups can meet (left group = 206px):
    # < 990 CC, < 920 audio, < 880 repeat, < 850 capture, < 780 PiP, < 560 playlist, < 480 stop (left group), volume slider always (fits PotPlayer's 396px minimum)
    R = "<Layout Align='Right' Width='4' />"
    a("<Layout Align='Right' Width='10' />")
    # narrowest windows (a portrait video lets PotPlayer go ~340px): settings, then fullscreen give way
    a(_btn(s, "full", "CMD_FULL_WINDOW", "CMD_FULL_WINDOW", "Align='Right' VisParentMinWidth='360'"))
    a("<Layout Align='Right' Width='4' VisParentMinWidth='360' />")
    # volume sits optically centred between the speaker and gear glyphs (~10px each side):
    # measured: speaker glyph ends 9px inside its cell, gear starts 11px inside -> 2px left / 0px right = 12px each
    a(_btn(s, "settings", "ID_CONTROL_BOX_WINDOW", "ID_CONTROL_BOX_WINDOW", "Align='Right' DownFlag='1' VisParentMinWidth='420'"))
    vb, vf, vt = at["vol_back"], at["vol_fill"], at["vol_thumb"]
    a(f"<Slider Align='Right' CmdID='CMD_VOLUME_CTRL' VisParentMinWidth='300' {IMG} Alignment='1' Width='{VOL_W}' Height='16' ImageWidth='{VOL_W}' ImageHeight='16' ThumbWidth='12' ThumbHeight='12' "
      f"ImageLeft='{vf[0]}' ImageTop='{vf[1]}' BackImageLeft='{vb[0]}' BackImageTop='{vb[1]}' ThumbImageLeft='{vt[0]}' ThumbImageTop='{vt[1]}' />"); a("<Layout Align='Right' Width='2' VisParentMinWidth='300' />")
    a(_btn(s, "mute", "ID_AUDIO_MUTE", "ID_AUDIO_MUTE", "Align='Right'"))
    a("<Layout Align='Right' Width='4' VisParentMinWidth='560' />")   # only spaces mute from playlist
    a(_btn(s, "playlist", "ID_PLAYLIST_WINDOW", "ID_PLAYLIST_WINDOW", "Align='Right' DownFlag='1' VisParentMinWidth='560'"))
    a("<Layout Align='Right' Width='4' VisParentMinWidth='560' />")
    a(_btn(s, "pip", "CMD_POPUPMENU_SIZE", "Window size", "Align='Right' VisParentMinWidth='780'"))
    a("<Layout Align='Right' Width='4' VisParentMinWidth='780' />")
    a(_btn(s, "capture", "ID_VIDEO_IMAGE_CAPTURE", "Capture screenshot", "Align='Right' VisParentMinWidth='850'"))
    a("<Layout Align='Right' Width='4' VisParentMinWidth='850' />")
    a(_btn(s, "repeat", "ID_PLAYBACK_REPEAT", "ID_PLAYBACK_REPEAT", "Align='Right' DownFlag='1' VisParentMinWidth='900'"))
    a("<Layout Align='Right' Width='4' VisParentMinWidth='900' />")
    a(_btn(s, "audio", "CMD_POPUPMENU_AUDIO_LANG", "Audio track", "Align='Right' VisParentMinWidth='980'"))
    a("<Layout Align='Right' Width='4' VisParentMinWidth='980' />")
    a(_btn(s, "cc", "ID_CLOSED_CAPTION", "ID_CLOSED_CAPTION", "Align='Right' DownFlag='1' VisParentMinWidth='1060'"))
    a(centre_transport(s, CENTRE_MIN, ROW_H))
    a("</Static>")

    # ---- seek row: hairline on top, track centred 17px below it ----
    sx, sy = at["bar_seek"]
    a(f"<Static Align='Bottom' Height='{SEEK_H}' LeftMargin='4' RightMargin='4' {IMG} ImageLeft='{sx}' ImageTop='{sy}' ImageWidth='64' ImageHeight='{SEEK_H}' >")
    tx, ty = sw["text"]; mx, my = sw["text3"]
    a("<Layout Align='Top' Height='3' />")
    a("<Layout Align='Left' Width='12' />")
    a(f"<Label Align='Left' CmdID='CMD_CURRENTTIME_MESSAGE' {IMG} ColorX='{tx}' ColorY='{ty}' Width='52' AutoSize='1' {FONT} FontSize='11' VertAlignment='1' Cursor='HAND' Enabled='1' />")
    a("<Layout Align='Right' Width='12' />")
    a(f"<Label Align='Right' CmdID='CMD_TOTALTIME_MESSAGE' {IMG} ColorX='{mx}' ColorY='{my}' Width='52' AutoSize='1' {FONT} FontSize='11' VertAlignment='1' HoriAlignment='2' />")
    a("<Layout Align='Left' Width='4' />")
    a("<Layout Align='Right' Width='4' />")
    b, f, al, t = at["seek_back"], at["seek_fill"], at["seek_alt"], at["seek_thumb"]
    ra, rb, bm, se, ad = at["rep_a"], at["rep_b"], at["bookmark"], at["seamless"], at["advert"]
    a(f"<Slider Align='Client' CmdID='CMD_TIMEBAR_CTRL' {IMG} Alignment='1' ImageWidth='100' ImageHeight='16' ThumbWidth='14' ThumbHeight='14' "
      f"ImageLeft='{f[0]}' ImageTop='{f[1]}' BackImageLeft='{b[0]}' BackImageTop='{b[1]}' AltImageLeft='{al[0]}' AltImageTop='{al[1]}' ThumbImageLeft='{t[0]}' ThumbImageTop='{t[1]}' "
      f"LeftMargin='12' RightMargin='12' RepeatAImageLeft='{ra[0]}' RepeatAImageTop='{ra[1]}' RepeatBImageLeft='{rb[0]}' RepeatBImageTop='{rb[1]}' RepeatImageWidth='6' RepeatImageHeight='16' "
      f"BookmarkImageLeft='{bm[0]}' BookmarkImageTop='{bm[1]}' SeamlessImageLeft='{se[0]}' SeamlessImageTop='{se[1]}' AdvertImageLeft='{ad[0]}' AdvertImageTop='{ad[1]}' AdvertImageWidth='6' />")
    a("</Static>")
    return "\n".join("\t\t\t" + l for l in L) + "\n"
