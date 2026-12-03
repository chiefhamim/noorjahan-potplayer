# Noorjahan for PotPlayer

A calm, modern skin for [PotPlayer](https://potplayer.daum.net/) in two themes, **Dark** and **Light**:
Fluent-style coloured icons, the Inter typeface, and a bottom bar the same size as PotPlayer's default.

![Noorjahan Dark and Light](docs/preview.png)

**Control bar:** play/pause centred under the seek bar, coloured Fluent icons, same height as PotPlayer's default.
![Control bars, Dark and Light](docs/bars.png)

**Playlist dock**
![Playlist, Dark and Light](docs/playlist.png)

**Control panel (F7) and right-click menu**
![Control panel and menu](docs/panel-menu.png)

## Install
1. Download `Noorjahan.Dark.dsf` and/or `Noorjahan.Light.dsf` from the [latest release](../../releases/latest).
2. Copy them into PotPlayer's `Skins` folder, usually `C:\Program Files\DAUM\PotPlayer\Skins`.
3. In PotPlayer: right-click → **Skins** → pick **Noorjahan Dark** or **Noorjahan Light**
   (or Preferences → General → Skins).

## What's in it
- Play/pause with previous and next, centred under the seek bar; open/stop and stream info (codec, channels, speed) on the left;
  subtitles, audio track, repeat, screenshot, window size, playlist, mute, volume, settings and fullscreen on the right.
- Narrow windows drop the least-used buttons first. The volume slider stays at every size.
- Themed audio window, mini player, playlist dock, control panel (F7), right-click menus and dialog frames.
- The bar is exactly as tall as PotPlayer's default (62 px).

## Known limits (PotPlayer, not the skin)
- **Menus are dark in both themes.** PotPlayer draws the submenu arrows, ticks and radio dots itself in the Windows
  theme colour (white when Windows is in dark mode), so a white menu would hide them.
- The menu hover highlight has a slight gradient that PotPlayer draws; a skin cannot make it flat.
- The inside of Preferences and other dialogs is standard Windows controls; the skin themes their frame, tabs and buttons.

## Build from source
Needs Windows, Python 3.10+ and PotPlayer installed (the build starts from PotPlayer's own `Default.dsf`,
which is not redistributed here).
```
pip install -r requirements.txt
python build.py            # -> dist\Noorjahan Dark.dsf, dist\Noorjahan Light.dsf
```
If PotPlayer is installed somewhere else, set `POTPLAYER_DEFAULT_DSF` to the path of its `Skins\Default.dsf`.

| file | what it does |
|---|---|
| `build.py` | unpacks Default, repaints every sprite sheet to the Noorjahan palette, runs the stages, zips the .dsf |
| `sheet.py` | `Noorjahan.png`, the skin's own sprite sheet: palette, buttons, sliders, title bar, frame |
| `layout.py` | the seek row and control row |
| `patch.py` | everything else: title bar, menus, playlist, dock, control panel, dialogs, audio band, mini player |

## Credits
- [PotPlayer](https://potplayer.daum.net/) by Kakao. This skin is built on PotPlayer's Default skin and uses PotPlayer's own logo; it is not affiliated with Kakao.
- Icons: [Fluent UI System Icons](https://github.com/microsoft/fluentui-system-icons) (MIT, `fluent/LICENSE`).
- Font: [Inter](https://github.com/rsms/inter) (SIL Open Font License 1.1, `fonts/OFL.txt`).

## License
MIT for the skin's own code and artwork ([LICENSE](LICENSE)). Inter, the Fluent icons and PotPlayer keep their own terms: see [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
